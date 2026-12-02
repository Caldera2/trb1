# Equity logger startup retry draft — 1 December 2026

Status: isolated draft only. The installed logger, live account, chart settings and existing CSV files were not changed. The runtime review identifies an account switch on 23 November where the logger restarted while currency was empty and returned INIT_FAILED, so no timer remained to retry.

The draft starts its existing 60-second timer and waits for a nonempty account, server and currency before the initial sample. It still stops on malformed identity, inability to start the timer, CSV or sampling errors, and account changes after startup. It refuses tester mode in its actual production path. It does not automatically resume an already attached logger after identity disappears while sampling, and cannot recover data from the outage.

The draft and an isolated 13-scenario no-file/no-account mocked lifecycle harness compile with zero errors/warnings. The harness extracts the draft initialization and timer functions and supplies fake account, timer and Sample functions. It ran in a dedicated tester copy after the user authorized a temporary scanner pause: 13/13 mocked lifecycle checks passed. The mock results are recorded in ../signal_retry_draft_2026-11-30/dedicated_results/logger/logger_results.txt. The scanner was resumed afterward; see the signal retry review for the terminal-selection caveat. This mock does not establish real account startup, CSV recovery, monthly rotation, or durable writes.

Before adoption, execute the mock harness and verify real startup/account switch, file corruption refusal, peak recovery, month rollover and duplicate-minute suppression in a safely isolated environment. Any reattachment or replacement of the running logger remains a separate deployment/chart action.
