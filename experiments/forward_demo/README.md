# Forward-demo adapter

This directory contains the forward-only operational adapter. It is separate from the frozen strategy engine under `src/mql5/`. `routing/ORB_V42_Execution_Routing.mqh` carries the explicitly named independent-routing experimental treatment.

The files under `forward_demo/` at the repository root are short include-path compatibility shims for historical manifests and source consumers. They do not contain a second implementation. Build and deployment changes require separate review and the order-disabled candidate remains the only default.
