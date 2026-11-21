# Native anomalies and safe rejections

**STOPPED: sizing precision defect found in read-only calculations.** SOLUSD illustration: $4.965 budget, 1.65 lots selected from the minimum-volume estimate, but native full-volume SL loss $6.27. Crypto native runs placed no orders. Further native testing stopped; EA source/defaults/binary remain unchanged. See [reproduction and evidence](BUG_REPORT.md). The reconstruction below analyzes already-saved trades only.

Times inside native warnings are terminal log times; dates inside EA messages are simulated broker times. History-preparation failures occurred before the EA initialized and are not execution retcodes.

## EURUSD: range coverage

```text
2026.09.08 08:30:00   ORB [EURUSD / 26021101] ORB|0|20260908 M1 coverage 29/30 (history unavailable or missing minutes)
```

## GBPUSD: range coverage

```text
2026.09.08 08:30:00   ORB [GBPUSD / 26021102] ORB|0|20260908 M1 coverage 28/30 (history unavailable or missing minutes)
```

## GBPUSD: range coverage

```text
2026.10.08 08:30:01   ORB [GBPUSD / 26021102] ORB|0|20261008 M1 coverage 29/30 (history unavailable or missing minutes)
```

## GBPUSD: spread rejection example

```text
2026.09.11 09:00:00   ORB [GBPUSD / 26021102] BLOCK spread points actual=81.00 max=40.00
```

## BTCUSD: history preparation failure

```text
PF	0	20:33:09.036	Tester	BTCUSD: preliminary downloading of M1 history stopped due to timeout
RR	3	20:33:09.036	Tester	BTCUSD: no history data from 2026.07.22 00:00 to 2026.10.21 00:00
CQ	3	20:33:09.036	Tester	no history data, stop testing
```

## BTCUSD: history preparation failure

```text
CR	0	20:54:42.240	Tester	BTCUSD: preliminary downloading of history ticks canceled
ND	3	20:54:42.240	Tester	no history data, stop testing
```

## BTCUSD: history preparation failure

```text
EL	0	23:26:12.477	Tester	BTCUSD: history check timeout
HS	3	23:26:12.477	Tester	BTCUSD: no history data from 2026.07.22 00:00 to 2026.10.21 00:00
MR	3	23:26:12.477	Tester	no history data, stop testing
```

## ETHUSD: range coverage

```text
2026.07.25 08:30:02   ORB [ETHUSD / 26021105] ORB|0|20260725 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.07.26 08:30:09   ORB [ETHUSD / 26021105] ORB|0|20260726 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.01 08:30:00   ORB [ETHUSD / 26021105] ORB|0|20260801 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.08 08:30:02   ORB [ETHUSD / 26021105] ORB|0|20260808 M1 coverage 26/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.09 08:30:01   ORB [ETHUSD / 26021105] ORB|0|20260809 M1 coverage 26/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.11 08:30:02   ORB [ETHUSD / 26021105] ORB|0|20260811 M1 coverage 27/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.15 08:30:03   ORB [ETHUSD / 26021105] ORB|0|20260815 M1 coverage 26/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.16 08:30:20   ORB [ETHUSD / 26021105] ORB|0|20260816 M1 coverage 27/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.08.30 08:30:29   ORB [ETHUSD / 26021105] ORB|0|20260830 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.09.13 08:30:07   ORB [ETHUSD / 26021105] ORB|0|20260913 M1 coverage 26/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.09.26 08:30:07   ORB [ETHUSD / 26021105] ORB|0|20260926 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.09.27 08:30:43   ORB [ETHUSD / 26021105] ORB|0|20260927 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.10.04 08:30:58   ORB [ETHUSD / 26021105] ORB|0|20261004 M1 coverage 26/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.10.10 08:30:00   ORB [ETHUSD / 26021105] ORB|0|20261010 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: range coverage

```text
2026.10.11 08:30:29   ORB [ETHUSD / 26021105] ORB|0|20261011 M1 coverage 29/30 (history unavailable or missing minutes)
```

## ETHUSD: spread rejection example

```text
2026.07.22 08:40:00   ORB [ETHUSD / 26021105] BLOCK spread points actual=485.00 max=40.00
```

## SOLUSD: range coverage

```text
2026.07.24 08:30:01   ORB [SOLUSD / 26021106] ORB|0|20260724 M1 coverage 28/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.07.25 08:31:22   ORB [SOLUSD / 26021106] ORB|0|20260725 M1 coverage 25/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.07.26 08:30:11   ORB [SOLUSD / 26021106] ORB|0|20260726 M1 coverage 27/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.07.27 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260727 M1 coverage 29/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.01 08:30:01   ORB [SOLUSD / 26021106] ORB|0|20260801 M1 coverage 24/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.08 08:30:02   ORB [SOLUSD / 26021106] ORB|0|20260808 M1 coverage 26/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.09 08:30:51   ORB [SOLUSD / 26021106] ORB|0|20260809 M1 coverage 28/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.10 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260810 M1 coverage 29/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.11 08:30:03   ORB [SOLUSD / 26021106] ORB|0|20260811 M1 coverage 26/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.14 08:30:04   ORB [SOLUSD / 26021106] ORB|0|20260814 M1 coverage 29/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.15 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260815 M1 coverage 26/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.16 08:30:32   ORB [SOLUSD / 26021106] ORB|0|20260816 M1 coverage 27/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.17 08:30:03   ORB [SOLUSD / 26021106] ORB|0|20260817 M1 coverage 27/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.08.30 08:30:18   ORB [SOLUSD / 26021106] ORB|0|20260830 M1 coverage 28/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.09.13 08:30:02   ORB [SOLUSD / 26021106] ORB|0|20260913 M1 coverage 26/30 (history unavailable or missing minutes)
```

## SOLUSD: range coverage

```text
2026.10.04 08:30:01   ORB [SOLUSD / 26021106] ORB|0|20261004 M1 coverage 29/30 (history unavailable or missing minutes)
```

## SOLUSD: spread rejection example

```text
2026.07.22 09:05:00   ORB [SOLUSD / 26021106] BLOCK spread points actual=133.00 max=40.00
```

USDJPY conservative lot quantization: 2026.08.19 08:35, 0.06 lots rather than unrounded-formula 0.07; $4.2931 initial SL risk against a $5.0137 budget. Native minimum-lot cash loss rounded to $0.72. This is documented in `CODE_REVIEW.md` and is not an over-budget sizing defect.

<!-- crypto-addendum -->
## Subsequent authorized close-only diagnostic

ETHUSD, simulated broker 2026.07.23 08:35:07: native Trades log says "Only position closing is allowed"; EA logs "Entry attempt 1 retcode=10044 unknown retcode 10044". The same definite rejection occurred 120 times at separate fresh crossings, without retry loops or accepted positions. The missing explicit symbol-mode preflight and incomplete EA description are recorded in [CRYPTO_REVIEW.md](CRYPTO_REVIEW.md). No source fix was applied.
<!-- end-crypto-addendum -->
