"""Study comparisons tolerate platform roundoff, never changed meaning or material values."""
import pytest
from scripts.verify_delivery import cell_matches


@pytest.mark.parametrize("language,column,actual,expected,accepted", [
    ("Python", 5, "2395.0524421363", "2395.0524421359", True),
    ("Python", 5, "2395.0524421363", "2395.0624421363", False),
    ("SQL", 5, "2395.0524421363", "2395.0524421359", False),
    ("Python", 4, "2395.0524421363", "2395.0524421359", False),
    ("Python", 5, "True", "False", False),
    ("Python", 5, "nan", "nan ", False),
])
def test_study_value_comparison(language, column, actual, expected, accepted):
    row = ["LC07", language]
    assert cell_matches("Live_Coding", row, column, actual, expected) is accepted
