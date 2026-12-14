import pytest

from amir_teleop.mapping import joystick_velocity


@pytest.mark.parametrize("axes, expected", [
    ([0.25, 1.0], (0.5, 0.25)),
    ([0.0, 0.0], (0.0, 0.0)),
    ([-1.0, -0.5], (-0.25, -1.0)),
    ([], (0.0, 0.0)),
    ([1.0], (0.0, 0.0)),
    ([float("nan"), 1.0], (0.0, 0.0)),
])
def test_default_mapping(axes, expected):
    assert joystick_velocity(axes, 1, 0, 0.5, 1.0) == expected


def test_remap_and_invert():
    assert joystick_velocity([0.5, 0, -0.25], 0, 2, -1.0, 2.0) == (-0.5, -0.5)


def test_negative_index_is_not_a_valid_axis():
    assert joystick_velocity([1.0, 0.5], -1, 0, 1.0, 1.0) == (0.0, 0.0)
