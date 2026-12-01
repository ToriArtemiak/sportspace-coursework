
from abc import ABC, abstractmethod


# Базова стратегія системи лояльності
class LoyaltyStrategy(ABC):

    @abstractmethod
    def calculate_points(self, price_uah: int) -> int:
        pass

    @abstractmethod
    def includes_pool(self) -> bool:
        pass


# Стандартна картка
class StandardStrategy(LoyaltyStrategy):

    def calculate_points(self, price_uah: int) -> int:
        return price_uah * 5 // 100

    def includes_pool(self) -> bool:
        return False


# Преміум-картка
class PremiumStrategy(LoyaltyStrategy):

    def calculate_points(self, price_uah: int) -> int:
        return price_uah * 10 // 100

    def includes_pool(self) -> bool:
        return True


# Корпоративна картка
class CorporateStrategy(LoyaltyStrategy):

    def calculate_points(self, price_uah: int) -> int:
        return price_uah * 7 // 100

    def includes_pool(self) -> bool:
        return False


# Вибір стратегії залежно від тарифу
def get_loyalty_strategy(tier: str) -> LoyaltyStrategy:

    strategies = {
        "standard": StandardStrategy,
        "premium": PremiumStrategy,
        "corporate": CorporateStrategy,
    }

    strategy_class = strategies.get(tier)

    if strategy_class is None:
        raise ValueError(f"Unknown loyalty tier: {tier}")

    return strategy_class()
