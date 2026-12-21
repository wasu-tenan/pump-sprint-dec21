# Pump.fun 6H Paper Sprint (Dec 21)

[![make.fun · u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a)
[![make.fun rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a/wasu-tenan/pump-sprint-dec21/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a)
[![make.fun reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a/wasu-tenan/pump-sprint-dec21/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-21-e01d521a)

A deliberately conservative paper-trading bot: at most 8 buys of
0.02 SOL in the whole run, at most 3 open positions, only coins with
30+ trades and 8+ SOL of real reserves already, momentum between
+12% and +120% from first sight. Every position exits on a -18%
stop, a +40% take-profit, or a ~30-minute time stop, whichever
comes first. Paper money only; no real funds traded.

## How to run

The make.fun harness runs `python3 -P -s main.py` and speaks the
pumpfun-replay protocol over stdin/stdout. `vendor/makefun_bot.py`
is the kit's Python SDK shim, byte-identical to the kit copy.

## License

MIT — see [LICENSE](LICENSE).
