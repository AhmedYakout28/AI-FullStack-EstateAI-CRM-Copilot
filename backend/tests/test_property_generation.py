import random

from app.seed.gen_locations import SeededNeighborhood
from app.seed.gen_properties import generate_synthetic_property_records
from app.seed.locations_data import ALEXANDRIA_ZONES


class _FakeLocation:
    """Stand-in for a persisted Location row — only .id is needed at this stage."""

    def __init__(self, id_: int):
        self.id = id_


def _fake_neighborhoods() -> list[SeededNeighborhood]:
    neighborhoods = []
    next_id = 1
    for zone in ALEXANDRIA_ZONES:
        for nb in zone.neighborhoods:
            neighborhoods.append(SeededNeighborhood(location=_FakeLocation(next_id), seed=nb))
            next_id += 1
    return neighborhoods


def test_generated_properties_are_deterministic_for_same_seed():
    neighborhoods = _fake_neighborhoods()
    records_a = generate_synthetic_property_records(random.Random(42), neighborhoods, 50)
    records_b = generate_synthetic_property_records(random.Random(42), neighborhoods, 50)
    assert [r.price_egp for r in records_a] == [r.price_egp for r in records_b]
    assert [r.title for r in records_a] == [r.title for r in records_b]


def test_san_stefano_more_expensive_per_sqm_than_borg_el_arab_on_average():
    neighborhoods = _fake_neighborhoods()
    records = generate_synthetic_property_records(random.Random(7), neighborhoods, 800)

    def avg_price_per_sqm(name_en: str) -> float:
        matches = [r for r in records if r.location_name_en == name_en]
        assert matches, f"no generated properties for {name_en}"
        return sum(r.price_egp / r.area_sqm for r in matches) / len(matches)

    assert avg_price_per_sqm("San Stefano") > avg_price_per_sqm("Borg El Arab")


def test_no_negative_or_zero_prices_or_areas():
    neighborhoods = _fake_neighborhoods()
    records = generate_synthetic_property_records(random.Random(1), neighborhoods, 200)
    assert all(r.price_egp > 0 for r in records)
    assert all(r.area_sqm > 0 for r in records)
    assert all(r.bedrooms >= 0 for r in records)
    assert all(r.floor <= r.total_floors for r in records)


def test_all_records_flagged_as_demo():
    neighborhoods = _fake_neighborhoods()
    records = generate_synthetic_property_records(random.Random(3), neighborhoods, 30)
    assert all(r.is_demo for r in records)
