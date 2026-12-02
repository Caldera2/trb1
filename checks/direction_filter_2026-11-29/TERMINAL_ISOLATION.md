# Research tester isolation

**Scope:** only `checks/risk_study/research_terminal/config/assistant.ini`; the installed MT5 terminal and its configuration were not changed.

- Before: `[MCP.MetaEditor] Enable=1`; `[MCP.MetaTrader] Enable=1`; MetaTrader endpoint port 22346.
- After: both `Enable=0`; endpoints and credentials were left intact and are not reproduced here.
- Reason: the research terminal's tester launch logged a bind error because port 22346 was already owned by the running live terminal, PID 6040. Disabling these bridges in the portable research terminal isolates it from the live bridge so it can run a tester without claiming the live port.
- Verification: the main terminal remains PID 6040 and continues to own port 22346. The research terminal was not running while the configuration was changed.
- Undo: in this research-only file, set `Enable=1` under `[MCP.MetaEditor]` and `[MCP.MetaTrader]`. Do not change the main terminal's `assistant.ini`.
