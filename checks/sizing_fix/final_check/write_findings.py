"""Format the read-only audit findings without modifying historical reports or production files."""
from pathlib import Path
import json
import csv

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent.parent

def data(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))

def write(name, content):
    (HERE / name).write_text(content, encoding="utf-8")

def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
                     + ["| " + " | ".join(map(str, row)) + " |" for row in rows]) + "\n"

def excerpt(file, start, end):
    lines = (PROJECT / file).read_text(encoding="utf-8-sig").splitlines()
    return "```text\n" + "\n".join(f"{file}:{i}: {lines[i-1]}" for i in range(start, end+1)) + "\n```\n"

files = data("build_after.json")
comparisons = data("USDJPY_line_by_line.json")
net = data("USDJPY_summary.json")
stats = data("forex_minimum_method_summary.json")
sol = data("SOLUSD_installed_source_path.json")

write("README.md", f'''# Two checks before Prompt 4 — 22 October 2026

**installed build is safe at final volume** — in percentage-risk mode, for the intended entry quote and SL, all symbols use a strict native final-volume check and downward reductions. This does not guarantee the realised loss after fills, stop slippage, gaps or costs. Fixed-lot mode intentionally bypasses the percentage budget.

**USDJPY's $0.72 difference is real, already caused by the sizing fix; it is not a table typo.** The original pre-fix report is +$61.96. Both the sizing-fix regression and Prompt 3 are +$61.24. The sole changed trade is the 19 August short: 0.06 → 0.07 lots, same entry/exit prices and times, original-SL loss −$4.29 → −$5.01. Prompt 3's word “unchanged” refers to its immediately preceding, post-fix validation. It does not mean identical to the original pre-fix report.

The installed .ex5 remains **{files['ORB_EA.ex5']['sha256']}**, {files['ORB_EA.ex5']['bytes']:,} bytes. No source, inputs or installed binary changed in these checks; no recompilation, tester run, chart attachment or trade was performed. Native calculation queries are read-only. [Before](build_before.json) / [after](build_after.json) identities and [account snapshot](account_after.json).

* [USDJPY line-by-line reconciliation](USDJPY_RECONCILIATION.md), [every differing field CSV](USDJPY_differences.csv), [full comparison JSON](USDJPY_line_by_line.json).
* [Installed sizing code, quoted lines, SOL result and 51-case provenance](SIZING.md).
* [Forex minimum-volume error figures and definitions](FOREX_ERROR.md), [all 137 fresh native checks](forex_minimum_method_all_137.csv).
* [Reference build and source identities](BUILD.md), [completion record](completion.json).

The 51-case table used the actual EA-shared **MQL5 sizing helper**, compiled into calculation-only scripts; it was not just a separate reference algorithm. It did not invoke the installed .ex5's private CalculateOrder function. The current SOL path is **1.30 lots / $4.94**, matching that native shared-function evidence. All 137 original forex allocations were natively within budget. The largest measured old raw-volume uplift is **1.0133% of budget on USDJPY**, before lot-step flooring; actual positive overshoot at the saved budgets is zero.

This completes the two checks and **stops before Prompt 4**, as requested. The original/current USDJPY deals differ as listed. No demo instances with final magics have been attached, no pre-start or official forward test has begun, and no future restart test has been marked passed.
''')

