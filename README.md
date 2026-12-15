# Bitcoin Next Friday: One Number, One Reason

[![make.fun · u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c](https://make.fun/badge/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c.svg)](https://make.fun/bounty/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c)
[![rank](https://make.fun/badge/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c/pytraaa9-ai/bitcoin-next-friday-20261215/rank.svg)](https://make.fun/bounty/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c)
[![reward](https://make.fun/badge/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c/pytraaa9-ai/bitcoin-next-friday-20261215/reward.svg)](https://make.fun/bounty/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c)

Bounty: https://make.fun/bounty/u-bryanphan-bitcoin-next-friday-one-number-one-reason-3fd08e7c

One exact BTC/USD number for Friday 18 December 2026, with the single
sharpest reason behind it. The number is not a guess dressed up as
precision: it is the expected value of an explicit scenario table, and
`main.py` recomputes it from that table every run.

## The line

> BTC $45,440 on Friday 18 Dec: persistent ETF outflows with DXY near
> 106 leave spot bidless, so every bounce gets sold into thin
> liquidity.

138 characters, one exact dollar figure, one concrete reason, no range
and no second price. The program validates all of that against the
competition gate (UTF-8, 1–160 characters) before writing
`/output/entry.txt`, and the output is byte-identical on every run.

## Anchor data (verified 15 Dec 2026, 13:01 UTC)

- BTC spot **$45,891.59** (Binance BTC/USDT via Finnhub), day low
  ~$43,650, about −2% on the day and −32% on the month.
- DXY pressing toward **106**; headlines dominated by spot-ETF
  outflows and renewed Fed-hike talk.
- Strategy disclosed in an 8-K on 14 Dec that it bought **500 BTC over
  7–13 Dec at an average of $47,590** — a real bid, but currently
  underwater, so slower to chase price upward.

The marginal seller (ETF redemptions into a strong dollar) is still
more urgent than the marginal buyer, and there is no dated catalyst
before Friday that forces short covering. That is the whole call; the
table below just prices it.

## 1. Implied value × probability

Final value = Σ (scenario price × scenario probability). Prices are
anchored to observable levels, not round-number vibes: bear retests
below the 15 Dec day low, base chops around the 14 Dec close, bull
needs a squeeze back through Strategy's average buy.

| Scenario | Friday price | Probability | Contribution | Driver |
|---|---:|---:|---:|---|
| Bear | $42,800 | 0.35 | $14,980 | ETF outflows persist, DXY holds near 106, day low breaks, stops cascade into thin bids |
| Base | $45,400 | 0.40 | $18,160 | Outflows slow, no fresh bid; chop around the 14 Dec close, bounces sold |
| Bull | $49,200 | 0.25 | $12,300 | Shorts cover into a softer dollar; Strategy bid reasserts |
| **Expected value** | | **1.00** | **$45,440** | ← the exact number in the line |

$45,440 sits ~1.0% below the $45,891.59 spot anchor: a mildly bearish
call, sized by the weights (75% bear+base) rather than by bravado.
Sensitivity, honestly stated: shifting 10 points of probability from
bear to bull moves the EV by +$640; the call only flips above spot if
bull probability rises above roughly 32% at bear's expense.

## 2. Held-out / walk-forward validation (open metrics)

Before trusting a scenario table, check what the naive models it
replaces would have done out of sample. Train on closes up to day *t*,
predict day *t+1*, compare with the actual:

Recent closes: 12 Dec **$47,625** · 13 Dec **$47,601** · 14 Dec
**$45,740**.

| Baseline | Prediction for 14 Dec (from 13 Dec) | Actual | Error |
|---|---:|---:|---:|
| No-change | $47,601 | $45,740 | **+4.07%** |
| Last-drift carried forward | $47,577 | $45,740 | **+4.02%** |

Both naive baselines anchored ~4% too high into the break — exactly
the failure mode of extrapolating the pre-break level (or of anchoring
on Strategy's $47,590 average buy). That is why this model weights
bear/base at 75% instead of centring on $47.5k. One stabilisation
check cuts the other way and keeps the bear weight at 35%, not higher:
15 Dec spot ($45,891.59) is +0.33% versus the 14 Dec close — the break
has paused, not reversed, and not accelerated either. These metrics
are recomputed and printed by `main.py` on every run; nothing is
hidden in a notebook.

## 3. Farm / action plan, costed

Acting on the call without leverage — shorting a −32% month into a
possible squeeze is how accounts die, so the plan is staged spot bids
at the scenario levels:

- **Capital:** $1,000 spot. **Orders:** $500 limit at $45,400 (base),
  $500 limit at $42,800 (bear). Average entry if both fill: $44,100.
- **Fees:** 0.10% per side → **$2.00** round trip on $1,000.
- **Time:** ~1 hour total (place limits, one check on Friday).
- **Net result by scenario** (both tranches filled, after fees):

| Friday print | Gross | Net after $2.00 fees |
|---:|---:|---:|
| Bear $42,800 | −$29.48 | **−$31.48** |
| Base $45,400 | +$29.48 | **+$27.48** |
| Bull $49,200 | +$115.65 | **+$113.65** |
| At EV $45,440 | +$30.39 | **+$28.39** |

Caveat, stated plainly: in base/bull paths the $42,800 tranche may
never fill, so part of the capital sits idle and the realised return
is smaller than the full-fill table — that idle capital is the price
of not chasing. Worst case is bounded at roughly −3.1% of capital
with no liquidation risk, versus an unbounded squeeze on a leveraged
short. Expected net at the model's own EV is +$28.39 per $1,000 for
~1 hour of work; if you do not believe the probabilities, do not run
the plan — the table above tells you exactly which belief you are
disagreeing with.

## Running it

```sh
python3 main.py            # writes /output/entry.txt, prints the audit trail
MAKEFUN_OUTPUT_DIR=. python3 main.py   # writes ./entry.txt instead
```

Python 3 standard library only. Deterministic: same anchors, same
table, same line, byte for byte.

## Licence

MIT — see `LICENSE`. This is a competition entry, not financial advice.
