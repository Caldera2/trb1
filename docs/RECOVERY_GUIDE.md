# Recovery Guide

A restart resumes only the same exact run after account/server identity, position/order attribution, durable journal, risk state and leases reconcile. Unknown requests retain their margin and duplicate reservations until broker history resolves them. Broken state fails closed. The persistent STOP and 5% high-water drawdown latch do not reset automatically. New entries stop on halt; protected management of experiment-owned positions remains active, and owned pending orders are canceled only when broker access permits.

See the exact sequence in [the forward runbook](../checks/forward_demo/INSTALL_RUNBOOK.md). Restore preserved automation only after stop, reconciliation and zero experiment-owned exposure.
