# Demo setup checklist — after manifest review

Reference: **4df0ad17…f93f6d27**, 140,802 bytes, build 6230. This package has not attached charts or started an EA.

- [ ] Review MANIFEST and the 76-input diff; check the installed EA SHA-256. Includes **ORB_Common.mqh and ORB_Sizing.mqh** are required. Keep this compiled EA frozen; do not recompile or retune it.
- [ ] Confirm **Headway-Demo / USD / demo**, currently login **5636781**, hedging; verify the intended account before activation. No manual trades and no other EAs on **EURUSD, GBPUSD, USDJPY**; inspect Trade and History. Confirm no existing positions/pending orders conflict. Keep PC/VPS powered, connected, awake and time synchronized.
- [ ] Check Market Watch names **exactly**: EURUSD, GBPUSD, USDJPY. A suffix/account change needs review. Open three **M5** charts after approval. Load `ORB_EURUSD_DEMO.set`, `ORB_GBPUSD_DEMO.set`, `ORB_USDJPY_DEMO.set` respectively; confirm magic **26021201 / 202 / 203**, sizing **equity/0**, risk **0.5**, verbosity **2**. Turn Algo Trading on and allow algorithmic trading for each instance. Do not change any other input.
- [ ] **Commission check before attaching:** identify account type (Standard/Raw/etc.) from account portal/specification. Market Watch → Specification: record contract size, tick size/value, min/step lots, execution, sessions and swap. Toolbox → History → Deals: expose **Commission, Fee, Swap, Profit, Volume, Symbol, Comment**; include entry and exit rows. Record commission per lot **per side vs round trip**, any minimum charge, currency, and any separate commission balance postings. Confirm the published schedule for this exact demo/account type with the broker if absent; a zero history field with no trades is not a confirmed zero schedule. Tester costs were zero commission; record differences before interpreting P&L.
- [ ] First natural trade per pair: position **magic and log prefix** must match its final preset. Verify original SL/TP and `SIZING native_SL_loss <= budget`, with final volume matching history. Review the first day's whole Experts log yourself. Save raw history and logs daily.
- [ ] **Mon 26 Oct:** run the existing ORB_Range_Check on EURUSD, diagnostic date 2026.10.26, SERVER 08:00, 30-minute range, broker standard UTC+120, EU DST=1; use the script's matching input labels. After 08:30 server compare printed high/low with six M5 bars in **[08:00,08:30)** (or all 30 M1 bars), excluding the 08:30 bar. Save output and chart evidence; mismatch → halt/review. Keep this diagnostic on a separate chart so it does not replace an EA instance.
- [ ] Record natural restart cases in **PRE_START 26 Oct–1 Nov**; leave c/d NOT EXERCISED LIVE. **Sun 1 Nov US clock change:** recheck the clock; SERVER session A does not shift with the US. **Mon 2 Nov:** open the official log and record starting equity, open-position carryover and running equity peak before the session. Only trades entered on/after that broker date count toward 2–4 weeks; never reset EA globals/history to start a report.

**Africa/Lagos local clock (UTC+1)** — verify the broker actually follows the frozen EU rule:

| Period | Broker UTC | Range server → Lagos | Cutoff server → Lagos | Exit server → Lagos |
| --- | --- | --- | --- | --- |
| Through 24 Oct, before EU rollback | +3 | 08:00–08:30 → **06:00–06:30** | 12:00 → **10:00** | 17:00 → **15:00** |
| From EU rollback 25 Oct, including 26 Oct and 2 Nov | +2 | 08:00–08:30 → **07:00–07:30** | 12:00 → **11:00** | 17:00 → **16:00** |

Zone 0 is **broker SERVER**, not a London-city clock. Its 08:00 anchor is 05:00 UTC in summer / 06:00 UTC in winter. US rollback on 1 November does not alter these server/Lagos times. Log actual broker time as well as local time.
