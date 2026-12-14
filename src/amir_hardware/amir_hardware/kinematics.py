"""Four-wheel inverse kinematics, independent of ROS and GPIO."""

from math import isfinite


def wheel_rates(vx, vy, wz, radius, lx, ly):
    """Return rad/s in controller channel order for a body-frame twist."""
    if not all(map(isfinite, (vx, vy, wz, radius, lx, ly))):
        raise ValueError("Inputs must be finite")
    if radius <= 0 or lx < 0 or ly < 0:
        raise ValueError("Expected positive radius and nonnegative wheel offsets")

    turn = (lx + ly) * wz
    return (
        (vx - vy - turn) / radius,
        (vx + vy + turn) / radius,
        (vx + vy - turn) / radius,
        (vx - vy + turn) / radius,
    )


def normalized_commands(rates):
    """Preserve the original unit saturation threshold and wheel ratios."""
    peak = max(abs(rate) for rate in rates)
    scale = max(1.0, peak)
    return tuple(rate / scale for rate in rates)
