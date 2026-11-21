# Unaccepted logging candidate

Added diagnostic-only helpers and log calls for L1–L4. Preserved all trading conditions, return values, existing call order, 76 inputs, include files and durable state keys. L3 retains the original combined condition and logs the combined cause as explicitly requested.

Compilation produced warning 83 for an unchecked OrderSelect return in the new context helper. Under the user's stop-on-failure instruction, this candidate was not installed and no regressions, restart checks or log fixtures were run. Candidate files, full diff, changed-line inventory and compiler output are retained for review.

The workspace source/binary were restored to the validated reference. Installed and workspace EA hash remains aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17. No demo package work or chart activation occurred.