write("USDJPY_RECONCILIATION.md", '''# USDJPY: $61.96 versus $61.24

The comparison covers every field in all 82 Orders and 83 Deals rows (82 trading deals plus the initial deposit), including time, price, volume, profit, commission, swap and comment. No rows are missing or reordered.

''' + table(["Stage", "Net USD", "Final balance USD"], [[r["stage"], r["net_USD"], r["final_balance_USD"]] for r in net]) + '''
The original files are [basket_run Orders](../../basket_run/USDJPY/orders.csv) and [Deals](../../basket_run/USDJPY/deals.csv); the post-fix files are [sizing_fix Orders](../USDJPY/orders.csv) and [Deals](../USDJPY/deals.csv); the Prompt 3 files are [restart Orders](../../restart/USDJPY/orders.csv) and [Deals](../../restart/USDJPY/deals.csv).

Only this round trip changes:

''' + table(["Record", "Broker time", "Original", "Post-fix / Prompt 3"], [
    ["Entry order/deal 26", "2026-08-19 08:35:00", "SELL 0.06 at 159.211", "SELL 0.07 at 159.211"],
    ["Exit order/deal 27", "2026-08-19 08:56:13", "BUY 0.06 at 159.325; P/L −4.29", "BUY 0.07 at 159.325; P/L −5.01"],
    ["Initial protection", "same entry", "SL 159.325; TP 158.983", "SL 159.325; TP 158.983"],
    ["Entry / exit comment", "same times", "ORB|0|20260819 / sl 159.325", "identical"],
]) + '''
CSV line references are one-based including the header: Orders lines 26/27 change Volume only; Deals line 27 changes Volume only; Deals line 28 changes Volume, Profit and Balance. The 57 subsequent/during-exit Balance fields (Deals lines 28–84 inclusive) are each $0.72 lower. Those are the propagated account balance, not 57 additional differing trade outcomes. Every other time, price, direction, comment and per-deal profit is identical. Commission and swap are unchanged at zero.

At that signal equity was $1002.74 and the 0.5% budget was $5.0137. The old minimum-lot native loss was $0.72 at 0.01, producing a $72/lot estimate and a floored 0.06 lot. Removing that conservative cent effect permits 0.07: native SL loss $5.01, below $5.0137. It exits at the same original SL; −$5.01 − (−$4.29) = **−$0.72**. Later risk budgets are $0.0036 smaller, with no other changed lot-step choice.

The immediately preceding [sizing-fix regression](../REGRESSION.md) already documented this exact change. Its CSV files and Prompt 3's CSV files are **byte-identical**, Orders and Deals. Thus the Prompt 3 net of **$61.24 is correct** and must not be changed to $61.96. The baseline needs to be stated explicitly: unchanged **from the post-sizing-fix run**, not from the original pre-fix report.

[All field differences](USDJPY_differences.csv) include Balance propagation; [full line-by-line checks and file hashes](USDJPY_line_by_line.json). The original/current difference is listed here and work stops before Prompt 4.
''')

write("SIZING.md", '''# Installed final-volume sizing check

## 1. Installed build and send path

**Yes, for percentage-equity sizing.** The installed binary's SHA-256 is aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17. Its source and both includes match the Prompt 3 compile manifest and workspace byte for byte. Build provenance, source inspection and the saved actual EA sizing logs support this conclusion; this is not an executable decompilation or a direct call into a private .ex5 function. [Build identities](BUILD.md).

CalculateOrder uses the quote obtained for that attempt and calls the helper with its final intended SL:

''' + excerpt("ORB_EA.mq5", 608, 621) + '''
The helper obtains risk per lot from the step-aligned maximum reference volume. Its minimum-volume profit query records the minimum-loss diagnostic; it is **not** the per-lot divisor used for candidate sizing:

''' + excerpt("ORB_Sizing.mqh", 19, 29) + '''
The final-volume admission and reduction loop is explicit:

''' + excerpt("ORB_Sizing.mqh", 30, 40) + '''
Native loss must satisfy `final_loss <= budget`, with no price/cash tolerance. An invalid native calculation blocks. If reductions go below minimum, the existing minimum-lot rejection is returned. Margin is checked on the admitted lots at ORB_EA.mq5:630–632. On every retry OpenTrade calls CalculateOrder at line 653 before PositionOpen at line 656; a retry therefore recalculates the quote, sizing and margin. Fixed-lot mode at line 623 intentionally does not enforce percentage-risk sizing.

[OrderCalcProfit documentation](https://www.mql5.com/en/docs/trading/ordercalcprofit) describes a pre-trade estimate in account currency under the current market environment. This check covers the intended quote/SL. A different fill, stop execution, gap, commission or swap can change realised loss. It is not a guarantee of realised loss matching budget.

## 2. Why the earlier statements differ

The bug report describes [the archived pre-fix source](../before/ORB_EA.mq5): line 612 calculates minimum-lot loss, line 616 scales from that loss, and line 619 floors the result without a final native-loss check. That version was changed during the **original sizing fix**. The [exact diff](../source.diff) adds ORB_Sizing.mqh and replaces the extrapolation with the verified helper. [Original changelog](../CHANGELOG.md).

The later **replacement Prompt 1 review** says no code change was needed because that fix was already installed. It means no **additional** change in that review; it does not mean the original defect was left in place. The review reused completed regressions and extended native unit coverage. Prompt 3 recompiled the same corrected source, then repeated the three forex regressions. [Three-build chronology](BUILD.md).

## 3. What produced the 51-case unit table

The table was produced by actual MQL5 calls to **ORB_RiskVolume from the same ORB_Sizing.mqh used by the EA**, followed by a second native OrderCalcProfit at the returned volume. It was not generated solely by reimplementing the sizing formula in Python. It also did **not** call the full EA CalculateOrder or invoke a private function inside the installed .ex5.

* 32 forex/gold rows: [ORB_Sizing_Units.mq5](../ORB_Sizing_Units.mq5), include line 3, helper call line 12. These rows reuse completed native execution.
* 18 crypto rows: [ORB_Prompt1_Crypto_Units.mq5](../prompt1_review/ORB_Prompt1_Crypto_Units.mq5), include line 3, helper call line 22. These were executed for the replacement Prompt 1 review.
* One reduction-boundary row: [ORB_Sizing_Boundary.mq5](../ORB_Sizing_Boundary.mq5), include line 3, helper call line 8. Candidate 0.07 has native loss $2.19 above $2.188407; the helper reduces to 0.06 / $1.87.

The merged [51-case table](../prompt1_review/UNIT_all_51.csv) contains exactly these 32 + 18 + 1 rows: 37 admitted, 14 minimum-lot blocks, all PASS. All scripts compile the helper as their own program; those 51 executions predate the Prompt 3 recompilation. The helper hash is unchanged. We do not present them as 51 calls newly executed inside aa42da3f. [Source/output hashes and row-membership checks](unit_51_provenance.json).

## 4. SOLUSD fixture from 11 September

For supplied range high 99.84, low 99.56, proposed BUY 99.94, SL 99.56 and budget $4.965, the installed source's percentage-sizing path returns **1.30 lots**, native SL loss **$4.94**, ratio **99.4965%**. The historical range is a calculation fixture, not proof of an actual entry or tradability on this close-only account.

The max reference is 100 lots with native loss $380, giving raw 1.306578947… and initial floored candidate 1.30. Native checking admits 1.30 immediately. The old minimum result is $0.03; its 1.65-lot choice has native loss $6.27 and would fail the current check.

This answer is supported by the earlier actual native shared-helper execution: [unit CSV SOL row](../UNIT_table.csv) and [Experts output](../UNIT_actual_experts.log), which print `lots=1.30000000 native=4.94000000`. The unchanged helper is now installed. In this read-only check, fresh native profit queries independently verify the same path and $4.94 loss; [raw values and method disclosure](SOLUSD_installed_source_path.json). No trade/backtest was submitted and the installed .ex5's private function was not called directly.

## 5. Forex sizing error and conclusion

[FOREX_ERROR.md](FOREX_ERROR.md) separates the maximum raw scaling distortion from actual final-volume risk at the 137 saved budgets. All original final allocations are within budget. Maximum raw uplift is 1.0133% on USDJPY, before flooring; its largest absolute distortion is 1.2829%, conservative. Those are measured values at the saved prices/specifications, not a bound on all future trades.

**installed build is safe at final volume** — strict native intended-SL admission applies to all symbols in percentage mode, including the seven-symbol unit fixtures; old precision amplification is no longer the allocation rule. No production change was made here. Future fills and fixed-lot risk remain separate from this conclusion.
''')

