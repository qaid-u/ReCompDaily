"""Required tests that cannot be written yet: the feature does not exist.

These are placeholders with no assertions. A skip here is not coverage. Replace each
with a real test in the task named, and delete it from this list.
"""

import pytest

BLOCKED = {
    "totals_are_code_computed_with_decimal": "T-04: AC-009, AC-014",
    "meals_at_2350_and_0010_myt_get_correct_local_date": "T-04: DATA-MODEL day boundary",
    "editing_items_makes_zero_ai_calls": "T-05/T-08: AC-010",
    "model_totals_are_ignored": "T-08: AC-022",
    "timeout_error_or_rejected_output_saves_nothing": "T-09: AC-018, AC-019",
    "daily_cap_blocks_call_and_50_concurrent_make_20": "T-09: AC-021, TH-04",
    "upload_abuse_is_rejected_with_zero_ai_calls": "T-10: TH-03",
    "saved_food_pick_or_name_makes_zero_ai_calls_at_cap": "T-11: AC-024-026",
}


@pytest.mark.parametrize("name", BLOCKED)
def test_blocked(name: str) -> None:
    pytest.skip(f"BLOCKED, feature not built ({BLOCKED[name]})")
