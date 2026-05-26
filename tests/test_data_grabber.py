from data_grabber import process_data


def test_process_data_returns_two_tiers(sample_csv):
    low, high = process_data(sample_csv)
    assert len(low) <= 5
    assert len(high) <= 5
    assert not low.empty
    assert not high.empty


def test_no_symbol_overlap_between_tiers(sample_csv):
    low, high = process_data(sample_csv)
    overlap = set(low['Symbol']) & set(high['Symbol'])
    assert overlap == set()


def test_low_tier_price_range(sample_csv):
    low, _ = process_data(sample_csv)
    assert low['Price'].min() >= 0.0025
    assert low['Price'].max() <= 0.10