rows = []
for symbol, record in stats.items():
    rows.append([symbol, record['trades'], f"{record['SL_distance_pips_min']:.1f}–{record['SL_distance_pips_max']:.1f}",
                 f"{record['max_unfloored_risk_uplift_percent_of_budget']:.4f}%",
                 f"{record['max_absolute_unfloored_risk_distortion_percent_of_budget']:.4f}%",
                 f"{record['max_actual_native_risk_percent_of_budget']:.4f}%", "0.0000%"])
write("FOREX_ERROR.md", '''# Minimum-volume method: forex error at the 137 saved stops

The question has two different numerical answers. **Actual final-volume overshoot at the 137 saved budgets is zero.** The minimum-volume estimate can still distort the raw, unrounded allocation before intentional lot-step flooring. The largest measured positive raw distortion is **1.0133% of budget on USDJPY**; the largest absolute raw distortion is **1.2829%**, also USDJPY, and conservative (negative).

''' + table(["Symbol", "Trades", "SL pips", "Max raw uplift", "Max absolute raw distortion", "Max actual SL risk / budget", "Actual positive overshoot"], rows) + '''
EURUSD/GBPUSD's raw distortion is zero to the displayed precision (floating noise below 0.000000001 percentage points). The actual broker min volume/step is 0.01 on each symbol. Every emulated old-method final volume exactly matches the original saved volume; every newly queried native final loss matches the previously saved native risk. No realised exit loss or slippage is included in this table.

For each saved entry/SL pair, using its own actual budget B:

* m = native loss at minimum volume v_min.
* c = native loss at the broker's large, valid reference volume / reference volume.
* Old estimate per lot c_min = m / v_min; old raw volume = B / c_min.
* Raw risk distortion (% of B), before flooring = `100 * (c / c_min − 1)`.
* Actual sizing error after the original flooring/clamps = `100 * (native_loss(old_final_lots) / B − 1)`; positive overshoot is max(0, that value).

The raw figure measures amplification of the minimum-lot cash quantization, without treating deliberate step-rounding under-allocation as a precision defect. It uses a large native reference to minimise its own quantization. These are maxima across the **137 supplied prices/stops and saved budgets**, not a mathematical guarantee for different budgets, future quotes/specifications, or arbitrary narrower stops. No universal half-cent rounding assumption is made. Native estimates use the current account environment; the equality with all saved native final losses is explicitly checked. [Native API documentation](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercalcprofit_py).

USDJPY maximum uplift: 7 August 09:00 SELL, entry 158.331, SL 158.395 (6.4 pips), budget $5.11185. Minimum 0.01 loss $0.40 implies $40/lot; a large reference gives $40.4053/lot. Raw risk would be 1.01325% above budget before flooring. The actual original allocation floors to 0.12; native SL loss is $4.85, only 94.8776% of budget, so there is no actual overshoot.

USDJPY largest absolute distortion: 11 August 09:20:02 BUY 159.240, SL 159.185 (5.5 pips), budget $5.08725. Minimum loss $0.35 implies $35/lot versus large-reference $34.551/lot, a raw risk difference of −1.282857% of budget. Actual 0.14-lot native loss is $4.84, 95.1398% of budget.

The claim that the forex minimum-volume error is always below 1% is therefore too broad: the observed raw positive error reaches 1.0133%, and the absolute conservative distortion reaches 1.2829%. Nonetheless, **none of the 137 original final allocations exceeds budget**, and the installed corrected method now explicitly checks native loss at its final volume. [All native per-trade calculations](forex_minimum_method_all_137.csv), [summary and worst-case rows](forex_minimum_method_summary.json).
''')

