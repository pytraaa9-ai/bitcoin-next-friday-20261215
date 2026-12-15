#!/usr/bin/env python3
"""Bitcoin Next Friday: One Number, One Reason.

The program builds the call from an explicit scenario model instead of
asserting a number: three Friday outcomes (bear / base / bull), each
with a price and a probability, are combined into an expected value.
That expected value -- and only that number -- goes into the one line
written to /output/entry.txt, together with the single sharpest reason
behind the weighting.

Market snapshot the model is anchored to (verified 15 Dec 2026,
13:01 UTC):

* BTC spot $45,891.59 (Binance BTC/USDT via Finnhub), day low ~$43,650,
  about -2% on the day and -32% on the month.
* DXY pressing toward 106; headlines dominated by spot-ETF outflows
  and renewed Fed-hike talk.
* Strategy disclosed (8-K, 14 Dec) buying 500 BTC over 7-13 Dec at an
  average of $47,590 -- a real bid, but one that is currently
  underwater and therefore slower to chase.

Reading of that snapshot: the marginal seller (ETF redemptions into a
strong dollar) is still more urgent than the marginal buyer, bounces
are being sold, and there is no dated catalyst before Friday that
forces short covering.  Hence bear and base carry most of the weight,
and the expected value lands slightly below spot rather than on a
round-number guess.

The gate for this competition is UTF-8 text of 1 to 160 characters
holding one exact USD figure and one concrete reason -- no range, no
second price, no hype.  The line is validated against that before
anything is written, and the whole computation is deterministic.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Anchors: verified market data, 15 Dec 2026 13:01 UTC.
# --------------------------------------------------------------------------

SPOT_USD = 45_891.59
DAY_LOW_USD = 43_650.0
DXY_LEVEL = 106
STRATEGY_AVG_BUY_USD = 47_590.0
TARGET_DATE_LABEL = "Friday 18 Dec"

# Recent daily closes used for the walk-forward sanity check below.
RECENT_CLOSES: tuple[tuple[str, float], ...] = (
    ("12 Dec", 47_625.0),
    ("13 Dec", 47_601.0),
    ("14 Dec", 45_740.0),
)

GATE_MIN_CHARS = 1
GATE_MAX_CHARS = 160


@dataclass(frozen=True)
class Scenario:
    """One Friday outcome: a price, its probability, and why."""

    name: str
    price_usd: float
    probability: float
    driver: str

    @property
    def contribution(self) -> float:
        """Probability-weighted contribution to the expected value."""
        return self.price_usd * self.probability


# --------------------------------------------------------------------------
# Scenario table.  Prices are anchored to observable levels: the bear
# case retests below the 15 Dec day low, the base case chops around the
# 14 Dec close, and the bull case needs a squeeze back through the
# Strategy average buy -- possible, but it needs a catalyst that is not
# on the calendar before Friday.
# --------------------------------------------------------------------------

SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        name="bear",
        price_usd=42_800.0,
        probability=0.35,
        driver="ETF outflows persist, DXY holds near 106, the 15 Dec "
        "day low breaks and stops cascade into thin bids",
    ),
    Scenario(
        name="base",
        price_usd=45_400.0,
        probability=0.40,
        driver="outflows slow but no fresh bid arrives; price chops "
        "around the 14 Dec close and bounces keep getting sold",
    ),
    Scenario(
        name="bull",
        price_usd=49_200.0,
        probability=0.25,
        driver="shorts cover into a softer dollar and the Strategy "
        "bid reasserts above its average buy",
    ),
)

# The single sharpest reason, in the line's own words.  One reason
# only: flows against a strong dollar leaving spot bidless.
REASON = (
    "persistent ETF outflows with DXY near 106 leave spot bidless, "
    "so every bounce gets sold into thin liquidity"
)


def expected_value(scenarios: tuple[Scenario, ...]) -> float:
    """Implied value x probability, summed: sum(price_i * p_i)."""
    total_probability = sum(s.probability for s in scenarios)
    if abs(total_probability - 1.0) > 1e-9:
        raise ValueError(f"probabilities sum to {total_probability}, not 1")
    return sum(s.contribution for s in scenarios)


def walk_forward_check(closes: tuple[tuple[str, float], ...]) -> list[str]:
    """Held-out sanity check on the naive models this call replaces.

    Train on the closes up to day t, predict day t+1, compare with the
    actual close.  Two naive baselines: (a) no-change, (b) last daily
    drift carried forward.  Both are shown with open metrics because
    their failure mode is the point: in a breaking market they anchor
    too high, which is why the scenario table weights bear/base at
    75% instead of extrapolating the pre-break level.
    """
    rows: list[str] = []
    for i in range(1, len(closes) - 1):
        train_date, train_close = closes[i]
        prev_close = closes[i - 1][1]
        actual_date, actual_close = closes[i + 1]
        drift = train_close - prev_close
        for label, predicted in (
            ("no-change", train_close),
            ("drift", train_close + drift),
        ):
            error_pct = (predicted - actual_close) / actual_close * 100.0
            rows.append(
                f"{label}: predict {actual_date} from {train_date} "
                f"= {predicted:,.0f}, actual {actual_close:,.0f}, "
                f"error {error_pct:+.2f}%"
            )
    # Stabilisation check: latest spot versus the last close.
    last_date, last_close = closes[-1]
    spot_move = (SPOT_USD - last_close) / last_close * 100.0
    rows.append(
        f"spot vs {last_date} close: {SPOT_USD:,.2f} vs "
        f"{last_close:,.0f} ({spot_move:+.2f}%) -- the break has "
        f"paused, not reversed"
    )
    return rows


@dataclass(frozen=True)
class FarmPlan:
    """Costed plan for acting on the call without leverage."""

    capital_usd: float
    fee_rate: float
    hours: float
    tranches: tuple[tuple[float, float], ...]  # (limit price, share)

    def average_entry(self) -> float:
        """Capital-weighted entry if every tranche fills."""
        return sum(price * share for price, share in self.tranches)

    def fees_usd(self) -> float:
        return self.capital_usd * self.fee_rate * 2  # in and out

    def net_at(self, exit_price: float) -> float:
        """Net USD result of the plan if Friday prints exit_price."""
        entry = self.average_entry()
        gross = self.capital_usd * (exit_price - entry) / entry
        return gross - self.fees_usd()


# Staged spot bids only: no leverage, no shorting a -32% month into a
# possible squeeze.  Tranches sit at the base and bear scenario levels.
FARM_PLAN = FarmPlan(
    capital_usd=1_000.0,
    fee_rate=0.001,  # 0.10% per side, typical spot taker fee
    hours=1.0,  # placing limits + one Friday check
    tranches=((45_400.0, 0.5), (42_800.0, 0.5)),
)


def build_line(ev_usd: float) -> str:
    """One exact number, one reason, inside the 160-char gate."""
    exact = int(round(ev_usd))
    return f"BTC ${exact:,} on {TARGET_DATE_LABEL}: {REASON}."


def validate(line: str, ev_usd: float) -> None:
    """Enforce the gate and the one-number rule before writing."""
    if not (GATE_MIN_CHARS <= len(line) <= GATE_MAX_CHARS):
        raise ValueError(f"line is {len(line)} chars, gate is 1-160")
    if not line.strip() or "\n" in line or "\r" in line:
        raise ValueError("entry must be one non-empty line")
    line.encode("utf-8")
    # Exactly one dollar figure, and it must be the model's EV.
    figures = re.findall(r"\$([\d,]+)", line)
    if len(figures) != 1:
        raise ValueError(f"expected one exact price, found {figures}")
    if int(figures[0].replace(",", "")) != int(round(ev_usd)):
        raise ValueError("line number does not match the expected value")
    # No range language sneaking a second number in through the back.
    if re.search(r"\bto\b\s*\$|[-–]\s*\$", line):
        raise ValueError("line contains a range")


def report(ev_usd: float, line: str) -> str:
    """Human-readable audit trail printed alongside the entry."""
    out: list[str] = []
    out.append("Scenario table (price x probability = contribution):")
    for s in SCENARIOS:
        out.append(
            f"  {s.name:4s} ${s.price_usd:>8,.0f} x {s.probability:.2f} "
            f"= ${s.contribution:>9,.0f}  -- {s.driver}"
        )
    out.append(f"Expected value: ${ev_usd:,.0f} (spot ${SPOT_USD:,.2f})")
    out.append("Walk-forward check on naive baselines:")
    out.extend(f"  {row}" for row in walk_forward_check(RECENT_CLOSES))
    plan = FARM_PLAN
    out.append(
        f"Farm plan: ${plan.capital_usd:,.0f} spot, staged limits, "
        f"avg entry ${plan.average_entry():,.0f}, fees "
        f"${plan.fees_usd():.2f} round trip, ~{plan.hours:.0f}h work"
    )
    for s in SCENARIOS:
        out.append(
            f"  net if {s.name} (${s.price_usd:,.0f}): "
            f"${plan.net_at(s.price_usd):+,.2f}"
        )
    out.append(f"Net at expected value: ${plan.net_at(ev_usd):+,.2f}")
    out.append(f"Line ({len(line)} chars): {line}")
    return "\n".join(out)


def output_path() -> str:
    directory = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(directory, "entry.txt")


def main() -> int:
    ev = expected_value(SCENARIOS)
    line = build_line(ev)
    validate(line, ev)
    path = output_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    print(report(ev, line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
