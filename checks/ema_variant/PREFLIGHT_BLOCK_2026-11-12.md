The read-only audit is complete and saved in [the report](C:/Users/HP/OneDrive/Desktop/trb1/checks/demo_package/logs/config_drift/state_now/report_2026-11-12.md). It includes the full [input-by-input comparison](C:/Users/HP/OneDrive/Desktop/trb1/checks/demo_package/logs/config_drift/state_now/input_comparison_2026-11-12.md) and [CSV](C:/Users/HP/OneDrive/Desktop/trb1/checks/demo_package/logs/config_drift/state_now/input_comparison_2026-11-12.csv).

Key findings:

- MT5 was connected, the equity logger was writing, and the account was flat with no pending orders.
- All three pairs have EMA filtering off, 0.45% risk, daily loss limit disabled, unlimited entry count, and the additional `InpHoldLosingToSL=true` input.
- The installed EA is v1.03 (`9c1fa3…`), not the frozen v1.00 binary (`4df0ad…`). Both includes match the frozen manifest. The original `.set` files and archived frozen profile are intact, but the active profile with “Frozen” in its name has since been modified; USDJPY is saved as H1.
- The source uses the M5 `InpSignalTF` for signal logic and M1 for range reconstruction. H1 changes the USDJPY chart display, not those calculations; this conclusion is from source review, not a live H1-vs-M5 test.

**Yes, EMA-off was deliberate on my part.** I interpreted your request for more trades by disabling that filter. You asked for more trades, but didn’t specifically choose the EMA filter as the mechanism. I should have made that distinction clear before changing it.

One arithmetic correction: at the audited equity of **$1,113.94**, 0.45% is about **$5.01**, not $4.50. No MT5 settings or charts were changed during this audit.