write("BUILD.md", f'''# Unchanged reference build for the two checks

Installed binary: `{files['ORB_EA.ex5']['installed_path']}`

Size: **{files['ORB_EA.ex5']['bytes']:,} bytes**. UTC modification: **{files['ORB_EA.ex5']['mtime_UTC']}**.

SHA-256: **{files['ORB_EA.ex5']['sha256']}**.

''' + table(["File", "SHA-256"], [[name, f"`{record['sha256']}`"] for name, record in files.items()]) + '''
The workspace and installed copies match. All hashes, sizes and modification times are unchanged between [before](build_before.json) and [after](build_after.json) this check. No source, inputs or binary was changed; no compiler or tester was launched.

Chronology:

| Stage | EA binary hash | Source / result |
| --- | --- | --- |
| Original, pre-sizing fix | 41c2bdc38624f0114dd3f05704bbed2a4291068001df9ca02225dc1bd16a33bf | Source 5e06fe4c…; minimum-volume scaling; USDJPY +61.96 |
| Completed original sizing fix | 38880671ec039ecaa1827e93dd77fba39b62fe287b1e0c2d2020f25d6fa9d6b2 | Source 342dc6da… plus ORB_Sizing; USDJPY +61.24 |
| Replacement Prompt 1 review | same 38880671… | No additional production change; 51-case shared-helper evidence |
| Prompt 3 recompile, current installed | aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17 | Same corrected project MQL source; fresh 137-trade regression; USDJPY +61.24 |

Provenance: [pre-fix manifest](../before_manifest.json), [original sizing-fixed manifest](../build_manifest.json), [review snapshot](../prompt1_review/verification_before.json), [Prompt 3 manifest](../../restart/build_manifest.json), [Prompt 3 compiler log](../../restart/ORB_EA.compile.log).

**The installed aa42da3f… binary is the recorded compiler output used for Prompt 3's fresh EURUSD/GBPUSD/USDJPY regressions: 47 + 49 + 41 = 137 trades.** [Regression summary](../../restart/regression_results.json), [all 137 trade comparisons](../../restart/all_137_trade_comparison.csv). Its project MQL source hashes match the sizing-fixed source; its binary differs from the prior compile and is not represented as byte-identical. The reason for that compiler-output size/hash difference was not established by this audit.

This is a read-only reference report, not the Prompt 4 forward-test package. No final magic presets, chart deployment, pre-start record or official forward-test record has been created. Work stops here under the user's explicit two-check instruction.
''')

# Verify all local links in this delivery and preserve production identities once more.
import re
from hashlib import sha256
checked = 0
for document in HERE.glob("*.md"):
    for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
        if link.startswith(("https://", "http://", "#")):
            continue
        assert (document.parent / link.split("#")[0]).exists(), (document, link)
        checked += 1
for name, record in files.items():
    assert sha256(Path(record["installed_path"]).read_bytes()).hexdigest() == record["sha256"], name
    assert sha256(Path(record["workspace_path"]).read_bytes()).hexdigest() == record["sha256"], name
write("document_integrity.json", json.dumps({"local_links_checked": checked, "all_exist": True,
    "production_source_and_binary_unchanged": True, "prompt_4_started": False}, indent=2) + "\n")
print(f"Wrote final-check findings; {checked} valid local links; installed build unchanged; stopped before Prompt 4.")
