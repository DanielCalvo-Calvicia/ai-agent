"""What an adapter that gives the prices of the models exchanges with the application. They are the domain's own classes, not copies: an adapter imports them from here and never from `domain/` (tests/test_clean_architecture.py)."""
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList

__all__ = ["PriceList"]
