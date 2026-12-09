# Monitoring Guide

The supervisor, deal collector and report generator live in `monitoring/`; original `tools/trb1_forward_*.py` paths are import/CLI shims. Runtime journals, approvals, datasets and dashboards belong outside Git. The report separates reconciled actual broker-demo outcomes from hypothetical Shadow outcomes and attributes results only by run, magic, symbol, strategy and deal identity.

The daily report includes net P/L, equity/balance, win rate, profit factor, expectancy in R, drawdown, strategy/instrument/session breakdown, MFE/MAE, costs, consecutive losses, rejected/missed signals and execution/recovery errors. A report is descriptive, not a strategy qualification.
