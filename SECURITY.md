# Security Policy

TRB1 handles broker identities, terminal state and research data. Do not commit credentials, exact account IDs, terminal data paths, private approvals, account histories, runtime journals or unapproved datasets. `.validation/` and operational reports stay outside Git.

Report a suspected credential or account-data exposure privately to the repository owner, not in a public issue. Identify the affected path and commit without copying the secret into the report. Do not rewrite Git history or force-push; coordinate any history remediation separately.

CI runs offline and must never receive trading-account credentials or connect to MetaTrader. The sealed validation holdout is excluded from content scanning and must not be opened by audit automation.
