# Testing Guide

The offline baseline is Python compileall plus unittest discovery. Keep tests for risk, margin reservations, calendar, portfolio admission, independent routing, duplicate signals, safety stops and recovery.

Native compile/test tools stage source and standard headers in ignored `.validation/` directories. Use the registered builders for V4.1 and V4.2 specialized routing fixtures; those fixture sources are overlays and are not valid when compiled without the builder. The forward capital fixture is no-send and runs only in the isolated portable Strategy Tester. No test is permitted to submit to the operating account.

CI uses full Git history because frozen-source tests read historical commits. It runs Python/config/docs checks only. Native MetaEditor compilation requires a supported Windows MT5 environment and is reported separately.
