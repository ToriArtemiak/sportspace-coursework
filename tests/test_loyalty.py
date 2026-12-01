
import unittest

from app.loyalty import (
    get_loyalty_strategy,
    StandardStrategy,
    PremiumStrategy,
    CorporateStrategy,
)


class TestLoyaltyStrategies(unittest.TestCase):

    def test_standard_points(self):
        strategy = StandardStrategy()
        self.assertEqual(strategy.calculate_points(300), 15)

    def test_premium_points(self):
        strategy = PremiumStrategy()
        self.assertEqual(strategy.calculate_points(300), 30)

    def test_corporate_points(self):
        strategy = CorporateStrategy()
        self.assertEqual(strategy.calculate_points(300), 21)

    def test_premium_pool_access(self):
        self.assertTrue(PremiumStrategy().includes_pool())
        self.assertFalse(StandardStrategy().includes_pool())

    def test_invalid_tier(self):
        with self.assertRaises(ValueError):
            get_loyalty_strategy("unknown")


if __name__ == "__main__":
    unittest.main()
