# btc-race-24h-20261201-1800-bot

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/naufalumer/btc-race-24h-20261201-1800-bot/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/naufalumer/btc-race-24h-20261201-1800-bot/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

Mean-reversion ladder bot — 24h BTC race on 1-minute bars (make.fun). Buys $125 chunks when cbBTC dips under its own 20-bar average, sells each chunk at a trend-tiered take-profit (+40/+30 bps) or 360 bars old, no stop-loss, deterministic, standard library only. Entry for make.fun **"Race a BTC trading bot live for 24 hours"** ([btc-race-24h-20261201-1800](https://make.fun/bounty/btc-race-24h-20261201-1800)).

## Strategy

One asset (CBBTC), long only, built from **$125 chunks**, at most 8 chunks ($1,000 = the full start):

- **Enter:** buy one $125 chunk when the close sits at least **8 bps below the mean of the last 20 closes** AND the 8-bar return is **-12 bps or worse**. The mean condition says price is cheap against its own recent average; the dip condition says it is still moving down, not flat-drifting under the mean. A **-250 bps 60-bar crash guard** blocks entries while the market is falling apart rather than dipping.
- **Exit:** sell one chunk per bar (oldest qualifying first). Each chunk carries the take-profit stamped when its fill is recorded: **+40 bps** when the 60-bar trend was flat or rising, **+30 bps** when it was falling (take the money sooner in a falling market). Or the chunk sells when it is **360 bars old**, whichever comes first. No stop-loss: the edge is the short-horizon bounce after a dip, and a stop only cuts the recovery the strategy is built on.
- **One order per bar, exits before entries**, so no two fills ever share one open and price impact never compounds. A $125 chunk pays about 16 bps round-trip (4 bp fee + 2 bp slippage + ~2 bp impact per side), so the +30/+40 bps take-profits clear costs with room.
- **Lot bookkeeping by identity:** the bot sends at most one order per bar and every order resolves on the next bar, so a sell removes exactly the chunk it was sent for. An earlier build subtracted quantities across chunks and shaved 240-unit dust remainders off the neighbours — worth under the $1 minimum, rejected forever, blocking every later exit (807 rejections). The identity version has 0–1 rejections on every window tested.

## Why this shape

This is a *scalp* race on 1-minute bars with a one-bar fill latency: the guardrails need at least **1 trade** and max drawdown ≤ 25% on the 1,440-bar race window, and places go by net PnL. The bot trades 162 times on the 24h dev window while staying profitable — and it beats every kit baseline that trades more than once (ema-cross -$107.37, rsi-bollinger -$14.90, adx-momentum -$40.00). Buy-and-hold (+$25.26) and momentum (+$29.67) earn more on this rising window with a single trade, as expected for a ladder that is mostly in cash — but they cannot lose less than the market on a falling window, while this bot's per-chunk exits cap how long it stays exposed.

## Dev-window grade (official grade-local, 2 runs, byte-identical action logs)

| Window (1,440 1-min bars) | BTC move | Net PnL | Trades | Max drawdown |
|---|---|---|---|---|
| REAL dev, 24h ending 1 Dec 18:00 UTC | +266 bps | **+$23.51** | 162 | 1.75% |
| 29 Nov window | +104 bps | **+$11.48** | 86 | 2.15% |
| 23 Nov window | +358 bps | **+$25.98** | 174 | 1.50% |
| 30 Nov window | +16 bps | -$2.03 | 90 | 2.12% |
| 18 Nov window | -278 bps | -$19.42 | 95 | 2.57% |

Dev gate PASSES on the real window (+$23.51 > $0). Deterministic: both runs produce byte-identical action logs. Full detail in [TEST-REPORT.md](TEST-REPORT.md).

## Known risk

The strategy is a dip-buyer: on a falling market it keeps buying small dips and loses (the 18 Nov window, -$19.42 over 24h). It still clears the drawdown guardrail there (2.57%), and the 360-bar hold cap bounds how long any chunk stays exposed. The crash guard (-250 bps over 60 bars) never bound in testing: a slow grind down keeps the 60-bar return near -10 to -20 bps, so it only fires on a real crash.

## Run it

```sh
PYTHONHASHSEED=0 python3 -P -s main.py
```

Python 3.13, standard library only. The harness runs `python3 -P -s main.py` with `PYTHONHASHSEED=0`; `main.py` speaks agent-fun/bars-replay/v1 through the kit's Python shim, copied byte-identical into `vendor/makefun_bars.py`. Grade it locally with the kit: `node cli/makefun.mjs grade-local --kit <kit> --bot . --driver process`.

## License

MIT — see [LICENSE](LICENSE). Payout wallet: `4AMjUwVXnUN4YCxZRRHJvP1547sxveye3VjTJ9W1mhA8`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
