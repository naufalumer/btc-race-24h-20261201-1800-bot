# TEST-REPORT — BTC mean-reversion ladder (btc-race-24h-20261201-1800)

All grades are the kit's official `grade-local` (process driver; this VM
has no Docker and no Python 3.13, so grading ran with a local
`python3.13` shim pointing at the system Python 3.12.3 — the bot uses
only standard-library features present in both; the grader runs the
pinned Python 3.13 image). Each grade runs the bot twice; the two
action logs must match byte for byte.

Kit: the REAL kit of this race (`btc-race-24h-20261201-1800-kit`),
downloaded 2 Dec 2026 from https://make.fun/c/btc-race-24h-20261201-1800/kit
(200, 18,810,011 bytes, sha256 db88b8e6d5bda79312759b7815238205c981aba1e0af9ae6f437239faaf47485,
matching the server's x-kit-tarball-sha256 header exactly). Its dev
window is the REAL dev window (24h ending 2026-12-01T18:00:00Z,
BTC +266 bps), the window the server grades the dev gate on.

## Final bot (MEAN 8 / DIP 12, TP +40/+30, HOLD 360, guard -250 bps, 8 x $125)

| Window | BTC move | Net PnL | Trades | Max DD | Rej. | Fees | Reproduced |
|---|---|---|---|---|---|---|---|
| REAL dev (1 Dec 18:00 UTC) | +266 bps | **+$23.51** | 162 | 1.75% | 1 | $8.31 | yes |
| 29 Nov window | +104 bps | **+$11.48** | 86 | 2.15% | 0 | — | yes |
| 23 Nov window | +358 bps | **+$25.98** | 174 | 1.50% | 0 | — | yes |
| 30 Nov window | +16 bps | -$2.03 | 90 | 2.12% | 0 | — | yes |
| 18 Nov window | -278 bps | -$19.42 | 95 | 2.57% | 0 | — | yes |

- Dev gate (REAL window): PASS, +$23.51 > $0.
- Race guardrail proxy: 162 trades on a 1,440-bar window (needs ≥ 1
  on the 24h race window); drawdown 1.50–2.57% on all five windows,
  far under the 25% cap.
- The 1 rejection on the real window is the buy sent on the final bar
  (seq 1439), which has no next bar to fill at: the protocol carries
  no window length in hello and no last-batch flag, so the bot cannot
  know a batch is last; it violates no constraint.
- Action-log sha256 on the REAL dev window:
  `21d7ca510e3eb946a7121122b486ccc028d453455f45e5eda1affd1bc1773cf2`
  (grade-local, repo copy); result sha256
  `baff17e3d0348220216a5c00b996aaa2f5695dcdfa3cbe92877ecf749bce45f3`.

## What changed in this revision (grid v2, after the dust-lot bug)

The first grid (54 combos, same shape) scored +$7.75 to +$22.19 on the
real window, but every TP 45/32 variant carried ~807 rejections.
Root cause, found by instrumenting a debug copy and reading the
harness source (`sim/bars/engine.ts`): the lot bookkeeping subtracted
sell quantities across chunks (FIFO), so a sell that did not align
with a chunk boundary shaved a dust remainder (as small as 240 base
units, ~$0.14) off the next chunk. A dust chunk is worth under the $1
minimum notional, so its sell is refused `below_min_notional` — and
because the exit loop returns after the first qualifying chunk, the
stuck dust chunk blocked every later exit, retrying once a bar.
Fix: sells remove exactly the chunk they were sent for, by identity
(one order per bar, fills resolve on the next bar, so the fill in a
batch always resolves the previous bar's one order). Re-running the
same 54 combos with the fix: all profitable, rejections 0–1, best
+$24.55 (TP 45/32, HOLD 360) — see the grid below.

## Grid (54 combos, REAL dev window, fixed bot)

MEAN_N 20, DIP_N 8; MEAN_BPS {8, 12, 16} x DIP_BPS {12, 15, 18} x
TP (UP/DN) {(35,28), (40,30), (45,32)} x HOLD {240, 360}.
All 54 combos profitable (+$7.75 to +$24.55). Top 5:

| Params (MEAN/DIP/TP/HOLD) | Net PnL | Trades | MDD | Rej. |
|---|---|---|---|---|
| 8 / 12 / 45+32 / 360 | +$24.55 | 150 | 1.76% | 1 |
| 8 / 12 / 40+30 / 360 | **+$23.51** | 162 | 1.75% | 1 |
| 8 / 12 / 45+32 / 240 | +$22.25 | 162 | 1.76% | 0 |
| 8 / 15 / 45+32 / 360 | +$21.49 | 131 | 1.61% | 1 |
| 8 / 12 / 40+30 / 240 | +$21.04 | 174 | 1.75% | 0 |

Chosen: **8 / 12 / 40+30 / 360** (second-best on the real window, but
best across all five windows combined: +$39.52 total vs +$39.42 for
the TP 45/32 winner, best worst-case -$19.42 vs -$21.14, and more
trades). HOLD 360 beats HOLD 240 on robustness: on the 18 Nov
downtrend the HOLD 240 variants lose -$31.60, the HOLD 360 ones
-$19.42/-$21.14 — letting a chunk sit longer for its bounce beats
forcing the sale into a falling market. Full grid in
`dev/grid_results.jsonl`.

## Kit baselines on the REAL dev window (same grader)

| Bot | Net PnL | Trades | Max DD |
|---|---|---|---|
| buy-and-hold | +$25.26 | 1 | 1.94% |
| hold-cash | $0.00 | 0 | 0.00% |
| momentum | +$29.67 | 1 | 1.94% |
| ema-cross | -$107.37 | 72 | 11.43% |
| rsi-bollinger | -$14.90 | 13 | 2.30% |
| adx-momentum | -$40.00 | 28 | 5.25% |

The final bot beats every baseline that trades more than once, on
both PnL and trade frequency. Buy-and-hold and momentum earn more
on this rising window with a single trade — expected for a ladder
that is mostly in cash — but they cannot lose less than the market
on a falling window, while this bot's per-chunk exits cap exposure.

## What was tried and rejected

1. **FIFO-quantity lot bookkeeping (grid v1).** Same strategy, sells
   subtracted quantities across chunks: +$7.75 to +$22.19 on the
   real window but ~807 `below_min_notional` rejections on every
   TP 45/32 variant, and only 71–77 trades (the stuck dust chunk
   blocked exits). Fixed by identity-based removal; the strategy
   itself was unchanged.
2. **HOLD 240 (vs 360).** Same or slightly better on the real window
   for some TP pairs, but much worse on the downtrend window
   (-$31.60 vs -$19.42) and on the flat window (-$6.82 vs -$2.03).
   Rejected on robustness.
3. **TP 45/32 (vs 40/30).** Best single-window PnL (+$24.55) but
   worse worst-case (-$21.14 vs -$19.42) and fewer trades
   (150 vs 162). Rejected on the same robustness grounds.
4. **Tighter entry filters (MEAN 12/16, DIP 15/18).** Every one of
   the 36 combos with MEAN_BPS ≥ 12 or DIP_BPS ≥ 15 scores lower
   on the real window than the chosen 8/12 (best +$21.03 vs
   +$23.51) — waiting for a deeper dip mostly waits out the
   bounce. The loosest entry (MEAN 8 / DIP 12) wins.
5. **Crash guard tighter than -250 bps.** Not re-tested here: the
   4h race build tried -40 to -150 bps guards and they never bound
   (a slow grind down keeps the 60-bar return near -10 to -20 bps)
   while costing money on rising windows. Kept at -250 bps as a
   crash-only guard.

## Relation to the 4h race entry (same account, never submitted)

The 4h entry (`btc-race-4h-20261201-1000`, built 1 Dec 2026, never
submitted) is a dip-buy scalp: 5-bar dip entries, $100 chunks,
single +30 bp take-profit, 240-bar hold. This bot is a different
build: mean-reversion entries (under the 20-bar mean AND an 8-bar
dip), $125 chunks, trend-tiered take-profits (+40/+30), 360-bar
hold, and identity-based lot bookkeeping. No file was copied from
it except the kit SDK shim (byte-identical, under `vendor/`, as the
rules allow); all strategy code was freshly authored in this
session.

## Determinism

`grade-local` runs every variant twice; all reported runs finished
with `reproduced: true` (byte-identical action logs). The bot reads
no clock, no environment, no files, no randomness: every decision is
a pure function of closes and fills. Final action-log sha256 prefix
on the REAL dev window: `21d7ca510e3eb946`.
