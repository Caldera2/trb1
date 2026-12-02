# Private GitHub backup and local runtime

Repository: https://github.com/Caldera2/trb1

Source, reports, scripts and research evidence are stored in Git. Large compiled binaries, portable MT5 programs and historical data are preserved separately in the private `snapshot-2026-12-02` release as deduplicated ZIP objects with a path/checksum manifest. Credential configuration, private keys, browser login caches, rebuildable Python cache and Git internals are excluded. Reachable Git history is preserved by the normal Git push.

The backup is complete only when a verification record says VERIFIED. Before deleting a local folder, check the pushed commit and the release assets. Nothing in this backup task deletes local files.

## Restore

Install Git, GitHub CLI and Python, sign in to the private repository, then clone the source. Download the full workspace assets into a separate folder with enough free disk space:

```powershell
git clone https://github.com/Caldera2/trb1.git
gh release download snapshot-2026-12-02 --repo Caldera2/trb1 --dir C:\ORB-backup-assets
python trb1\tools\restore_release_backup.py C:\ORB-backup-assets C:\ORB-restored
```

Use an empty restoration destination. The restorer checks ZIP and content SHA-256 values and recreates duplicate paths as independent files. It does not start MT5. Login credentials must be supplied separately when configuring a new research terminal.

## What runs locally

At the 2 December audit, the main MT5 executable is under `C:\Program Files\MetaTrader 5`, and installed ORB/logger binaries are in `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts`. Their hashes remain the frozen ORB `4df0ad17…f93f6d27` and logger `622e7f2e…d4384`. They are outside `trb1`. Active companion scripts run from the separate `C:\Users\HP\OneDrive\Desktop\trading bot` project. This does not authorize deleting that project or the MT5 installation/data folder.

GitHub stores the backup; it does not execute an MT5 trading terminal. The installed EA still requires a running, connected PC or a separately configured compatible hosted terminal. Deleting `trb1` removes local development/research copies, scripts and reports; installed independent programs can continue only while their own runtime files, charts, inputs and account connection remain available. No EA installation, chart/risk setting or trade is changed by this backup.
