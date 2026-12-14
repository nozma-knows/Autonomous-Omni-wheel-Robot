import pytest

from amir_hardware.kinematics import normalized_commands, wheel_rates


@pytest.mark.parametrize("twist, expected", [
    ((0, 0, 0), (0, 0, 0, 0)),
    ((0.033, 0, 0), (1, 1, 1, 1)),
    ((-0.033, 0, 0), (-1, -1, -1, -1)),
    ((0, 0.033, 0), (-1, 1, 1, -1)),
    ((0, 0, 1), (-0.32, 0.32, -0.32, 0.32)),
    ((0.033, 0.033, 0), (0, 2, 2, 0)),
])
def test_channel_order(twist, expected):
    radius = 1.0 if twist[2] else 0.033
    assert wheel_rates(*twist, radius, 0.18, 0.14) == pytest.approx(expected)


def test_mixed_motion_scales_all_channels_together():
    rates = wheel_rates(0.4, 0.1, 0.5, 0.1, 0.12, 0.08)
    assert rates == pytest.approx((2, 6, 4, 4))
    assert normalized_commands(rates) == pytest.approx((1/3, 1, 2/3, 2/3))


def test_small_inputs_are_not_amplified():
    rates = (-0.5, 0, 0.25, -0.125)
    assert normalized_commands(rates) == rates


@pytest.mark.parametrize("radius", [0, -1, float("nan")])
def test_invalid_radius(radius):
    with pytest.raises(ValueError):
        wheel_rates(0.1, 0, 0, radius, 0.18, 0.14)
