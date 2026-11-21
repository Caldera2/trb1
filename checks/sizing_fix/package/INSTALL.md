# Install this exact build

Open the intended MT5 terminal's File > Open Data Folder. Copy the enclosed MQL5 tree into that folder:

* Experts/ORB_EA.mq5 and ORB_EA.ex5
* Include/ORB_Common.mqh **and Include/ORB_Sizing.mqh**
* Scripts/ORB_Range_Check.mq5 and ORB_Range_Check.ex5

Both includes are required because the EA uses angle-bracket includes. Recompile ORB_EA.mq5 in that terminal's MetaEditor and require 0 errors/0 warnings; recompile the diagnostic too if replacing its compiler/platform. A separately compiled binary can have a different hash, so record its own identity. For this supplied native build, build_manifest.json records the exact tested .ex5 size/time/hash. Refresh Navigator. Loading a tester preset does not authorize live-chart EA activation. Keep the frozen forex inputs and distinct magics. Crypto remains parked; do not change spread thresholds to force entries.
