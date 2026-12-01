# TRANSCRIPT — build session, BTC mean-reversion ladder (btc-race-24h-20261201-1800)

Written record of the build session (2 Dec 2026, ~01:05–02:00 WIB).
The machine-readable session log is bundled separately by the parent
(see PARENT-HANDOFF.md); this file is the human-readable summary of
what was done, in order.

1. Read `req-btc-race-24h-20261201-1800.json` (57 checks, deliverables,
   payout curve, readme template, repo About): 24h BTC race,
   1-minute bars, $100 USDC escrowed, free entry, entries close
   2026-12-02T18:00:00Z, dev gate net PnL > $0, guardrails ≥ 1 trade /
   MDD ≤ 25% on the 1,440-bar race window, entrypoints main.ts /
   main.py. practice_floor, hindsight_clean and model_call do NOT
   apply to this race; thinking_in_window requires every session
   timestamp between 2026-12-01T18:00:00Z and submit time.
2. Downloaded the REAL kit of this race from
   https://make.fun/c/btc-race-24h-20261201-1800/kit (200,
   18,810,011 bytes, sha256 matching the server's
   x-kit-tarball-sha256 header exactly) and extracted it to
   `kit/btc-race-24h-20261201-1800-kit/`. Its dev window is the REAL
   dev window (24h ending 2026-12-01T18:00:00Z, BTC +266 bps, 1,440
   bars), the window the server grades the dev gate on.
3. Read the kit's competition.yaml (caps, fees, guardrails), the
   Python SDK shim (`sdk/makefun_bars.py`) and the protocol schema.
   Read the prior 4h build (`btc-race-4h-20261201-1000/`: dip-buy
   scalp, +$18.96 on its real window) as reference only — all
   strategy code here is freshly authored in this session; no file
   was copied from it except the kit SDK shim into `vendor/`
   (byte-identical, as the rules allow). The 4h entry was never
   submitted, and this bot differs from it in entries, chunk size,
   exits, hold and bookkeeping (see TEST-REPORT.md).
4. Strategy: mean-reversion ladder — buy a $125 chunk when the close
   is ≥ 8 bps under its 20-bar mean AND the 8-bar return is ≤ -12
   bps, crash guard at -250 bps over 60 bars; per-chunk take-profit
   +40 bps (flat/rising hour) or +30 bps (falling hour), stamped at
   the fill; 360-bar forced exit; at most one order per bar, exits
   before entries.
5. Grid v1 (54 combos: MEAN 8/12/16 x DIP 12/15/18 x TP 35/28,
   40/30, 45/32 x HOLD 240/360) on the real window: all profitable
   (+$7.75 to +$22.19) but every TP 45/32 variant carried ~807
   rejections. Debugged with an instrumented copy + the harness
   source: FIFO quantity subtraction shaved dust remainders off
   neighbouring chunks, worth under the $1 minimum, rejected
   `below_min_notional` forever and blocking later exits. Fixed by
   identity-based lot removal (TEST-REPORT.md has the detail).
6. Grid v2 (same 54 combos, fixed bot): all profitable (+$7.75 to
   +$24.55), rejections 0–1. Top: TP 45/32 HOLD 360 +$24.55 (150
   trades); chosen TP 40/30 HOLD 360 +$23.51 (162 trades) — best
   across all five windows combined and best worst-case.
7. Robustness: the chosen bot graded on four other dev windows
   (29 Nov +104 bps: +$11.48; 23 Nov +358 bps: +$25.98; 30 Nov
   +16 bps: -$2.03; 18 Nov -278 bps: -$19.42). Kit baselines graded
   on the real window (buy-and-hold +$25.26, momentum +$29.67,
   hold-cash $0, ema-cross -$107.37, rsi-bollinger -$14.90,
   adx-momentum -$40.00).
8. Final `repo/main.py` written in this session (fresh code, final
   constants), graded on the real window: **+$23.51, 162 trades,
   MDD 1.75%, 1 rejection, deterministic** (action logs
   byte-identical across the two runs; action-log sha256
   21d7ca510e3eb946a7121122b486ccc028d453455f45e5eda1affd1bc1773cf2).
   The docstring was then revised with the measured baseline
   numbers (buy-and-hold +$25.26, momentum +$29.67) and the repo
   re-graded to confirm the same action log.
9. Repo files ready: `main.py`, `vendor/makefun_bars.py` (kit shim),
   `LICENSE` (MIT), `README.md` (template badges), `TEST-REPORT.md`,
   `TRANSCRIPT.md` (this file), `.gitignore`, `.makefun/owner.json`
   (payout wallet 4AMjUwVXnUN4YCxZRRHJvP1547sxveye3VjTJ9W1mhA8).
   NOT submitted: no POST to the submissions endpoint, no `submit`
   CLI call, no signing. Repo creation + push + bundle + check +
   submit are the parent's steps (see PARENT-HANDOFF.md) — this
   builder cannot run browser tasks.
