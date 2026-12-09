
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

# Factory Method — створення стратегій лояльності

class LoyaltyStrategyCreator(ABC):

    @abstractmethod
    def create_strategy(self) -> LoyaltyStrategy:
        pass


class StandardStrategyCreator(LoyaltyStrategyCreator):

    def create_strategy(self) -> LoyaltyStrategy:
        return StandardStrategy()


class PremiumStrategyCreator(LoyaltyStrategyCreator):

    def create_strategy(self) -> LoyaltyStrategy:
        return PremiumStrategy()


class CorporateStrategyCreator(LoyaltyStrategyCreator):

    def create_strategy(self) -> LoyaltyStrategy:
        return CorporateStrategy()


# Вибір фабрики залежно від типу картки
def get_loyalty_strategy(tier: str) -> LoyaltyStrategy:

    creators = {
        "standard": StandardStrategyCreator,
        "premium": PremiumStrategyCreator,
        "corporate": CorporateStrategyCreator,
    }

    creator_class = creators.get(tier)

    if creator_class is None:
        raise ValueError(f"Unknown loyalty tier: {tier}")

    creator = creator_class()
    return creator.create_strategy()
