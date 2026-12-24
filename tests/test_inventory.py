import pytest

from inventory import Inventory, ReservationError


def make() -> Inventory:
    return Inventory({"A": 5})


def test_reserve_decreases_stock():
    inv = make()
    assert inv.reserve("r1", "A", 5) == "r1"
    assert inv.state() == {"available": {"A": 0}, "active_ids": ["r1"]}


def test_cancel_returns_stock():
    inv = make()
    inv.reserve("r1", "A", 3)
    inv.cancel("r1")
    assert inv.state() == {"available": {"A": 5}, "active_ids": []}


def test_check_order_duplicate_before_unknown_sku():
    inv = make()
    inv.reserve("r1", "A", 1)
    with pytest.raises(ReservationError) as e:
        inv.reserve("r1", "ZZZ", 0)
    assert e.value.code == "duplicate_id"


def test_check_order_unknown_sku_before_quantity():
    with pytest.raises(ReservationError) as e:
        make().reserve("r1", "ZZZ", 0)
    assert e.value.code == "unknown_sku"


def test_check_order_quantity_before_stock():
    with pytest.raises(ReservationError) as e:
        make().reserve("r1", "A", 0)
    assert e.value.code == "invalid_quantity"


def test_id_stays_used_after_cancel():
    inv = make()
    inv.reserve("r1", "A", 1)
    inv.cancel("r1")
    with pytest.raises(ReservationError) as e:
        inv.reserve("r1", "A", 1)
    assert e.value.code == "duplicate_id"


def test_rejected_id_stays_free():
    inv = make()
    with pytest.raises(ReservationError):
        inv.reserve("r1", "A", 99)
    assert inv.reserve("r1", "A", 1) == "r1"


def test_cancel_twice_is_not_active():
    inv = make()
    inv.reserve("r1", "A", 1)
    inv.cancel("r1")
    with pytest.raises(ReservationError) as e:
        inv.cancel("r1")
    assert e.value.code == "not_active"
