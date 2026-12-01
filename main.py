"""BTC mean-reversion ladder for make.fun "Race a BTC trading bot live
for 24 hours" (btc-race-24h-20261201-1800).

Idea: cbBTC on 1-minute bars mean-reverts over minutes, and a dip that
also sits below its own 20-bar average is the cheapest place to buy
it. The bot scales in with $125 chunks (8 max = the $1,000 start),
takes profit per chunk, and never holds a chunk longer than 360
bars. No stop-loss: a chunk bought on a dip is exited by its own
take-profit or by age, never by panic-selling the dip lower.

Entries
  - BUY one $125 chunk when BOTH hold on the latest close:
      (a) the close sits at least 8 bps below the mean of the
          last 20 closes (price under its own short average), and
      (b) the 8-bar return is -12 bps or worse (the dip is
          still moving down, not a flat drift under the mean).
  - Crash guard: no entries while the 60-bar return is worse
    than -250 bps (a -2.5% hour means the market is falling
    apart, not dipping).
  - At most one order per bar; exits are decided before entries.

Exits (per chunk, oldest first)
  - Each chunk carries the take-profit stamped when its fill is
    recorded: +40 bps when the 60-bar return was non-negative
    then, +30 bps when it was negative (in a falling market take
    the money sooner). A chunk sells when the close is that far
    above its own fill price, or when it reaches 360 bars of age.
  - Everything still held at the end of the window is flattened by
    the harness at the last close.

Lot bookkeeping: the bot sends at most one order per bar and every
order fills (or is rejected) on the very next bar, so the fill in a
batch always resolves the one order sent on the previous batch. A
sell therefore removes exactly the chunk it was sent for, by
identity, never by subtracting quantities across chunks: splitting
quantities across chunks would shave dust off the neighbours (a
240-unit remainder is worth under the $1 minimum and gets rejected
forever, blocking every later exit). Buys append a chunk; a rejected
order appends nothing.

Costs: a $125 chunk pays 4 bps fee + 2 bps slippage + ~2 bps impact
per side, so a round trip costs roughly 16 bps; the take-profits
(+30/+40 bps) clear that with room. The race's minimum buy is $1
(min_notional_quote_units 1000000), so no value guard is needed on
exits; a chunk can only fall under $1 if BTC fell 99%.

Grades (official grade-local, process driver, 2 runs, byte-identical
action logs; see TEST-REPORT.md):
  - REAL dev window, 24h ending 2026-12-01T18:00:00Z (BTC +266 bps):
    net PnL +$23.51, 162 trades, max drawdown 1.75%, 1 rejection.
    Dev gate PASSES (+$23.51 > $0). Beats every kit baseline that
    trades more than once (ema-cross -$107.37, rsi-bollinger -$14.90,
    adx-momentum -$40.00); buy-and-hold (+$25.26) and momentum
    (+$29.67) earn more on this rising window with a single trade,
    as expected for a ladder that is mostly in cash.
  - 29 Nov window (BTC +104 bps): +$11.48, 86 trades, MDD 2.15%.
    23 Nov window (BTC +358 bps): +$25.98, 174 trades. 30 Nov
    window (BTC +16 bps, near-flat): -$2.03, 90 trades. 18 Nov
    window (BTC -278 bps, downtrend): -$19.42, 95 trades, MDD
    2.57% — the known regime risk of a dip-buyer.
  - The 1 rejection on the real window is the buy sent on the final
    bar, which has no next bar to fill at; the protocol carries no
    window length and no last-batch flag, so the bot cannot know a
    batch is last. It violates no constraint.

Wire protocol: agent-fun/bars-replay/v1, via the kit's Python shim,
copied byte-identical into vendor/makefun_bars.py (a kit SDK shim kept
under vendor/ is left out of the authorship counts per RULES.txt).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

MEAN_N = 20               # mean-reversion lookback (bars)
DIP_N = 8                  # short-dip lookback (bars)
TREND_N = 60               # crash-guard lookback (bars)
MEAN_BPS = 8               # enter when close is this far under the mean
DIP_BPS = 12               # ... and the 8-bar return is this bad or worse
TREND_MIN_BPS = -250       # skip entries when the 60-bar return is worse
TP_UP_BPS = 40             # take-profit when bought into a flat/rising hour
TP_DN_BPS = 30             # take-profit when bought into a falling hour
MAX_HOLD_BARS = 360        # forced exit age (bars)
CHUNK_QUOTE_UNITS = 125_000_000    # $125 per chunk (minimum buy is $1)
MAX_CHUNKS = 8             # 8 x $125 = the $1,000 start, fully invested
MAX_SLIPPAGE_BPS = 500

SYMBOL = "CBBTC"
_closes = []    # latest close per batch, as ints (price units)
_lots = []      # [qty (int), fill price (int), fill bar (int), tp bps (int)]
_bar = 0        # bar index of the batch being answered
_pending_sell = None   # the chunk the previous bar's sell order was for


def _bps(move, base):
    """(move / base - 1) in basis points, integer, truncated toward zero."""
    scaled = (move - base) * 10000
    mag = abs(scaled) // base
    return mag if scaled >= 0 else -mag


def _trend_bps():
    if len(_closes) <= TREND_N:
        return 0
    return _bps(_closes[-1], _closes[-1 - TREND_N])


def _record_fills(batch):
    """Resolve the previous bar's one order from this batch's fills.

    A filled buy appends a chunk (take-profit stamped from the trend
    now); a filled sell removes exactly the chunk it was sent for, by
    identity; a rejected order changes nothing.
    """
    global _pending_sell
    for fill in batch.get("fills") or []:
        if fill.get("symbol") != SYMBOL:
            continue
        if fill.get("status") != "filled":
            _pending_sell = None
            continue
        if fill.get("side") == "buy":
            tp = TP_UP_BPS if _trend_bps() >= 0 else TP_DN_BPS
            _lots.append([int(fill["qty"]), int(fill["price"]), _bar, tp])
        elif fill.get("side") == "sell":
            if _pending_sell is not None:
                _lots[:] = [l for l in _lots if l is not _pending_sell]
            _pending_sell = None


def on_batch(state, batch):
    global _bar, _pending_sell
    _bar = batch.get("seq", _bar)
    close = state.close(SYMBOL)
    if close is None:
        return []
    _closes.append(close)
    _record_fills(batch)
    if state.warming_up:
        return []
    # Exits first: one chunk per bar, oldest qualifying chunk.
    for lot in list(_lots):
        qty, fill_price, fill_bar, tp = lot
        gain = _bps(close, fill_price)
        if gain >= tp or (_bar - fill_bar) >= MAX_HOLD_BARS:
            _pending_sell = lot
            return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    # Entries: one $125 chunk per signal, up to MAX_CHUNKS.
    if len(_lots) < MAX_CHUNKS and state.cash >= CHUNK_QUOTE_UNITS:
        if len(_closes) > MEAN_N:
            mean = sum(_closes[-MEAN_N:]) // MEAN_N
            under_mean = _bps(close, mean)
            dip = _bps(close, _closes[-1 - DIP_N])
            if under_mean <= -MEAN_BPS and dip <= -DIP_BPS \
                    and _trend_bps() >= TREND_MIN_BPS:
                if state.weight_room(SYMBOL) < CHUNK_QUOTE_UNITS:
                    return []
                return [{"side": "buy", "symbol": SYMBOL,
                         "notional_quote_units": CHUNK_QUOTE_UNITS,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


makefun_bars.run(on_batch)
