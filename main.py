"""Conservative paper-trading bot for the pump.fun 6h replay sprint.

Past pump entries lost money by trading too much, so this bot is built
to mostly sit still. It only buys a coin that has already attracted
real money and real trading, stakes a small fixed amount, holds at
most three positions, and makes at most eight buys in the whole run.
Every position has a tight stop, a take-profit, and a time stop, so a
single bad coin can only cost a bounded slice of the stake.

Entry rules, all required:
- at least 30 trades seen on the curve (someone else cares);
- at least 8 SOL of real quote reserves (the curve has real depth);
- price up at least 12% from the first price we recorded, but no more
  than 120% above it (momentum, not a vertical blow-off top);
- the size cap allows the full stake.

Exit rules, first one hit sells the whole position:
- value down 18% from cost (stop);
- value up 40% from cost (take profit);
- held for 4,500 slots, roughly 30 minutes (time stop).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

LAMPORTS = makefun_bot.LAMPORTS_PER_SOL
STAKE_LAMPORTS = LAMPORTS // 50          # 0.02 SOL per buy, deliberately small
MIN_TRADES = 30
MIN_REAL_RESERVE_LAMPORTS = 8 * LAMPORTS
MIN_RISE = 1.12                          # price at least +12% vs first seen
MAX_RISE = 2.20                          # but not already up +120%
MAX_OPEN = 3
MAX_BUYS_TOTAL = 8
STOP_RATIO = 0.82                        # sell at -18% of cost
TAKE_PROFIT_RATIO = 1.40                 # sell at +40% of cost
TIME_STOP_SLOTS = 4500
BUY_SLIPPAGE_BPS = 300
SELL_SLIPPAGE_BPS = 500

first_price = {}   # mint -> first virtual price recorded
bought_at = {}     # mint -> slot of our buy decision
buys_made = 0


def curve_price(curve):
    """Virtual-reserve price in lamports per token unit, or None."""
    if curve.virtual_token_reserves <= 0 or curve.virtual_quote_reserves <= 0:
        return None
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def position_value_lamports(state, mint):
    """Mark a held position at the curve price, roughly, in lamports."""
    holding = state.positions.get(mint)
    curve = state.curves.get(mint)
    if holding is None or curve is None:
        return None
    price = curve_price(curve)
    if price is None:
        return None
    return holding.token_amount * price


def exit_orders(state, caps):
    """Sell any position that hit its stop, target, or time limit."""
    orders = []
    for mint, holding in sorted(state.positions.items()):
        if len(orders) >= caps["max_orders_per_batch"]:
            break
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        value = position_value_lamports(state, mint)
        if value is None or holding.cost_lamports <= 0:
            continue
        ratio = value / holding.cost_lamports
        held_slots = state.slot - bought_at.get(mint, state.slot)
        if ratio <= STOP_RATIO or ratio >= TAKE_PROFIT_RATIO or held_slots >= TIME_STOP_SLOTS:
            orders.append({
                "side": "sell",
                "mint": mint,
                "token_amount": holding.token_amount,
                "max_slippage_bps": SELL_SLIPPAGE_BPS,
            })
    return orders


def entry_candidate(state, mint):
    """True when a mint passes every conservative entry rule."""
    curve = state.curves.get(mint)
    if curve is None or curve.complete or curve.created_slot is None:
        return False
    if mint in state.positions or mint in bought_at:
        return False
    if curve.trades < MIN_TRADES:
        return False
    if curve.real_quote_reserves < MIN_REAL_RESERVE_LAMPORTS:
        return False
    price = curve_price(curve)
    base = first_price.get(mint)
    if price is None or base is None or base <= 0:
        return False
    rise = price / base
    if rise < MIN_RISE or rise > MAX_RISE:
        return False
    return state.max_buy_lamports(mint) >= STAKE_LAMPORTS


def pending_mints(state):
    """Mints with an order already in flight; never double-order them."""
    return {p.order["mint"] for p in state.pending.values()}


def on_batch(state, batch):
    global buys_made
    caps = state.hello["caps"]
    in_flight = pending_mints(state)

    # Record the first price of every curve we see, for the rise check.
    for mint, curve in state.curves.items():
        if mint not in first_price:
            price = curve_price(curve)
            if price is not None:
                first_price[mint] = price

    orders = exit_orders(state, caps)

    if buys_made >= MAX_BUYS_TOTAL:
        return orders
    if state.committed_position_count() >= MAX_OPEN:
        return orders

    free = state.free_cash_lamports()
    tx = state.tx_fee_lamports()
    # Deterministic order: most real reserves first, mint as tie-break.
    ranked = sorted(
        state.curves.values(),
        key=lambda c: (-c.real_quote_reserves, c.mint),
    )
    for curve in ranked:
        if len(orders) >= caps["max_orders_per_batch"]:
            break
        if state.committed_position_count() + len(
            [o for o in orders if o["side"] == "buy"]
        ) >= MAX_OPEN:
            break
        if buys_made >= MAX_BUYS_TOTAL or free < STAKE_LAMPORTS + tx:
            break
        if curve.mint in in_flight:
            continue
        if not entry_candidate(state, curve.mint):
            continue
        orders.append({
            "side": "buy",
            "mint": curve.mint,
            "quote_lamports": STAKE_LAMPORTS,
            "max_slippage_bps": BUY_SLIPPAGE_BPS,
        })
        bought_at[curve.mint] = state.slot
        buys_made += 1
        free -= STAKE_LAMPORTS + tx
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
