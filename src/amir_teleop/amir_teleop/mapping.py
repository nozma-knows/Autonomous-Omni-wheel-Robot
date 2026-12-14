"""Translate joystick readings without requiring a ROS runtime."""

from math import isfinite


def joystick_velocity(axes, axis_linear, axis_angular, scale_linear, scale_angular):
    """Return forward and yaw commands, stopping on missing or invalid axes."""
    if not (0 <= axis_linear < len(axes) and 0 <= axis_angular < len(axes)):
        return 0.0, 0.0
    forward = axes[axis_linear] * scale_linear
    yaw = axes[axis_angular] * scale_angular
    if not (isfinite(forward) and isfinite(yaw)):
        return 0.0, 0.0
    return forward, yaw
