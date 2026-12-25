"""DC screen for the OVLO trial only. P0.5 still uses the original networks."""
from itertools import product

TIGHT = .0002 + 60 * 10e-6
PRECISION = .001 + 60 * 25e-6
STANDARD = .01 + 60 * 100e-6
REF_ERROR = .004


def corners(nominal, tol):
    return nominal * (1 - tol), nominal * (1 + tol)


def pins():
    """Check settled bias and ordering on a slow reference ramp."""
    enable, inhibited, passing = [], [], []
    en_on, en_off, ov_on, ov_off = [], [], [], []
    for top, bottom, leak in product(corners(10000, TIGHT), corners(3300, PRECISION),
                                     (-1.1e-6, 1.1e-6)):  # includes assumed 1 uA PG
        gain = 1 + top / bottom
        en_on.append(1.17 * gain + leak * top)
        en_off.append(1.07 * gain + leak * top)
        enable.append((5 - REF_ERROR - leak * top) / gain)
    for top, bottom, leak in product(corners(10000, TIGHT), corners(3600, PRECISION),
                                     (-.17e-6, .17e-6)):
        gain = 1 + top / bottom
        ov_on.append(1.23 * gain + leak * top)
        ov_off.append(1.12 * gain + leak * top)
        for ref in (5 - REF_ERROR, 5 + REF_ERROR):
            inhibited.append((ref - leak * top) / gain)
            for series, vol, pin in product(corners(1650, PRECISION), (0, .9), (-1e-7, 1e-7)):
                passing.append((ref/top + vol/series - pin) / (1/top + 1/bottom + 1/series))
    print(f'EN minimum {min(enable):.5f} V, OVLO normal {min(passing):.5f}–{max(passing):.5f} V, '
          f'released {min(inhibited):.5f}–{max(inhibited):.5f} V')
    print(f'REF5 rising: veto by {max(ov_on):.4f} V, earliest enable {min(en_on):.4f} V')
    print(f'REF5 falling: disable by {min(en_off):.4f} V, earliest veto release {max(ov_off):.4f} V')
    if not (.5 < min(passing) <= max(passing) < 1.07 and min(enable) > 1.23
            and 1.23 < min(inhibited) <= max(inhibited) < 1.5
            and max(ov_on) < min(en_on) and min(en_off) > max(ov_off)):
        raise ValueError('Review control pin margins')


def limits(pi):
    """Same load and tolerance assumptions as hardware/check_power.py."""
    top, trim, fb, ceiling = (3300, 75, TIGHT, 5.25) if pi else (6200, 1800, PRECISION, 5.5)
    start = .6 * (1 + (75000 + trim) / 10000)
    raw, trip = [], []
    error = REF_ERROR + .0055 + 2 * 20e-9 * 1016
    for sign in (-1, 1):
        upper = 75000 * (1 + sign * fb) + trim * (1 + sign * STANDARD)
        raw.append((.6 + sign * .009) * (1 + upper / (10000 * (1 - sign * fb))) + sign * .015)
        sense = top * (1 + sign * (PRECISION if pi else STANDARD))
        trip.append((5 + sign * error) * (1 + sense / (75000 * (1 - sign * TIGHT)))
                    + sign * 20e-9 * sense)
    minimum = raw[0] - (.100 if pi else .020 + .6 * .145)
    if not (minimum >= 4.90 and raw[1] < trip[0] < trip[1] < ceiling):
        raise ValueError('Review static window')
    return top, start, raw[1], minimum, trip, ceiling


if __name__ == '__main__':
    pins()
    for rail in ('Pi', 'A1'):
        _, nominal, high, low, trip, ceiling = limits(rail == 'Pi')
        print(f'{rail} nominal {nominal:.4f} V, load min {low:.6f} V, raw high {high:.6f} V, '
              f'trip {trip[0]:.6f}–{trip[1]:.6f} V, remaining {(ceiling-trip[1])*1000:.2f} mV')
