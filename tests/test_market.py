import math
import unittest

from northline.market import KINDS, Market, MarketConfig

HOURS = 120


def _trade(seed=0, config=None, public=lambda hour: 100.0, private=lambda hour: 100.0, hours=HOURS):
    market = Market(seed, 100.0, config)
    for hour in range(hours):
        market.step(hour, public(hour), private(hour))
    return market


def _closes(market):
    return [bar["close"] for bar in market.bars]


class TapeTests(unittest.TestCase):
    def test_the_same_seed_gives_the_same_tape(self):
        self.assertEqual(_trade(seed=3).bars, _trade(seed=3).bars)

    def test_another_seed_gives_another_tape(self):
        self.assertNotEqual(_closes(_trade(seed=3)), _closes(_trade(seed=4)))

    def test_every_order_has_the_market_maker_on_the_other_side(self):
        market = _trade()
        everyone = [*market.traders, market.maker]
        self.assertEqual(sum(trader.shares for trader in everyone), 0)
        self.assertAlmostEqual(sum(trader.cash for trader in everyone), 0.0, places=4)
        self.assertAlmostEqual(sum(market.wealth(kind) for kind in (*KINDS, "maker")), 0.0, places=4)

    def test_the_price_moves_by_the_net_order_over_liquidity(self):
        market = _trade()
        for bar in market.bars:
            moved = math.log(bar["close"] / bar["open"])
            self.assertAlmostEqual(moved, bar["imbalance"] / market.config.liquidity)

    def test_orders_are_whole_shares_and_volume_is_the_larger_side(self):
        market = _trade()
        for bar, flow in zip(market.bars, market.flows):
            self.assertEqual(sum(flow.values()), bar["imbalance"])
            self.assertIsInstance(bar["volume"], int)
            self.assertGreaterEqual(bar["volume"], abs(bar["imbalance"]))

    def test_the_spread_is_never_below_its_base_and_widens_under_one_sided_flow(self):
        quiet = _trade(config=MarketConfig(index_vol=0.0))
        shocked = _trade(config=MarketConfig(index_vol=0.0), public=lambda hour: 100.0 if hour < 60 else 80.0)
        self.assertTrue(all(bar["spread_bps"] >= 10.0 for bar in quiet.bars))
        self.assertGreater(shocked.bars[62]["spread_bps"], 2 * quiet.bars[62]["spread_bps"])

    def test_days_summarize_the_hourly_bars(self):
        market = _trade(hours=30)
        first, second = market.days()
        self.assertEqual((first["day"], second["day"]), (0, 1))
        self.assertEqual(first["open"], market.bars[0]["open"])
        self.assertEqual(first["close"], market.bars[23]["close"])
        self.assertEqual(first["volume"], sum(bar["volume"] for bar in market.bars[:24]))
        self.assertEqual(second["close"], market.bars[29]["close"])
        self.assertGreaterEqual(first["high"], first["low"])


class TraderTests(unittest.TestCase):
    def test_the_price_follows_the_published_book(self):
        market = _trade(
            config=MarketConfig(index_vol=0.0),
            public=lambda hour: 100.0 if hour < 40 else 90.0,
            private=lambda hour: 100.0 if hour < 40 else 90.0,
        )
        self.assertAlmostEqual(market.bars[39]["close"], 100.0, delta=1.5)
        self.assertAlmostEqual(market.price, 90.0, delta=1.5)

    def test_the_price_follows_the_sector_index(self):
        market = _trade(hours=336)
        self.assertNotAlmostEqual(market.index, 100.0, delta=0.5)
        self.assertAlmostEqual(market.price / market.index, 1.0, delta=0.015)

    def test_informed_traders_move_the_price_before_the_book_is_published(self):
        hidden = lambda hour: 100.0 if hour < 40 else 90.0
        market = _trade(private=hidden)
        twin = _trade()
        self.assertEqual(_closes(market)[:40], _closes(twin)[:40])
        self.assertLess(market.bars[40]["close"], twin.bars[40]["close"])
        fall = 1 - market.price / twin.price
        self.assertGreater(fall, 0.02)
        self.assertLess(fall, 0.06)
        self.assertLess(sum(flow["informed"] for flow in market.flows[40:]), 0)

    def test_with_no_informed_trader_the_true_book_cannot_reach_the_tape(self):
        config = MarketConfig(informed_traders=0)
        market = _trade(config=config, private=lambda hour: 100.0 if hour < 40 else 90.0)
        self.assertEqual(market.bars, _trade(config=config).bars)

    def test_trend_followers_buy_into_a_rise(self):
        config = MarketConfig(value_traders=40, informed_traders=0, noise_traders=0, index_vol=0.0)
        market = _trade(config=config, public=lambda hour: 100.0 if hour < 10 else 110.0, hours=20)
        self.assertEqual(sum(flow["trend"] for flow in market.flows[:10]), 0)
        self.assertGreater(sum(flow["trend"] for flow in market.flows[11:16]), 0)


if __name__ == "__main__":
    unittest.main()
