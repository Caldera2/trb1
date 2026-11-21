"""Join official release dates to the completed descriptive tick analysis."""
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent


def export(name, rows):
    rows = list(rows)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def money(value):
    return "—" if value is None else f"{value:+.2f}"


def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"] +
                     ["| " + " | ".join(str(cell).replace("|", "/").replace("\n", " ") for cell in row) + " |" for row in rows])


def main():
    rows = json.loads((OUT / "part_a_trades.json").read_text())
    metrics = json.loads((OUT / "part_a_metrics.json").read_text())
    official = json.loads((OUT / "official_releases.json").read_text())
    releases = {}
    for event in official["events"]:
        releases.setdefault(event["date"], []).append(event)
    for row in rows:
        events = releases.get(row["date"], [])
        row["named_source_0830_release_day"] = bool(events)
        row["named_source_0830_releases"] = "; ".join(e["agency"]+": "+e["release"] for e in events)
        row["official_release_sources"] = "; ".join(sorted({e["source_url"] for e in events}))
        row["open_15_30_on_named_release_day"] = row["open_at_15_30"] and bool(events)
    held = sorted((r for r in rows if r["open_at_15_30"]), key=lambda r: (r["date"], r["symbol"]))
    released = [r for r in held if r["named_source_0830_release_day"]]
    other = [r for r in held if not r["named_source_0830_release_day"]]
    worst = sorted((r for r in rows if r["worst_5min_pnl_change_USD"] is not None), key=lambda r: r["worst_5min_pnl_change_USD"])[:10]
    assert len(held) == 9 and len(released) == 3
    assert abs(sum(r["net_USD"] for r in held) - sum(r["net_USD"] for r in released) - sum(r["net_USD"] for r in other)) < 1e-9
    assert all(r["worst_5min_end"][11:16] < "15:25" for r in worst)
    snapshot_ages = [r[f"quote_age_seconds_{clock}"] for r in rows for clock in ("15_20", "15_25", "15_30", "15_35", "15_45", "16_00") if r[f"quote_age_seconds_{clock}"] is not None]
    group_rows = []
    for symbol in ("EURUSD", "GBPUSD", "USDJPY", "COMBINED"):
        subset = [r for r in rows if symbol == "COMBINED" or r["symbol"] == symbol]
        exposed = [r for r in subset if r["open_at_15_30"]]
        news = [r for r in exposed if r["named_source_0830_release_day"]]
        group_rows.append({"symbol": symbol, "trades": len(subset), "baseline_net_USD": round(sum(r["net_USD"] for r in subset), 2),
                           "held_at_15_30": len(exposed), "held_share_percent": 100*len(exposed)/len(subset),
                           "held_trades_eventual_net_USD": round(sum(r["net_USD"] for r in exposed), 2),
                           "held_and_named_release": len(news), "held_release_trades_eventual_net_USD": round(sum(r["net_USD"] for r in news), 2),
                           "held_15_25_to_16_00_change_USD": sum(r["pnl_change_USD_15_25_to_16_00"] for r in exposed),
                           "all_15_25_to_16_00_change_USD": sum(r["pnl_change_USD_15_25_to_16_00"] for r in subset)})
    export("part_a_all_137_trades.csv", rows)
    export("positions_open_15_30.csv", held)
    export("ten_largest_adverse_5min.csv", worst)
    export("part_a_summary.csv", group_rows)
    with (OUT / "daily_clock_relation.csv").open(encoding="utf-8", newline="") as file:
        clock_rows = list(csv.DictReader(file))
    for row in clock_rows:
        same_day = [r for r in rows if r["date"] == row["date"]]
        events = releases.get(row["date"], [])
        row.update(named_source_0830_release_day=bool(events),
                   named_source_releases="; ".join(e["agency"]+": "+e["release"] for e in events),
                   official_source_urls="; ".join(sorted({e["source_url"] for e in events})),
                   baseline_entries=len(same_day), positions_open_15_30=sum(r["open_at_15_30"] for r in same_day))
    export("daily_clock_relation.csv", clock_rows)
    assert len(clock_rows) == 91
    assert sum(r["positions_open_15_30"] for r in clock_rows) == len(held)
    assert all(r["US_release_broker"] == "15:30" and r["US_release_Lagos"] == "13:30" for r in clock_rows)
    summary = {"recorded_utc": datetime.now(timezone.utc).isoformat(), "per_pair_and_combined": group_rows,
               "trades": 137, "held_1530": 9, "held_calendar_dates": len({r["date"] for r in held}),
               "held_on_named_release_dates": 3, "named_release_dates": len(releases), "named_release_records": len(official["events"]),
               "held_release_eventual_net_USD": round(sum(r["net_USD"] for r in released), 2),
               "held_release_15_25_to_16_00_change_USD": sum(r["pnl_change_USD_15_25_to_16_00"] for r in released),
               "max_snapshot_quote_age_seconds": max(snapshot_ages),
               "largest_quote_gap_seconds_while_open": max(r["max_gap_seconds_while_open"] for r in rows),
               "all_entry_quotes_matched": all(r["entry_quote_match"] for r in rows),
               "all_exit_quotes_matched": all(r["exit_quote_match"] for r in rows),
               "all_costs_zero": all(r["all_costs"] == 0 for r in rows),
               "calendar_days": len(clock_rows), "new_backtests": 0, "variant_status": "NOT STARTED — Part A delivered first",
               "controls_status": "Saved frozen regression reconciled; no fresh control rerun in Part A"}
    (OUT / "PART_A_RESULTS.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    report = ["# Part A — US 08:30 ET exposure in the frozen baseline", "", "18 November 2026. Descriptive analysis only; 22 July–20 October 2026 inclusive.", "",
              "**Nine of 137 trades (6.57%) were open at 15:30 broker, across eight dates. Three trades (2.19% of all trades) overlapped an 08:30 statistical-release day in the named BLS/BEA/Federal Reserve Board schedules. The nine trades eventually made +$46.94; the three release-day trades made +$15.51. These totals are not news-attributable profits and do not estimate a 15:00-exit variant.**", "",
              "The sample contains relatively few positions at this particular clock window. That alone does not establish whether an earlier exit helps: much of their eventual profit was already floating beforehand, and the full 15:00 exit experiment has not run.", "",
              "## Baseline and exposure summary", "",
              table(["Pair", "Trades", "Baseline net", "Held 15:30", "%", "Held trades eventual net", "Held on named-release days", "Those trades eventual net"],
                    [[r["symbol"], r["trades"], money(r["baseline_net_USD"]), r["held_at_15_30"], f'{r["held_share_percent"]:.2f}', money(r["held_trades_eventual_net_USD"]), r["held_and_named_release"], money(r["held_release_trades_eventual_net_USD"])] for r in group_rows]), "",
              "The saved final regression reconciles exactly to EURUSD **47 / +50.15**, GBPUSD **49 / −27.16**, USDJPY **41 / +61.24**, combined **137 / +84.23**. These are existing native runs, not newly executed controls. The older USDJPY +61.96 / combined +84.95 reconstruction was not used. Frozen research binary and all three frozen preset hashes matched before analysis; see [input_manifest.json](input_manifest.json).", "",
              "## Every position held across 15:30", "",
              "All times below are broker time. 'No named release' means no matching 08:30 statistical release in the defined agency scope; it does not mean no US news.", "",
              table(["Date", "Pair / entry order", "Side / lots", "Entry", "Exit", "Eventual net", "08:30 named-source release"],
                    [[r["date"], r["key"], f'{r["side"]} {r["lots"]:.2f}', r["entry_time"][11:], r["exit_time"][11:], money(r["net_USD"]), r["named_source_0830_releases"] or "No named release"] for r in held]), "",
              "## Tick-based unrealised P&L snapshots", "",
              "USD, rounded to cents. A dash means the trade had already closed; it is not a zero profit. Snapshot quotes are the last recorded executable bid/ask at or before the exact instant. The 15:30 mark may consequently be the last pre-release quote, rather than the first tick after the release. Full statuses, milliseconds and quote ages are retained for all **137** trades in [part_a_all_137_trades.csv](part_a_all_137_trades.csv).", "",
              table(["Date / pair", "15:20", "15:30", "15:35", "15:45", "16:00", "Change 15:25→16:00"],
                    [[r["date"]+" "+r["symbol"], *[money(r["unrealised_USD_"+t]) for t in ("15_20", "15_30", "15_35", "15_45", "16_00")], money(r["pnl_change_USD_15_25_to_16_00"])] for r in held]), "",
              "For the interval change, a closed trade contributes its actual realised net, while an open trade contributes its floating P&L. This avoids discarding a TP or SL occurring during the interval. Trades closed before 15:25 have zero change over that interval.", "",
              table(["Scope", "EURUSD", "GBPUSD", "USDJPY", "Combined"],
                    [["Trades held at 15:30", *[money(r["held_15_25_to_16_00_change_USD"]) for r in group_rows]],
                     ["All 137 baseline trades", *[money(r["all_15_25_to_16_00_change_USD"]) for r in group_rows]]]), "",
              f'The three held trades on named-release days changed by **{money(summary["held_release_15_25_to_16_00_change_USD"])}** from 15:25 to 16:00. Again, this is a time-window description, not a causal estimate.', "",
              "## Ten largest adverse rolling five-minute changes while open", "",
              "Windows are ranked by the most negative change in liquidatable USD P&L. Each start/end lies inside the open position. The nominal start is exactly five minutes before the end; the mark uses the latest prior quote, whose timestamp and age are in the CSV. This differs from a candle's high-to-low range, a stop-loss cash amount and a final trade loss.", "",
              table(["Date / pair / order", "Nominal start", "End", "P&L change", "Signed move, pips", "Named-release day?"],
                    [[r["date"]+" "+r["key"], r["worst_5min_start"][11:], r["worst_5min_end"][11:], money(r["worst_5min_pnl_change_USD"]), f'{r["worst_5min_signed_price_pips"]:.2f}', "Yes" if r["named_source_0830_release_day"] else "No named release"] for r in worst]), "",
              "**All ten windows occurred before 15:25 broker.** A release later on the same date does not make an earlier move a release reaction. These observations do not establish how many losses an earlier daily exit would remove. See [ten_largest_adverse_5min.csv](ten_largest_adverse_5min.csv) and the all-trade table for every trade's maximum.", "",
              "## Release-source rule and complete daily clock table", "",
              "Mark a day only if an official BLS, BEA or Federal Reserve **Board** schedule lists a statistical release at exactly **08:30 America/New_York**. Speeches, other times, regional Fed surveys and other agencies are outside this named-source rule. No claim of 'high impact' is inferred from a source or time. This is not an exhaustive calendar of US news.", "",
              f'The parsed schedules contain **{len(official["events"])} release records on {len(releases)} dates** in the sample. All selected events and URLs are in [official_0830_releases.csv](official_0830_releases.csv); source coverage, method and snapshot hashes are in [official_releases.json](official_releases.json). The workstation received HTTP 403 on a direct BLS fetch; the official pages were successfully read with the web tool and source-linked line snapshots were saved in `release_sources/`. No secondary calendar was substituted.', "",
              "Sources: [BLS July](https://www.bls.gov/schedule/2026/07_sched_list.htm), [August](https://www.bls.gov/schedule/2026/08_sched_list.htm), [September](https://www.bls.gov/schedule/2026/09_sched_list.htm), [October](https://www.bls.gov/schedule/2026/10_sched_list.htm); [BEA full schedule](https://www.bea.gov/news/schedule/full); Federal Reserve Board [July](https://www.federalreserve.gov/newsevents/2026-july.htm), [August](https://www.federalreserve.gov/newsevents/2026-august.htm), [September](https://www.federalreserve.gov/newsevents/2026-september.htm), [October](https://www.federalreserve.gov/newsevents/2026-october.htm). No Board statistical release was scheduled for 08:30 in those monthly sections. Other scheduled times and speeches are excluded.", "",
              "The held release-day trades were USDJPY on **13 August** (PPI), EURUSD on **11 September** (CPI/Real Earnings), and USDJPY on **14 October** (CPI/Real Earnings), as shown in the BLS monthly schedules above.", "",
              "There are **91 calendar rows / 65 weekdays** in [daily_clock_relation.csv](daily_clock_relation.csv), including the named-source release flag, all release names/URLs, baseline entry count and 15:30 position count for every date. Throughout this entire window:", "",
              table(["Clock relation", "Value"], [["New York", "UTC−4 / EDT"], ["Broker", "UTC+3 / EU summer"], ["Broker minus New York", "+7 hours"], ["08:30 New York", "12:30 UTC = 15:30 broker = 13:30 Lagos"]]), "",
              "The EU change is **25 October 2026** and the US change **1 November 2026**, both after the study ends. There is no mismatch week inside this window. On 26–30 October, 08:30 New York would instead map to 14:30 broker; from 2 November it maps to 15:30 again. Those later dates are explanatory only and are excluded from all study metrics.", "",
              "## Data checks and limits", "",
              f'- **137/137 entry and 137/137 exit prices** matched the executable side of a recorded tick in the native report second. No exit-time fallback was needed. Maximum observed gap between in-position ticks: **{summary["largest_quote_gap_seconds_while_open"]:.3f} seconds**. Maximum age of a sampled anchor quote, including 15:25: **{summary["max_snapshot_quote_age_seconds"]:.3f} seconds**.',
              "- This broker's returned tick epoch fields carry broker wall-clock labels in these records. The explicit probe matched the known entry at the report label; subtracting three hours did not. The current tick was also labelled two hours ahead of UTC in November. All 137 entry/exit quote matches validated that convention. UTC objects used for API requests are carriers for those labels, not a claim that the report time is real UTC. See [research_probe.json](research_probe.json).",
              "- Longs mark to Bid and shorts to Ask. EURUSD/GBPUSD P&L uses the USD contract calculation. USDJPY uses simultaneous inverse conversion: Ask for JPY proceeds, Bid for JPY liabilities. Floating marks are reconstructed estimates, not a recorded historical account-equity field. The maximum absolute reconstructed exit-versus-deal residual was **$0.00550** for USDJPY, consistent with cent-level rounding/conversion differences; EURUSD/GBPUSD residuals were negligible. Full residuals and raw precision are preserved.",
              "- All saved deal commissions and swaps were zero. Future costs, spread/slippage differences and revised or unavailable history can change results. Native deal fills and realised profit are retained rather than replaced by a theoretical stop or TP fill.",
              "- The combined figures merge fixed trades from three independent single-symbol runs, each originally sizing from its own $993 account. They do not rerun shared-account sizing, margin, simultaneous execution or guard interactions.",
              "- The sample is small, already inspected and restricted to three forex pairs. Release schedules were obtained retrospectively in November, not from a point-in-time archive from before each trade. The named-source scope omits other 08:30 agencies, regional Fed surveys, other release times and unscheduled news. No causal link or trading edge is claimed.",
              "- A daily 15:00 exit would also affect positions on days without a named 08:30 release. Neither the nine-position count nor the 15:25→16:00 marking substitutes for that counterfactual test.", "",
              "## Stopping point", "",
              "**Part A is delivered first. Part B is NOT STARTED.** No variant, control backtest, preregistration for the variant, parameter sweep, EA-source edit or compilation occurred. Part B remains pending review of these descriptive tables. Its preregistration must precede its first variant run and the three fresh controls must pass before the variant; none is claimed here.", "",
              "The separate portable research terminal was started with an empty chart profile and automated trading disabled, its executable/data path and demo identity were asserted before reading ticks, and it was closed gracefully after retrieval. The installed live terminal remained **PID 13000**, with its original start time. No live chart, EA, input, preset, profile, Algo switch, order or position was changed by this task. See [research_launch.json](research_launch.json) and [research_cleanup.json](research_cleanup.json).", ""]
    (OUT / "PART_A_REPORT.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
