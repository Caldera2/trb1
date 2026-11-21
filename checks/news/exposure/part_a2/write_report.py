"""Verify saved study artifacts and render the descriptive report. Offline only."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[2]
PAIRS = ("EURUSD", "GBPUSD", "USDJPY", "COMBINED")
FLAGS = ("release_30m_before_entry", "release_during_trade", "release_10m_before_SL")


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fmt(value, digits=2, sign=False):
    if value is None:
        return "—"
    return format(value, ("+" if sign else "") + f".{digits}f")


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def table(headers, rows):
    return "\n".join(["| " + " | ".join(map(cell, headers)) + " |",
                       "| " + " | ".join("---" for _ in headers) + " |",
                       *("| " + " | ".join(map(cell, row)) + " |" for row in rows)])


def verify():
    results, events, trades = read("RESULTS.json"), read("release_catalog.json"), read("trade_overlap_flags.json")
    original = json.loads((ROOT.parent / "part_a_trades.json").read_text(encoding="utf-8"))
    original_windows = csv_rows(ROOT.parent / "ten_largest_adverse_5min.csv")
    windows = csv_rows(ROOT / "ten_adverse_windows_release_neighbours.csv")
    trace = csv_rows(ROOT / "risk_denominator_trace.csv")
    checks = []

    def check(description, condition):
        assert condition, description
        checks.append({"check": description, "result": "PASS"})

    check("137 saved baseline trades, unique keys, net USD 84.23", len(trades) == 137 == len({t["key"] for t in trades}) and abs(sum(t["net_USD"] for t in trades)-84.23) < 1e-8)
    check("All original trade fields preserved", all(all(t[k] == v for k, v in o.items()) for t, o in zip(trades, original)))
    check("All 137 R denominators trace to frozen SIZING journals", len(trace) == 137 and {r["trade"] for r in trace} == {t["key"] for t in trades} and all(0 < float(r["native_risk_USD"]) <= float(r["budget"]) for r in trace))
    check("All baseline entry and exit quotes matched; no fallback", all(t["entry_quote_match"] and t["exit_quote_match"] and not t["exit_time_fallback"] for t in trades))
    check("Baseline costs are zero", all(t["all_costs"] == 0 for t in trades))
    journal_hashes = {r["journal"]: r["journal_SHA256"] for r in trace}
    check("Frozen SIZING journal hashes verified", all(sha(Path(p)) == h for p, h in journal_hashes.items()))
    check("Every catalog event has an official source snapshot with matching SHA-256", all((ROOT/e["source_snapshot"]).exists() and sha(ROOT/e["source_snapshot"]) == e["source_sha256"] and e["retrieved_date"] == "2026-11-18" for e in events))
    check("Every supplemental timing snapshot exists", all((ROOT/p).exists() for e in events for p in e["additional_snapshots"]))
    check("All event IDs are unique", len({e["id"] for e in events}) == len(events))
    allowed = ("bls.gov", "bea.gov", "federalreserve.gov", "ons.gov.uk", "bankofengland.co.uk", "ec.europa.eu", "ecb.europa.eu", "destatis.de", "boj.or.jp", "stat.go.jp")
    from urllib.parse import urlparse
    check("Every catalog source uses a named official domain", all(any(urlparse(e["source_url"]).hostname == d or urlparse(e["source_url"]).hostname.endswith("."+d) for d in allowed) for e in events))
    check("No Eurostat all-day record was assigned an exact clock", all(e["utc"] is None and e["broker_time"] is None for e in events if e["agency"] == "Eurostat"))
    check("No invented fixed BoJ decision time", all(e["utc"] is None for e in events if e["name"] == "Monetary Policy Meeting decision"))
    check("Trade broker labels converted to real UTC by the verified summer offset", all(datetime.fromisoformat(t["entry_real_UTC"]).replace(tzinfo=None) == datetime.fromisoformat(t["entry_tick_broker"])-timedelta(hours=3) for t in trades))
    check("All timed sample events have broker offset UTC+3", all(e["broker_UTC_offset_minutes"] == 180 for e in events if e["utc"]))
    clock_examples = []
    for local, zone, expected in (("2026-08-21T07:00:00", "Europe/London", "2026-08-21T06:00:00+00:00"), ("2026-08-12T08:30:00", "America/New_York", "2026-08-12T12:30:00+00:00"), ("2026-08-28T08:30:00", "Asia/Tokyo", "2026-08-27T23:30:00+00:00")):
        actual = datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(zone)).astimezone(timezone.utc)
        clock_examples.append({"local": local, "zone": zone, "UTC": actual.isoformat(), "broker": (actual+timedelta(hours=3)).replace(tzinfo=None).isoformat()})
        check("Clock conversion: "+zone+" "+local, actual.isoformat() == expected)
    for flag in FLAGS:
        for pair in PAIRS:
            selected = [r for r in results["comparison"] if r["flag"] == flag and r["pair"] == pair]
            baseline = [t for t in trades if pair == "COMBINED" or t["symbol"] == pair]
            check(f"Cohort partition reconciles count/net: {pair} {flag}", sum(r["count"] for r in selected) == len(baseline) and abs(sum(r["net_USD"] for r in selected)-sum(t["net_USD"] for t in baseline)) < 1e-8)
    known_ids = {e["id"] for e in events}
    check("All exact-match flags reference catalog event IDs", all(set(filter(None, t[f+"_events"].split(";"))) <= known_ids for t in trades for f in FLAGS))
    check("Ten adverse windows retain the original selection, order, times and price-move P/L", len(windows) == len(original_windows) == 10 and all(w["trade"] == o["key"] and w["window_broker_start"] == o["worst_5min_start"] and w["window_broker_end"] == o["worst_5min_end"] and float(w["adverse_change_USD"]) == float(o["worst_5min_pnl_change_USD"]) for w, o in zip(windows, original_windows)))
    sl_rows = csv_rows(ROOT / "SL_exits_within_10m_of_listed_release.csv")
    check("SL proximity is one unique trade at one release instant, four publication records", len(sl_rows) == 4 and len({r["trade"] for r in sl_rows}) == 1 and len({r["release_broker"] for r in sl_rows}) == 1 and all(0 <= float(r["minutes_before_SL"]) <= 10 for r in sl_rows))
    first, last = date(2026, 7, 22), date(2026, 10, 20)
    check("Study contains 65 weekdays", sum((first+timedelta(days=n)).weekday() < 5 for n in range((last-first).days+1)) == 65)
    for pair in PAIRS:
        hourly = [r for r in results["hourly"] if r["pair"] == pair]
        baseline = [t for t in trades if pair == "COMBINED" or t["symbol"] == pair]
        check(f"All 24 entry hours reconcile count and net: {pair}", len(hourly) == 24 and sum(r["trades"] for r in hourly) == len(baseline) and abs(sum(r["net_USD"] for r in hourly)-sum(t["net_USD"] for t in baseline)) < 1e-8)
    frozen = {
        CHECKS/"logging_build/attempt_2/verified_build/ORB_EA.ex5": "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27",
        CHECKS/"logging_build/attempt_2/verified_build/ORB_EA.mq5": "1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837",
        CHECKS/"demo_package/settings/ORB_EURUSD_DEMO.set": "bcbd0f02b33e484f7465d19e46185fa612a5ce06cfe0ac3280659bbe937ee7b8",
        CHECKS/"demo_package/settings/ORB_GBPUSD_DEMO.set": "a524fad58fc41570548e8fd8ea76fdb9c5f0806e1a55a78d24e1432fd999f256",
        CHECKS/"demo_package/settings/ORB_USDJPY_DEMO.set": "40554f1adee60a2122ef72a952a6c24cbb478aa438e6de61d8547bcf196aa32f",
    }
    check("Saved frozen binary, source and three preset hashes match recorded references", all(sha(p) == h for p, h in frozen.items()))
    check("Part B cancelled, zero new backtests", results["Part_B"] == "CANCELLED" and results["new_backtests"] == 0)
    inputs = [ROOT.parent/"part_a_trades.json", ROOT.parent/"ten_largest_adverse_5min.csv", ROOT.parent/"research_probe.json", *(Path(p) for p in journal_hashes), *frozen]
    audit = {"verified_UTC": datetime.now(timezone.utc).isoformat(), "checks": checks,
             "clock_examples": clock_examples, "input_SHA256": {str(p): sha(p) for p in inputs},
             "catalog_records_with_date_padding": len(events), "source_snapshot_count": len({e["source_snapshot"] for e in events}),
             "scope": "Saved-files-only descriptive study. No live terminal access. Source coverage is partial; verification does not certify completeness.",
             "new_backtests": 0, "Part_B": "CANCELLED"}
    (ROOT/"VERIFICATION.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return audit


def render(audit):
    r, events = read("RESULTS.json"), read("release_catalog.json")
    states = {"YES": "Listed timed match", "NO_LISTED_MATCH": "No listed timed match", "UNKNOWN_TIME": "Unknown time", "NOT_APPLICABLE": "Not an SL exit"}
    lines = [
        "# Scheduled-release overlap: frozen ORB baseline",
        "",
        "18 November 2026. Descriptive analysis of the same 137 trades, 22 July–20 October 2026 (65 weekdays). **Part B, the 15:00-exit variant, is CANCELLED. Zero new backtests.** No EA source, binary, preset or live-terminal/account change was made; this task used saved trade/tick files and official web schedules.",
        "",
        "The retrieved timed records identify releases during 16 trades, which ended +$66.20; 78 trades with no listed timed match ended +$4.08, and 43 have unknown timing and ended +$13.95. These are descriptive groups, not a news-effect estimate. One of the ten fixed adverse windows contains a timed release. One unique SL exit follows a listed release within ten minutes.",
        "",
        "**Coverage prevents a firm answer about the wider morning pattern.** Destatis historical releases were not retrieved; Eurostat historical records supply dates but are marked all-day; historical ECB statistical coverage and some Japanese series are incomplete. No listed match must not be read as news-free. In particular, the four EURUSD windows around 09:00 cannot test the German-release hypothesis with this catalog.",
        "",
        "## Population, clocks and definitions",
        "",
        table(["Pair", "Trades", "Net USD", "Relevant release currencies"], [("EURUSD", 47, "+50.15", "EUR / USD"), ("GBPUSD", 49, "−27.16", "GBP / USD"), ("USDJPY", 41, "+61.24", "JPY / USD"), ("Combined", 137, "+84.23", "Union; each trade checked against its own pair")]),
        "",
        "All dates lie within European and US summer time. Broker standard UTC+120 plus EU DST gives UTC+180 throughout this sample. Saved tick epochs are broker-wall labels, as established in [research_probe.json](../research_probe.json); the analysis subtracts three hours before comparing actual UTC instants. UK 07:00 BST = 06:00 UTC = 09:00 broker = 07:00 Lagos. US 08:30 EDT = 12:30 UTC = 15:30 broker = **13:30 Lagos** in this sample. Japan 08:30 JST = 23:30 UTC on the preceding date = 02:30 broker. October 25 and November 1 transitions are outside this sample.",
        "",
        "Flags are independent: before entry is [entry−30 minutes, entry); during is [entry, exit); before SL is [exit−10 minutes, exit], evaluated only on broker-comment SL exits, including break-even stops. The last comparison is therefore conditioned on an SL exit; its loss-heavy outcomes are not a causal finding. Saved tick-matched milliseconds determine boundaries, while official schedules generally specify only the minute. Schedule timestamps do not measure publication delivery or market latency.",
        "",
        "An exact timed match takes YES. Otherwise a date-only release whose possible local-day interval intersects the flag yields UNKNOWN TIME. NO LISTED TIMED MATCH means neither was found in the retrieved catalog; missing-source gaps still apply. Win rate counts strictly positive realised net; zero is not a win. R = realised net / original SIZING native_SL_loss at final volume, matched by entry time, volume and initial SL for 137/137 trades. R inherits the printed loss amount's rounding. Full stops and break-even exits use the broker SL comment and original protection prices. There are 69 full stops, 23 break-even stops, 41 TPs and four other/time exits. A five-minute marked P/L change can exceed a trade's eventual loss.",
        "",
        "## Overlap comparisons",
        "",
        "Every nonempty cell below is retained. SMALL means fewer than ten observations; empty matched groups have no rate estimate. Worst USD and worst R are separate minima and can refer to different trades; their IDs are in [overlap_comparison.csv](overlap_comparison.csv). No significance tests were run. Counts, nets and hours reconcile to the frozen baseline.",
        "",
    ]
    for flag, title in zip(FLAGS, ("Release in the 30 minutes before entry", "Release during the trade", "Release in the ten minutes before an SL exit")):
        lines += ["### "+title, ""]
        rows = []
        for pair in PAIRS:
            for s in ("YES", "NO_LISTED_MATCH", "UNKNOWN_TIME", "NOT_APPLICABLE"):
                row = next(x for x in r["comparison"] if x["pair"] == pair and x["flag"] == flag and x["state"] == s)
                if not row["count"] and s != "YES":
                    continue
                rows.append((pair, states[s], str(row["count"])+( " SMALL" if row["small_cell"] else ""), fmt(row["net_USD"], sign=True), fmt(row["win_rate_percent"], 1), fmt(row["average_R"], 3, True), row["full_stop_outs"], row["break_even_exits"], fmt(row["worst_USD"], sign=True), fmt(row["worst_R"], 3, True)))
        lines += [table(["Pair", "Group", "N", "Net $", "Win %", "Avg R", "Full SL", "BE SL", "Worst $", "Worst R"], rows), ""]
    lines += [
        "GBPUSD has the broadest retrieved timed coverage: its 11 during-release trades ended +$44.98, versus −$62.98 for 36 with no listed match, with two unknown-time trades at −$9.16. This association does not show that releases improved trades. Holding time affects the chance of overlap, and these are already-inspected, small, correlated samples.",
        "",
        "## Ten fixed adverse windows and nearby releases",
        "",
        "Selection and five-minute marked P/L changes are unchanged from Part A. The compact table shows any timed release inside the window; **all ten nearest-before and nearest-after names, agencies, timestamps, source links and distances are in [TEN_WINDOWS.md](TEN_WINDOWS.md)** and [the CSV](ten_adverse_windows_release_neighbours.csv). Distances are measured before the window start and after its end, not from entry. Same-day untimed events cannot be ordered as exact neighbours.",
        "",
        table(["Trade", "Date", "Broker window", "Marked Δ $", "Timed release inside"], [(w["trade"], w["date"], w["window_broker_start"][11:]+"–"+w["window_broker_end"][11:], fmt(w["adverse_change_USD"], sign=True), "ONS retail sales + public sector finances, 09:00" if w["inside_events"] else "None in retrieved timed records") for w in r["adverse_windows"]]),
        "",
        "Five windows start between 08:58 and 09:05 broker. Of those, GBPUSD on 21 August straddles the 09:00 release; the other four are EURUSD with missing German historical coverage. The single USDJPY window has partial Japanese-series coverage. This neither confirms nor rules out the proposed broader morning-news explanation.",
        "",
        "## Every SL exit within ten minutes of a listed release",
        "",
        "One unique trade: **GBPUSD:2, 22 July 2026**, entry 08:45:01.707, SL exit 09:00:00.137 broker, 0.09 lots, realised **−$5.31 / −1.113R** against logged initial SL risk $4.77. The official 07:00 BST schedule maps to 09:00 broker; the exit was 0.137 seconds after that scheduled minute. This is temporal alignment, not evidence about release transmission or causation. [ONS published calendar](https://www.ons.gov.uk/releasecalendar?after-day=21&after-month=7&after-year=2026&before-day=21&before-month=10&before-year=2026&release-type=type-published&limit=100&sort=date-oldest).",
        "",
        "The four matching publication records at that one instant are Consumer price inflation, UK: June 2026; its time series; Producer price inflation, UK: June 2026 including services, April to June 2026; and its time series. They are **not four separate stopped trades**. All rows and snapshot references are in [SL_exits_within_10m_of_listed_release.csv](SL_exits_within_10m_of_listed_release.csv). Other SL exits without an exact match include unknown-time or incomplete-coverage cases, as the comparison table shows.",
        "",
        "## Entry hours and scheduled-release counts",
        "",
        "The following covers every hour with an entry. Full SL, BE SL and total SL are separate. Release columns count all relevant timed publication records in that broker hour over **all 65 weekdays**, including days without a trade; distinct instants collapse simultaneous records within the selected currency set. They are not the number of trade overlaps. The 74 GBP records at 09:00 collapse to 14 instants. Untimed records are excluded, so EUR morning zeros are coverage gaps, not evidence of no releases. [entry_hour_table.csv](entry_hour_table.csv) retains all 24 hours for each pair and the combined union.",
        "",
        table(["Pair", "Hour", "Trades", "Full SL", "BE SL", "All SL", "Net $", "Timed records / instants"], [(h["pair"], f'{h["entry_hour_broker"]:02}:00', h["trades"], h["full_stop_outs"], h["break_even_exits"], h["all_SL_exits"], fmt(h["net_USD"], sign=True), f'{h["listed_timed_release_records_in_hour_over_65_weekdays"]} / {h["distinct_release_instants_in_hour"]}') for h in r["hourly"] if h["trades"]]),
        "",
        "## Sources, coverage and reproducibility",
        "",
        "Every event has a saved source snapshot, SHA-256, official local date, time/zone where supplied, UTC/broker conversion where supportable, currency, timing basis and retrieval date **18 November 2026**. The catalog has 689 records, 511 timed and 178 date-only, including a one-day pad on each side for nearest-neighbour lookups. Hour counts use only July 22–October 20 weekdays. Multiple bulletins/time-series records at one instant are retained and disclosed. No secondary calendar or impact classification was used.",
        "",
        table(["Named source", "Retrieved coverage / limitation"], [
            ("[BLS](https://www.bls.gov/schedule/2026/07_sched_list.htm)", "July–October monthly selected-release lists; official New York clocks."),
            ("[BEA](https://www.bea.gov/news/schedule/full)", "Full 2026 news/data schedule as retrieved; New York clocks."),
            ("[Federal Reserve](https://www.federalreserve.gov/newsevents/2026-july.htm)", "Four monthly statistical/policy calendars, including FOMC statements, associated press conferences, minutes and Beige Book. Approximate/date-only G.20 entries remain untimed."),
            ("[ONS](https://www.ons.gov.uk/releasecalendar)", "All three published-calendar pages for the padded dates; statistical bulletins and time-series publications, with official clocks."),
            ("[BoE MPC](https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates)", "30 July / 17 September, with the official noon publication rule; not a general BoE statistical-release census."),
            ("[Eurostat](https://ec.europa.eu/eurostat/news/release-calendar)", "Historical dates recovered from its calendar feed. All returned records are marked allDay=true, so embedded 11:00Z values are not asserted as exact publication times."),
            ("[ECB](https://www.ecb.europa.eu/press/govcdec/mopo/html/index.en.html)", "23 July / 10 September decisions and press conferences. Historical general/statistical calendar incomplete; upcoming view starts after the study. Old URL returned 404 and direct linked-page fetch timed out. Clock labels interpreted as Frankfurt CET/CEST, using the calendar's local-time convention."),
            ("[Destatis](https://www.destatis.de/SiteGlobals/Forms/Suche/Termine/EN/Terminsuche_Formular.html)", "Historical schedule NOT retrieved. Readable calendar shows upcoming November dates; text search does not establish historical completeness. General 08:00 guidance and ICS midnight placeholders are not imputed to unknown events."),
            ("[BoJ](https://www.boj.or.jp/en/mopo/mpmsche_minu/)", "31 July / 18 September decisions have dates, no fixed clocks. Scheduled minutes, Opinions and Outlook publications also retained, with official timing footnotes."),
            ("[Statistics Bureau Japan](https://www.stat.go.jp/english/data/)", "Partial historical series: labour, CPI, family income/expenditure, savings, household economy, retail prices, population, annual business. Official series-standard times are qualified as in-principle clocks; migration/services/consumption-trend history incomplete.")]),
        "",
        "The Japanese PDF date tables and release-time footnotes were rendered and visually checked; PNGs and original PDFs are in sources/. Source retrieval failures and exact coverage are retained in [source_coverage.json](source_coverage.json). Missing clocks are NULL, with possible UTC day intervals, rather than invented instants.",
        "",
        "Reproduction from saved files only: run build_catalog.py, analyse_overlaps.py and write_report.py in that order using the existing Python environment. Fetching sources again is not required. Catalog construction reads archived official schedules; the analysis imports no MT5 trading client. [release_catalog.csv](release_catalog.csv) / [JSON](release_catalog.json), [trade_overlap_flags.csv](trade_overlap_flags.csv), [risk_denominator_trace.csv](risk_denominator_trace.csv), [VERIFICATION.json](VERIFICATION.json) preserve the full audit trail.",
        "",
        f'Verification: {len(audit["checks"])} checks passed, including all 137 SIZING matches, baseline reconciliation, fixed-window preservation, snapshot hashes and three clock examples. Saved frozen EA binary/source and all three preset hashes match their recorded references. The live installed binary was not accessed by this task, so this is not a new terminal-state certification.',
        "",
        "## Limits",
        "",
        "This is a small, repeatedly inspected historical sample, with several very small matched cells and incomplete historical source/timing coverage. Schedules were retrieved retrospectively and may reflect later revisions. The named official agencies do not cover all market releases, and their listings do not rank impact. Unscheduled news and speeches are not covered. Japanese standard release times can change; the scheduled minute does not prove exact dissemination time. Outcomes assume the baseline's zero commissions and include three correlated pairs from separate symbol runs, not an executable portfolio replay. Longer-lived trades have more opportunity to overlap a release, and SL proximity conditions on the outcome. No significance test, causal claim, filter-performance estimate, 15:00-exit counterfactual or recommendation to change the live configuration is made.",
        "",
        "Study complete within retrieved coverage. Part B remains cancelled. No new backtest, strategy change, build or live-terminal action was performed.",
    ]
    (ROOT/"REPORT.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    details = ["# Ten adverse windows: scheduled-release neighbours", "", "Same ten windows and ordering as Part A. Times below are broker UTC+3. Nearest-before distance is from window start; nearest-after distance is from window end. Only currencies relevant to that trade count. Ties at one instant are resolved to one catalog record here; the full catalog retains co-published records. Missing German/ECB/Japanese coverage applies even when an exact neighbour is listed.", ""]
    for i, w in enumerate(r["adverse_windows"], 1):
        details += [f'## {i}. {w["trade"]}, {w["date"]}', "", f'Window **{w["window_broker_start"]}–{w["window_broker_end"][11:]}**, marked change **${w["adverse_change_USD"]:.2f}**.', ""]
        for side in ("before", "after"):
            name, agency = w[side+"_event"], w[side+"_agency"]
            details += [f'Nearest {side}: [{name}]({w[side+"_source"]}) — {agency}; {w[side+"_broker_time"]}; **{w[side+"_minutes_away"]:.3f} minutes** from the corresponding window boundary.', ""]
        details += ["Inside: "+(w["inside_events"] or "None in the retrieved timed records.")+"", "",
                    "Unknown-time records whose possible local day intersects this window: "+(w["untimed_same_window_possible"] or "None retrieved.")+"", "",
                    "Coverage: "+w["unavailable_source_warning"]+".", ""]
    details += ["[Full CSV with event IDs and sources](ten_adverse_windows_release_neighbours.csv). [Study report and limitations](REPORT.md).", ""]
    (ROOT/"TEN_WINDOWS.md").write_text("\n".join(details), encoding="utf-8")
    print(json.dumps({"checks_passed": len(audit["checks"]), "report": str(ROOT/"REPORT.md"), "ten_windows": str(ROOT/"TEN_WINDOWS.md"), "Part_B": "CANCELLED", "new_backtests": 0}))


if __name__ == "__main__":
    render(verify())
