# Disarmed Build Validation

**Status:** local review build only. No demo order submission, tester run, or installation into the operating terminal.

- Strategy source baseline: `5852791155e9cce8bacf000d6c4400b8589b5fe5`
- Engineering baseline: `036fc6ca9c54915ea3eb4f2812acb15688c53d0b`
- Documentation baseline: `2bb93009d3c90c8ae82d2ceb7bdd66761cd8763f`
- Build profile: `review_only`; run ID `review_only`; account login `0`; `InpForwardEnabled=false`; all 21 modes Shadow; Restricted mask `0`; five instruments.
- Native compiler result: MetaEditor `Result: 0 errors, 0 warnings`.
- The builder verified each native strategy source file against both the strategy and engineering baseline commits before staging.
- The EA was compiled from staging under repository `.validation`; the binary is intentionally excluded from Git.
- Source SHA-256: `7498b775373645d0e0236d4bd158cafd6cb5edfec34303d7fcab3974644094c4`
- Compiled review EA SHA-256: `6f2bbcdf9d77dc7dbf65a5233b7ea336f1933159d436576a55da65a45f13140b`
- Forward adapter SHA-256: `bffa4b65330fb8d9795461bef7ee398a13d3b55080945a4e9b609e2042175573`
- Builder SHA-256: `615229bd357ab165de3e52c23d4f4892862d4c760725c814ede3ad75ce68198d`

An approved-plan code path was separately compiled with a synthetic account ID and nonexistent data directory. Its generated presets set `InpForwardEnabled=true`, `InpV32ShadowMask=0` (all 21 independently Active), `InpV32RestrictedMask=0`, risk at 0.10%/0.50%/1.00%, and it embedded the approved run dates with broker-clock normalization. This local-only binary was never attached and cannot match the existing MT5 data directory.

The local review build manifest is preserved in [REVIEW_BUILD_MANIFEST.json](REVIEW_BUILD_MANIFEST.json); its compiled binary remains in ignored `.validation/forward-review-v42-verified/`. `forward_demo/presets/` contains human-labeled, disarmed copies for inspection, not a deployment package. The five presets in a real approved package are regenerated from the frozen commit, run ID, account and symbol, and must be individually reviewed before attaching anything.
