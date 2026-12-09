# Rollback Guide

The refactor is a separate branch from `codex/trb1-v42-forward-demo`; do not merge it into a deployment or main branch without review. To abandon it, stop using the refactor checkout and return to the forward-demo branch. No operating terminal, account profile or runtime data was changed. No Git history is rewritten.

For a partial migration rollback, use the manifest to restore the original tracked paths from the parent commit. Keep root compatibility shims until all supported builders, native fixtures and external references no longer need them. Never delete the historical `checks/` tree as a rollback shortcut.
