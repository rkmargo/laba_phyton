"""Бизнес-логика резервирования товара. Не зависит от HTTP и FastAPI."""


class ReservationError(Exception):
    """Бизнес-отказ. `code` попадает в поле detail ответа."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class Inventory:
    def __init__(self, stock: dict[str, int]) -> None:
        self._available: dict[str, int] = dict(stock)
        self._known_skus: frozenset[str] = frozenset(stock)
        self._used_ids: set[str] = set()  # ID успешных резервов, навсегда
        self._active: dict[str, tuple[str, int]] = {}  # id -> (sku, quantity)

    def reserve(self, reservation_id: str, sku: str, quantity: int) -> str:
        # Порядок проверок задан в задании.
        if reservation_id in self._used_ids:
            raise ReservationError("duplicate_id")
        if sku not in self._known_skus:
            raise ReservationError("unknown_sku")
        if quantity < 1:
            raise ReservationError("invalid_quantity")
        if self._available[sku] < quantity:
            raise ReservationError("insufficient_stock")

        self._available[sku] -= quantity
        self._used_ids.add(reservation_id)
        self._active[reservation_id] = (sku, quantity)
        return reservation_id

    def cancel(self, reservation_id: str) -> None:
        if reservation_id not in self._active:
            raise ReservationError("not_active")
        sku, quantity = self._active.pop(reservation_id)
        self._available[sku] += quantity

    def state(self) -> dict:
        return {
            "available": dict(self._available),
            "active_ids": sorted(self._active),
        }
