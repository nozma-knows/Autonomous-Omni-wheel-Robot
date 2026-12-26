"""Offline controller shortlist screen. No hardware access or charging approval."""

import csv
from collections import Counter
from pathlib import Path

# TI DRV8411A §6.5, Eq. 3. Its ±6% mirror spec is at 1 A only.
# Use a -10% sensitivity case at the lower trial current, not a guarantee.
TRIAL_TOP, TRIAL_BOTTOM = 10000, 2000
MIRROR = 200e-6
R_TOL = .01 + 60 * 100e-6  # initial tolerance and 60 K of resistor drift
VM_NOMINAL = 5.898
LOGIC_V, MOTOR_V = 5.2199, 6.0162
LOGIC_A, SCANNER_A = 3.5, 1.0
MIN_V = 6.6  # loaded at converter inputs, after path drop
TRIAL_A = 8.0  # proposed steady design budget, not a fuse or trip rating
BALANCED_XH_A = 4.0  # PowerPackHub 50E 2S1P XH, continuous only
PACK_MAX_A = 5.0 * 5  # GNB50002S5A, Ah × continuous C rating


def check_buck_parts(rows):
    """Check the new stage separately from P0.9's three existing stages."""
    expected = {
        'C473367': ('TPS568215RNNR', 1), 'C408513': ('MWSA1205S-3R3MT', 1),
        'C21397': ('GRM32ER71E226KE15L', 4), 'C77101': ('GRM32ER61C476KE15L', 4),
        'C14663': ('CC0603KRX7R9BB104', 3), 'C19666': ('CL10A475KO8NNNC', 1),
        'C1622': ('CL10B473KB8NNNC', 1), 'C14858': ('CL10C101JB8NNNC', 1),
        'C25811': ('0603WAF2003T5E', 1), 'C25804': ('0603WAF1002T5E', 1),
        'C53280140': ('PTFR0603Q75K0N9', 1), 'C23264': ('0603WAF9100T5E', 1),
        'C51822132': ('PTFR0603Q10K0N9', 1),
    }
    parts = [r for r in rows if r['Scope'] == 'Shared buck']
    actual = {r['JLCPCB']: (r['MPN'], int(r['Qty_in_scope'])) for r in parts}
    if len(parts) != len(expected) or actual != expected:
        raise ValueError('Recheck the shared buck parts and calculations')
    for row in parts:
        if (int(row['Listed_stock']) < int(row['Qty_in_scope'])
                or 'Standard' not in row['Service'] or row['Assembly'] != 'SMT Assembly'):
            raise ValueError(f"Recheck JLCPCB listing for {row['MPN']}")
    print('Shared buck only: 21 placements across 13 stocked SMT codes in snapshot.')


def check_usb_target(rows):
    """Standalone charger selection only. P0.9 has a different source detector."""
    expected = {
        'C2765094': ('BQ25886RGER', 1), 'C895444': ('FUSB303BTMX', 1),
        'C138714': ('TPD4E05U06DQAR', 1), 'C3020560': ('USB4105-GF-A', 1),
        'C131337': ('B2B-PH-K-S(LF)(SN)', 1), 'C8465': ('WJ500V-5.08-2P', 1),
        'C285734': ('MHCI05020-1R0M-R8', 1), 'C2287': ('KT-0603Y', 1),
        'C22975': ('0603WAF2001T5E', 1), 'C23263': ('0603WAF9103T5E', 1),
        'C25804': ('0603WAF1002T5E', 4), 'C23264': ('0603WAF9100T5E', 1),
        'C22940': ('0603WAF2401T5E', 1), 'C23068': ('0603WAF5231T5E', 1),
        'C23000': ('0603WAF3012T5E', 1), 'C14663': ('CC0603KRX7R9BB104', 1),
        'C1622': ('CL10B473KB8NNNC', 1), 'C19666': ('CL10A475KO8NNNC', 2),
        'C21397': ('GRM32ER71E226KE15L', 8),
    }
    parts = [r for r in rows if r['Scope'] == 'USB-C target']
    actual = {r['JLCPCB']: (r['MPN'], int(r['Qty_in_scope'])) for r in parts}
    if len(parts) != len(expected) or actual != expected:
        raise ValueError('Recheck USB-C selection against the circuit')
    for row in parts:
        assembly = ('Wave Soldering' if row['JLCPCB'] in ('C131337', 'C8465')
                    else 'SMT Assembly')
        if (int(row['Listed_stock']) < int(row['Qty_in_scope'])
                or 'Standard' not in row['Service'] or row['Assembly'] != assembly):
            raise ValueError(f"Recheck JLCPCB listing for {row['MPN']}")
    print(f"USB-C target: {sum(q for _, q in actual.values())} placements, "
          f"{len(parts)} stocked codes in snapshot. Charging HOLD.")

    # BQ25886 §§7.5, 9.2.2. Illustrative error at an uncharacterized setpoint.
    ilim, ichg = 1110 / 910, 2400 / 3810
    input_high = ilim * 1.10 / (1 - R_TOL) + .010  # include auxiliary allowance
    if input_high >= 1.5:
        raise ValueError('Review input current on a 1.5 A advertisement')
    print(f'  ILIM {ilim:.3f} A nominal, {input_high:.3f} A high example. '
          f'ICHG {ichg:.3f} A, termination ~{ichg * 100:.0f} mA.')
    # BQ25886 §7.5 normal temperature. A two-wire charger sees the sum only.
    # Equal-cell arithmetic illustrates balance onset, never a safety limit.
    for strap, vmin, vmax in [('grounded (P1.0)', 8.159, 8.241),
                              ('floating (alternative)', 8.358, 8.442)]:
        print(f'  VSET {strap}: {vmin:.3f}–{vmax:.3f} V, '
              f'{vmin/2:.4f}–{vmax/2:.4f} V each if equal. '
              f'Upper end vs 8.400 V: {(vmax-8.4)*1000:+.0f} mV.')
    # Semitec 103AT-2 table, R1208 to REGN and R1209 in parallel with NTC.
    # Nominal ratios only. The pack surface and ambient can differ.
    for temp, ntc_k in [(0, 27.28), (45, 4.911), (50, 4.160), (60, 3.020)]:
        ts = 1 / (1 + 5.23 / 30.1 + 5.23 / ntc_k)
        print(f'  {temp:2} C probe: TS/REGN {ts:.2%}.')
    print('  BQ25886 nominal warm threshold 44.75%, hot suspend 34.375%. '
          'No 45 C shutdown. Verify the exact pack and probe.')
    # Table 3 D+/D- limits apply independently of the Type-C advertisement.
    for source, limit in [('DCP', 3), ('unknown', .5)]:
        amps = min(ichg, 5 * min(ilim, limit) * .85 / 8.442)
        print(f'  With CC permission and {source}: {amps:.3f} A near 8.442 V '
              'before taper at 5 V, 85% efficiency.')

    # OUT1 open, /CE biased by equal 10k resistors. Include nominal 900k
    # internal pulldown and a 5 uA combined leakage sensitivity case.
    lo, hi = 10000 * (1 - R_TOL), 10000 * (1 + R_TOL)
    g = 1 / hi + 1 / lo + 1 / 900000
    ce_min = (4.3 / hi - 5e-6) / g
    ce_max = (5.5 / lo + 5e-6) / g
    if not (1.3 < ce_min < ce_max < 3.6 and 5.5 / lo < .002):
        raise ValueError('Review OUT1 and /CE levels')
    print(f'  Open contact or released OUT1: /CE {ce_min:.2f}–{ce_max:.2f} V '
          'example. Verify GPIO low, startup and transitions on a fixture.')


def check_shortlist(rows):
    """Two mutually exclusive drive options. Count only the listed parts."""
    required = {
        'Core': {'C94355': 1, 'C404027': 1, 'C2655100': 1, 'C113281': 1},
        'Power trial': {'C22428366': 3, 'C408484': 3},
        'Balance trial': {'C2865505': 1, 'C185369': 1, 'C22925': 1, 'C22787': 1,
                          'C22775': 1, 'C25819': 1, 'C14663': 4},
        'Drive fallback': {'C3040833': 4},
        'Drive trial': {'C22428260': 2, 'C113281': 1},
    }
    common = ('Core', 'Interface', 'Power trial', 'Stop trial', 'LiPo protection', 'LiPo interface',
              'Balance trial', 'Charge trial')
    groups, catalog = {}, {}
    for row in rows:
        scope, code = row['Scope'], row['JLCPCB']
        if scope not in (*common, 'Motion support', 'Drive fallback', 'Drive trial'):
            continue
        record = (row['MPN'], row['Assembly'], row['Service'], int(row['Listed_stock']))
        qty = int(row['Qty_in_scope'])
        if (catalog.setdefault(code, record) != record or 'Standard' not in record[2]
                or not record[1] or qty < 1):
            raise ValueError(f'Recheck catalog listing for {code}')
        groups.setdefault(scope, Counter())[code] += qty
    for scope, expected in required.items():
        if any(groups.get(scope, {}).get(c) != n for c, n in expected.items()):
            raise ValueError(f'Recheck {scope} parts')
    if sum(groups['Core'].values()) != 24:
        raise ValueError('Recheck core placements')
    for choice in ('Drive trial', 'Drive fallback'):
        demand = sum((groups[group] for group in common), groups[choice])
        if choice == "Drive trial":
            demand += groups["Motion support"]
        for code, qty in demand.items():
            if qty > catalog[code][-1]:
                raise ValueError(f'Insufficient listed stock for {code} in {choice}')


def drive_parts():
    with Path(__file__).with_name('controller-candidates.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    check_shortlist(rows)
    rows = [row for row in rows if row['Scope'] == 'Drive trial']
    parts = {r['Function']: r for r in rows}
    if len(rows) != len(parts) or sum(int(r['Qty_in_scope']) for r in rows) != 18:
        raise ValueError('Recheck the drive trial placements')
    for name, code, qty in [('Dual bridges', 'C22428260', 2), ('Reference bottom', 'C22975', 1),
                            ('Bias', 'C25804', 4), ('Current', 'C25981', 4),
                            ('Bypass', 'C14663', 4), ('Bulk', 'C21397', 2),
                            ('Disable', 'C113281', 1)]:
        row = parts[name]
        if row['JLCPCB'] != code or int(row['Qty_in_scope']) != qty:
            raise ValueError(f'Recheck {name} before using these calculations')
    print('Snapshot covers listed groups for one robot per option. '
          'Core: 24 placements. Dual trial adds 18. Neither is a complete BOM.')


def reference(vm, high=False):
    """Steady divider voltage. Excludes pin loading and capacitor discharge."""
    tol = R_TOL if high else 0
    bottom = TRIAL_BOTTOM * (1 + tol)
    return vm * bottom / (TRIAL_TOP * (1 - tol) + bottom)


def trip(vm, high=False):
    """Approximate DC chopping threshold before ADC loading."""
    tol = R_TOL if high else 0
    return reference(vm, high) / (8200 * (1 - tol) * MIRROR * (.90 if high else 1))


def input_amps(wheel_a, volts=MIN_V, efficiency=.80):
    """Simultaneous rail load, assigning the scanner budget once at the higher rail."""
    watts = LOGIC_A * LOGIC_V + (4 * wheel_a + SCANNER_A) * MOTOR_V
    return watts / (volts * efficiency)


def operating_budget(rail, upper_rail, low_efficiency):
    """Scenario estimates at the regulator output. See battery-options.md for sources."""
    # Wheels are mean supply amps per bridge channel over the named event.
    # Chopped winding current can differ substantially from supply current.
    # The last case deliberately assumes full duty at the high chopping estimate.
    # Pi, board/encoders and scanner currents on the main supply, in amps.
    auxiliary = .15
    mapping = 1.20 + auxiliary + .40
    heavy = 1.40 + .20 + .45
    # Scenario, non-drive amps, mean supply amps per wheel, rail voltage.
    cases = (
        ('Boot, scanner core starting', .85 + auxiliary + .60, 0, rail),
        ('Idle, scanner asleep', .60 + auxiliary + .10, 0, rail),
        ('Scanner spin-up, parked', 1.20 + auxiliary + 1.00, 0, rail),
        ('Stationary SLAM', mapping, 0, rail),
        ('Easy driving', mapping, .20, rail),
        ('Higher drag or turning', mapping, .35, rail),
        ('Four-wheel acceleration', mapping, .50, rail),
        ('Heavy compute and drive', heavy, trip(upper_rail, high=True), upper_rail),
    )
    print(f'Shared supply estimates excluding inrush. Battery amps at 7.4 V / 90% '
          f'and {MIN_V:g} V / {low_efficiency:.0%}. Last column uses {MIN_V:g} V.')
    low_loads = {}
    for name, base, wheel, voltage in cases:
        watts = voltage * (base + 4 * wheel)
        typical = watts / (7.4 * .90)
        low = watts / (MIN_V * low_efficiency)
        low_loads[name] = low
        required = watts / (MIN_V * BALANCED_XH_A)
        print(f'  {name:30} {watts:5.2f} W out  {typical:.2f} A / {low:.2f} A  '
              f'min efficiency for {BALANCED_XH_A:g} A: {required:.1%}')

    # SmallRig 4331 uses its own USB-C charger. Only the discharge path
    # through the specific plate is being compared here.
    for path, ceiling in [('50E XH continuous', BALANCED_XH_A),
                          ('4331 via 3018 DC5521', 2.0),
                          ('4331 via 3168B DC5521', 3.0)]:
        exceeds = [name for name, amps in low_loads.items() if amps > ceiling]
        print(f'  {path} ({ceiling:g} A), low-input cases above rating: '
              f'{", ".join(exceeds) or "none modeled"}.')

    # Invert the budget so measured aggregate motor current can replace guesses.
    for label, base, voltage in (('Mapping', mapping, rail),
                                 ('Heavy compute', heavy, upper_rail)):
        for fraction in (1.0, .8):
            target = BALANCED_XH_A * fraction
            drive = target * MIN_V * low_efficiency / voltage - base
            print(f'  {label}, {target:.1f} A pack target: {drive:.2f} A available '
                  f'to all wheels ({drive / 4:.3f} A each with equal loads).')
    print('  HOLD: measure simultaneous loads, peak duration, cable drop and heat. '
          'No allowance for the unspecified 8 A startup duration.')


def check_buck_stage(low_dc, high_dc):
    """TPS568215 Tables 7-3 and 8-2. Sensitivities, not guaranteed limits."""
    # Full 8 A bench load. Model hot FETs at twice typical 25 C resistance
    # and copper at 1.3x specified DCR. Ignore transition and layout losses.
    load = 8.0
    hs, ls, dcr = .019 * 2, .0094 * 2, .007 * 1.3
    duty = (high_dc + load * (dcr + ls)) / (MIN_V - load * (hs - ls))
    # Figure 6-17 shows ~350 kHz at 5.5 V out. Bracket the 400 kHz setting.
    off_ns = (1 - duty) * 1e9 / 450e3
    # Include -20% initial tolerance and another 30% inductance loss.
    inductance = 3.3e-6 * .80 * .70
    ripple = low_dc * (1 - low_dc / 8.4) / (320e3 * inductance)
    peak = load + ripple / 2
    rms = (load ** 2 + ripple ** 2 / 12) ** .5
    # ILIM is a valley threshold. This estimate assumes regulated operation.
    limit_peak = 10.8 + ripple
    print(f'  8 A trial: duty {duty:.1%}, off {off_ns:.0f} ns vs 310 ns max at test point. '
          f'Inductor {ripple:.2f} A pp, {peak:.2f} A peak, {rms:.2f} A RMS. '
          f'At upper valley limit: {limit_peak:.2f} A peak estimate.')
    if off_ns <= 310 or rms >= 12 or limit_peak >= 17.6:
        raise ValueError('Review duty or MWSA1205S-3R3MT current margins')
    # Ideal ceramic ripple at TI minimum C, excluding ESR, ESL and load steps.
    capacitive = ripple / (8 * 320e3 * 88e-6)
    print(f'  At 88 uF effective: {capacitive * 1e3:.1f} mV pp ideal ripple. '
          f'Need >= {40/(4*22):.1%} input and >= {88/(4*47):.1%} output capacitance retained.')
    if capacitive >= .030:
        raise ValueError('Capacitive ripple alone uses the full 30 mV pp budget')
    print('  HOLD: verify hot dropout, capacitance, reverse energy, transient response '
          'and efficiency on the actual board.')


def check_shared_rail():
    """Single buck trial. Same path resistances as P0.9, independent branches."""
    ripple = .015  # one-sided allowance, excludes load steps
    # (minimum at load, assumed full-load path drop, maximum at no load)
    paths = {
        'Pi': (4.90, LOGIC_A * .020 + 3 * .010, 5.25),
        'A1 core': (4.90, SCANNER_A * .020 + .6 * (.100 + .045), 5.50),
        'A1 spin': (5.00, SCANNER_A * .020 + .4 * .100, 9.00),
    }
    low = max(floor + drop for floor, drop, _ in paths.values()) + ripple
    high = min(ceiling for _, _, ceiling in paths.values()) - ripple
    print(f'One buck: DC window {low:.4f}–{high:.4f} V before load steps.')
    # Even with a single tight upper resistor and no trim resistor, find
    # the nominal Rtop/Rbottom interval allowed by both reference corners.
    tol = .0002 + 60 * 10e-6
    ratio_min = (low / .591 - 1) * (1 + tol) / (1 - tol)
    ratio_max = (high / .609 - 1) * (1 - tol) / (1 + tol)
    print(f'  TPS56837 example needs ratio >= {ratio_min:.5f} and <= {ratio_max:.5f}. '
          + ('No overlap.' if ratio_min > ratio_max else 'Check transients.'))

    # TPS568215 §6.5 specifies 594–606 mV across temperature at VIN=12 V.
    # Sweep initial tolerances and opposing 60 K drifts. Line/load regulation,
    # FB bias and switching transients still have to fit the residual margin.
    def feedback(sign):
        upper = 75000 * (1 + sign * tol) + 910 * (1 + sign * R_TOL)
        lower = 10000 * (1 - sign * tol)
        return (.600 + sign * .006) * (1 + upper / lower)

    bottom, trial, top = (feedback(sign) for sign in (-1, 0, 1))
    print(f'  TPS568215 {trial:.4f} V nominal, {bottom:.4f}–{top:.4f} V DC. '
          f'Remaining sag/rise {(bottom-low)*1000:.1f}/{(high-top)*1000:.1f} mV.')
    for name, (floor, drop, ceiling) in paths.items():
        delivered = bottom - drop - ripple
        print(f'  {name}: {delivered:.4f} V loaded minimum, {top+ripple:.4f} V no-drop high.')
        if delivered < floor or top + ripple > ceiling:
            raise ValueError(f'Review shared converter margin for {name}')
    check_buck_stage(bottom, top)

    # Wheel current is an estimate of chopping current, not a peak guarantee.
    # Budget four simultaneous channels at full duty, using the upper rail.
    vm = top + ripple
    output = LOGIC_A + SCANNER_A + 4 * trip(vm, high=True)
    if output > 8.0:
        raise ValueError('Simultaneous sizing load exceeds TPS568215 output rating')
    efficiency = .80
    watts = vm * output / efficiency
    pack = watts / MIN_V
    print(f'  Per wheel {trip(trial):.3f} A nominal, {trip(vm, high=True):.3f} A '
          f'high case. Output {output:.2f} A, input {pack:.2f} A at {MIN_V} V / 80%.')
    # Pairs of limits belong to the exact SKUs in battery-options.md.
    # A startup rating is not a sustained rating. Ignore connector losses
    # here, so these are optimistic ceilings even at the trial efficiency.
    print(f'  All allowances together for sizing: {watts:.1f} W before battery leads.')
    for name, amps, power in (
        ('PowerPackHub 50E balanced XH', BALANCED_XH_A, None),
        ('ND2057HD34', 8.0, 40.0),
        ('GS2057DH', 8.0, None),
    ):
        available = amps * MIN_V
        if power is not None:
            available = min(available, power)
        limit = available * efficiency / vm
        status = 'exceeds rating' if output > limit else 'within listed bounds only'
        print(f'  {name}: {limit:.2f} A shared output ceiling at {vm:.4f} V '
              f'({status}). No purchase or charge clearance.')
    print('  HOLD: verify startup, losses, thermal limits, rail noise and braking. '
          'These figures do not bound peaks.')
    operating_budget(trial, vm, efficiency)


def check_rails():
    """P0.9 static sensitivity screen. Excludes faults, switching and actual loads."""
    # Opposing resistor drift over 60 K, as in the A.2 study. The buck
    # reference interval is specified for 5 V CCM. Recheck at our operating points.
    precision = .001 + 60 * 25e-6
    ripple = .015  # illustrative one-sided allowance
    for name, upper, trim, ov_trim, nominal in (
        ("Logic", 75000, 150, 0, 5.109),
        ("Scanner", 75000, 1800, 1100, 5.208),
        ("Wheels", 85000, 3300, None, VM_NOMINAL),
    ):
        if abs(.6 * (1 + (upper + trim) / 10000) - nominal) > 1e-6:
            raise ValueError(f"Review {name} feedback")
        tight = .0002 + 60 * 10e-6
        fb_tol = tight if name == "Logic" else precision
        low, high = [
            ref * (1 + (upper * (1+s*fb_tol) + trim * (1+s*R_TOL))
                   / (10000 * (1-s*fb_tol)))
            for s, ref in ((-1, .591), (1, .609))
        ]
        print(f"{name} raw DC {low:.4f}–{high:.4f} V, nominal {nominal:.4f} V")
        if ov_trim is None:
            if high > MOTOR_V:
                raise ValueError("Wheel budget below DC screen")
            print("HOLD: check dropout and returned energy with cutoff open.")
            continue

        # TPS259481A OVLO leakage ±100 nA, opposing upper/lower arm errors.
        trips = []
        for s, ref in ((-1, 1.18), (1, 1.23)):
            top = (34800 if name == "Logic" else 75000) * (1+s*precision)
            bottom = (10000 if name == "Logic" else 20000) * (1-s*precision)
            bottom += ov_trim * (1-s*R_TOL)
            trips.append(ref * (1 + top / bottom) + s * 1e-7 * top)
        print(f"  Coarse OVLO rising {trips[0]:.4f}–{trips[1]:.4f} V")
        if high + ripple >= trips[0]:
            raise ValueError(f"{name} regulation could overlap OVLO")
        if name == "Logic":
            # All logic passes through U802. Only Pi current sees the J8 path.
            pi = low - LOGIC_A*.020 - 3*.010 - ripple
            print(f"  Pi minimum {pi:.4f} V, margin {(pi-4.9)*1000:.1f} mV")
            if pi < 4.90 or high > LOGIC_V or high + ripple > 5.25:
                raise ValueError("Review Pi budget")
            ceiling = 5.25
        else:
            shared = low - SCANNER_A*.020 - ripple
            core = shared - .6*(.100 + .045)
            spin = shared - .4*.100
            print(f"  Scanner minima: core {core:.4f} V, motor {spin:.4f} V")
            if core < 4.9 or spin < 5 or high + ripple > 5.5:
                raise ValueError("Review A1 budget")
            ceiling = 5.5
        # Check both operating headroom and the earliest nuisance trip.
        # The late OVLO threshold cannot guarantee the load ceiling.
        print(f"  Remaining rise before load target: {(ceiling-high-ripple)*1000:.1f} mV. "
              f"Before earliest OVLO: {(trips[0]-high-ripple)*1000:.1f} mV.")
        print("  HOLD: measure startup, motor transients, power loss and retry.")


def check_balance():
    """BQ29200 §§7.5–7.6 and 8.3.5. Hypothetical enable, never a live pack test."""
    # Thresholds specified at 7.6 V. The device senses voltage difference,
    # not capacity. Do not convert voltage mismatch into mAh.
    print("Balance held OFF. If enabled, start at 17–45 mV difference at 7.6 V.")
    mismatch_mah = 5000 * .01
    for ma in (5, 10, 15):  # §7.6 at 120 ohms, RVD = 100 ohms
        print(f"  {ma} mA: {mismatch_mah/ma:.2f} h for 50 mAh, "
              f"{ma*4} mAh in four hours of continuous bleed.")
    # Conservative design screen if the upper-cell current flows through
    # the VDD resistor. Include pull-up load, assume 6 uA IC bias for the
    # illustration only. Verify the actual switching waveform at TP1106.
    bleed = .015
    pull = 8.4 / (47000 * (1-R_TOL))
    drop = (bleed + pull + 6e-6) * 100 * (1+R_TOL)
    print(f"  Upper bleed example: up to {drop:.3f} V filter drop under these "
          f"assumptions. At 6.6 V input that leaves {6.6-drop:.3f} V locally.")
    if 6.6-drop >= 6 or 8.2-drop <= 6:
        raise ValueError("Recheck local balance supply margins")
    # Screen all four current-path resistors at full bleed, before derating.
    mw = 1000 * (bleed+pull+6e-6)**2 * 261 * (1+R_TOL)
    if mw >= 100:
        raise ValueError("Recheck balancer resistor ratings")
    print(f"  Largest resistor stress example {mw:.1f} mW. Check derating.")
    # With the midpoint missing, neither a half-pack bias nor zero volts
    # is guaranteed. A low VC1 could exceed the 8 V differential rating.
    print(f"  Missing tap case: VC2 = 8.241 V requires VC1 >= {8.241-8:.3f} V "
          "even for the absolute maximum differential. Verify before power.")


def check_cell_permission():
    """Offline fault cases for sheets 11–12. No permission hardware is fitted."""
    # An intact pack and a newly broken tap can have identical sense voltages.
    # With stiff end rails, C1102, C1103 and C1104 all load the floating tap
    # after the short RC transients. Illustrative NET leakage, not an IC spec.
    for leakage_na in (10, 100, 1000):
        seconds = 3 * 100e-9 * .100 / (leakage_na * 1e-9)
        print(f"Open tap: {seconds:g} s to drift 100 mV at {leakage_na} nA net. "
              "No finite bound at zero net leakage.")

    # Could an asymmetric two-resistor bias force a floating tap outside
    # the cell window, yet keep both BQ29200 inputs within 0..5 V?
    # At 7.2 V the larger share must exceed 4.2 V. At 8.4 V it must
    # stay at most 5 V. Check opposing tolerances even before leakage.
    spread = (1 + R_TOL) / (1 - R_TOL)
    ratio_min = 4200 / 3000 * spread
    ratio_max = 5000 / 3400 / spread
    if ratio_min < ratio_max:
        raise ValueError("Revisit open-tap divider feasibility")
    print(f"Open-tap bias: nominal Rlarge/Rsmall must be >{ratio_min:.4f} "
          f"and <={ratio_max:.4f}. Reject this divider tolerance.")

    # Hypothetical inputs in mV. Never infer tap continuity from ADC values.
    # 'margin' includes measurement error and rise during shutdown. The test
    # value below is a sensitivity case, not a verified hardware allowance.
    def screen(a, b, *, margin, main, tap_test, fresh, protection, qualified,
               usb_ok, master_off, temperature_ok, local_vdd, vc2):
        def valid_cell(v):
            return type(v) is int and 3000 + margin < v < 4200 - margin

        if (not all(x is True for x in (main, tap_test, fresh, protection, qualified))
                or type(margin) is not int or margin <= 0
                or not valid_cell(a) or not valid_cell(b)
                # Allow independent errors on both cells and a stack reading.
                or type(vc2) is not int or abs(vc2 - (a + b)) > 3 * margin
                or not 6000 + margin < vc2 < 8400 - margin
                or type(local_vdd) is not int or local_vdd > vc2 + 2 * margin
                or not 4000 + margin < local_vdd < 8400 - margin):
            return False, False, False
        # Last flag means only that the shared cell veto has cleared.
        # USB absence, rearm and the drive interlock remain independent.
        session = all(x is True for x in (usb_ok, master_off, temperature_ok))
        # Static mismatch at the highest regulated pack voltage. Continue
        # checking individual limits even with small initial mismatch.
        charge = session and 8241 + abs(a - b) + 2 * margin < 2 * 4200
        balance = session and local_vdd > 6000 + margin
        return charge, balance, True

    ok = dict(margin=20, main=True, tap_test=True, fresh=True, protection=True,
              qualified=True, usb_ok=True, master_off=True, temperature_ok=True,
              local_vdd=6400, vc2=7800)
    blocked = (False, False, False)
    cases = 0

    def test(expected, a=3950, b=3850, **changes):
        nonlocal cases
        actual = screen(a, b, **{**ok, **changes})
        if actual != expected:
            raise ValueError(f"Cell screen {a}/{b} {changes}: {actual} != {expected}")
        cases += 1

    # Both insertion orders, loss of either lead, reset, stale readings,
    # protection trip, unverified pack and unverified uncertainty budget.
    for key in ("main", "tap_test", "fresh", "protection", "qualified", "margin"):
        for value in (False, None):
            test(blocked, **{key: value})
    test(blocked, main=False, tap_test=False)
    test(blocked, 3900, 3900, tap_test=False)
    for v in (None, float("nan"), 0, 3020, 4180, 4221):
        # Keep the stack reading consistent for out-of-range cells.
        total = v + 3900 if type(v) is int else 7800
        test(blocked, v, 3900, vc2=total)
        test(blocked, 3900, v, vc2=total)
    for key in ("usb_ok", "master_off", "temperature_ok"):
        for value in (False, None):
            test((False, False, True), **{key: value})
    for key in ("local_vdd", "vc2"):
        for value in (None, 4020, 8380):
            test(blocked, **{key: value})
    test(blocked, local_vdd=7841)
    test(blocked, vc2=7739)
    test((True, False, True), local_vdd=6020)
    test((True, True, True), 3900, 3900)  # permission only, no bleed requested
    for sign in (-1, 1):
        test((True, True, True), 3900 + sign * 59, 3900 - sign * 59)
        test((False, True, True), 3900 + sign * 60, 3900 - sign * 60)
    test((False, True, True), 3960, 3841, vc2=7801)
    print(f"{cases} hypothetical cell permission cases passed. "
          "HOLD: continuity, pack limits and response time unverified.")


def check_charger():
    """BQ25886 §§7.5, 8.3 and Fig. 20. Trial settings only, with BAT open."""
    pack_high = 8.241  # VSET grounded. TI max over specified regulation conditions.
    ichg = 3900 / 3810
    ilim = 1110 / 499
    if not 1 <= ichg <= 2.2 or not .5 <= ilim < 3:
        raise ValueError("Recheck charge and input programming")
    print(f"BQ25886: {ichg:.3f} A programmed, {ilim:.3f} A input ceiling, nominal only.")
    # 85% efficiency is illustrative. Neglect housekeeping and cable losses.
    for volts, source in [(5, .5), (5, 3), (4.3, 3)]:
        available = volts * min(source, ilim) * .85 / pack_high
        print(f"  {volts:g} V / {source:g} A: {available:.3f} A power budget before ICHG limit.")
    # A regulated total does not ensure safe individual cell voltages.
    # 4.20 V is a provisional screen, not a confirmed pack rating.
    delta = .20
    high_cell = (pack_high + delta) / 2
    if high_cell <= 4.2:
        raise ValueError("Recheck imbalance example")
    print(f"  {pack_high} V with {delta:.2f} V imbalance gives {high_cell:.4f} V on one cell.")
    # 103AT-2 at 25 C, open and short. No physical temperature window assumed.
    def ts_ratio(ntc):
        return 1 / (1 + 5230 / 30100 + 5230 / ntc) if ntc else 0

    # TI §7.5 boost-mode VT5 and VT1 bounds. Do not equate an in-range reading
    # with thermal contact or verified pack limits.
    if not ts_ratio(0) < .33875 < .34875 < ts_ratio(10000) < .7275 < .7375 < ts_ratio(float("inf")):
        raise ValueError("Review thermistor bias and open/short faults")
    print("  HOLD: verify individual cells, NTC contact, source detection and charge interlocks.")


def check_return_pulse():
    """One short current pulse on VM with no buck absorption or load credit."""
    from math import log

    # Ignore local MLCC energy storage. Assume a settled bank, equal sharing,
    # 20% negative capacitor tolerance and 12 mΩ per can at 100 kHz.
    # 10 mΩ extra is a test assumption for the common path. Excludes ESL.
    v0 = MOTOR_V + .015
    amps, width = 4.6, .0004  # Same stress example as brake-a2.cir
    limit = 7.2  # Engineering target below 7.5 V motor operating ceiling
    resistance = .05 * (1 + .01 + 60*50e-6) + .010

    def peak(count, duration):
        return v0 + amps * (resistance + .012 / count + duration / (.0008 * count))

    for count in (2, 3):
        print(f"{count} x 1000 uF, {amps:g} A / 400 us: {peak(count, width):.3f} V")
    if not peak(2, width) > limit > peak(3, width):
        raise ValueError("Review wheel bank count")
    longest = ((limit - v0)/amps - resistance - .012/3) * .0024
    if peak(3, .001) <= 7.5:
        raise ValueError("Review the sustained-return counterexample")
    print(f"VM reaches {limit:g} V at {longest*1e6:.0f} us in this model. "
          f"1 ms would reach {peak(3, .001):.3f} V. No sustained clamp.")
    # For the recovery estimate take high capacitance, a high R1009,
    # no other loads and no source. Regulation can keep VM live indefinitely.
    c_max = 1.2 * (3*.001 + 4*22e-6 + 2*.1e-6)
    tau = (1000*(1+R_TOL) + resistance + .012/3) * c_max
    print(f"Bleed only, source absent, 7.2 to 0.5 V: {tau*log(7.2/.5):.2f} s. "
          f"At 22 ms nominal ramp: {c_max*MOTOR_V/.022:.2f} A capacitor load.")
    print("HOLD: verify loop stability, cutoff, repeated pulses and actual decay.")


def check_midpoint():
    """Open HY2120 discharge switch, persistent P+ to P- short, USB absent."""
    # B- is the reference. P+ = B+, so the short pulls charger ground to B+.
    # No current through the balance resistor in this open-circuit model.
    # Any internal clamp current would itself need a path around the cutoff.
    mid_min = -.3  # MP2672 absolute rating, p. 7
    for lower, upper in [(3.7, 3.7), (4.2, 4.2), (3.4, 4.1)]:
        charger_ground = lower + upper
        mid = lower - charger_ground
        if mid >= mid_min:
            raise ValueError('Recheck the direct MID fault model')
        print(f'Cells {lower:.1f}/{upper:.1f} V: open-circuit MID {mid:.1f} V '
              f'vs {mid_min:g} V minimum. Reject direct tap to protected charger.')


def check_protection():
    """Screen the HY2120-CB path. No live pack tests."""
    expected = {
        'C116509': ('HY2120-CB', 1), 'C157569': ('CSD17576Q5B', 2),
        'C23138': ('0603WAF3300T5E', 2), 'C22975': ('0603WAF2001T5E', 1),
        'C14663': ('CC0603KRX7R9BB104', 2), 'C723413': ('PA2512FKF7T0R01E', 1),
    }
    with Path(__file__).with_name('controller-candidates.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['Scope'] == 'LiPo protection']
    actual = {r['JLCPCB']: (r['MPN'], int(r['Qty_in_scope'])) for r in rows}
    if len(rows) != len(expected) or actual != expected:
        raise ValueError('Recheck the protection circuit against the shortlist')

    # HYCON §§6, 9–11. Sense the added resistor and BOTH switches.
    # TI RDS(on) at 4.5 V gate bias. No guaranteed minimum, so use
    # zero switch resistance for the upper current sensitivity bound.
    shunt = .010
    typ = shunt + 2 * .0024
    print(f'At {TRIAL_A:g} A: {TRIAL_A * typ * 1000:.1f} mV typical path drop, '
          f'{TRIAL_A**2 * shunt:.2f} W nominal shunt loss.')
    print(f'Overcurrent detection at 25 C: {.200 / typ:.2f} A typical. '
          f'At 170 mV and {TRIAL_A:g} A, total path must be below '
          f'{.170 / TRIAL_A * 1000:.2f} milliohms.')
    # TI CSD17576Q5B Fig. 8 typical multipliers applied to 25 C maximum.
    # Model the shunt at the same temperature with ±100 ppm/K drift.
    # HYCON specifies 170–230 mV at 25 C. Hold these values fixed to
    # isolate resistance effects, without extrapolating a detector guarantee.
    print('Sensitivity only, before delay. Extra R is the remaining sensed '
          'resistance budget at the low threshold. No PCB losses included.')
    for temp, factor in [(0, .92), (25, 1), (50, 1.12), (75, 1.25),
                         (100, 1.42), (125, 1.60)]:
        drift = abs(temp - 25) * 100e-6
        high = shunt * 1.01 * (1 + drift) + 2 * .0029 * factor
        low = shunt * .99 * (1 - drift)
        extra = .170 / TRIAL_A - high
        print(f'{temp:3} C parts: {.170 / high:.2f}–{.230 / low:.2f} A, '
              f'extra R < {extra * 1000:.2f} milliohms')
        if extra <= 0 or PACK_MAX_A * low <= .230:
            raise SystemExit('Revisit protection thresholds before testing')
        if temp == 100:
            print(f'  With 3 additional milliohms: {.170 / (high + .003):.2f} A '
                  'at 170 mV. Measure hot trip and actual peak loads.')


def main():
    with Path(__file__).with_name('controller-candidates.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    check_buck_parts(rows)
    check_usb_target(rows)
    check_shared_rail()
    print('P0.9 reference follows (separate regulators and unprotected pack).')
    drive_parts()
    check_rails()
    check_return_pulse()
    # Apply the same load assumptions to both bridge choices. This is the
    # equal share of the proposed budget before any transient reserve.
    available = TRIAL_A * MIN_V * .80 - LOGIC_A * LOGIC_V - SCANNER_A * MOTOR_V
    print(f'At {MIN_V} V and 80%, equal wheel share of {TRIAL_A:g} A input: '
          f'{available / (4 * MOTOR_V):.3f} A per wheel before margin. '
          f'Old 1.133 A high case on this basis: {input_amps(1.133):.2f} A input.')
    # TI DRV8411A §8.4.2. VREF must follow VM below 3.6 V. The old
    # 3.3 V source stays on after wheel cutoff. Evaluate the switched rail.
    print(f'Old divider after cutoff: {3.3 * 10000 / 32000:.3f} V at VM = 0 V. '
          'Reject always-on reference.')
    for vm in (0, 1.65, 3.6, VM_NOMINAL, MOTOR_V, 7.5):
        if not 0 <= reference(vm, high=True) <= min(vm, 3.6):
            raise ValueError('Recheck switched reference range')
    tau_us = TRIAL_TOP * TRIAL_BOTTOM / (TRIAL_TOP + TRIAL_BOTTOM) * 100e-9 * 1e6
    print(f'Switched VM divider: {reference(VM_NOMINAL):.3f} V nominal, '
          f'{tau_us:.0f} us RC time constant. Check fast rail collapse on fixture.')
    wheel = trip(MOTOR_V, high=True)
    print(f'Dual trial: {trip(VM_NOMINAL):.3f} A nominal per wheel, '
          f'{wheel:.3f} A sensitivity case. Input at {MIN_V} V: '
          f'{input_amps(wheel, efficiency=.85):.2f} A at 85%, '
          f'{input_amps(wheel):.2f} A at 80%')
    load = input_amps(wheel)
    if load > min(TRIAL_A, PACK_MAX_A):
        raise SystemExit('Trial exceeds the steady budget')
    print(f'GNB50002S5A: {PACK_MAX_A:g} A pack rating only. '
          'Peak current and installed charging unverified.')
    check_protection()
    check_midpoint()
    check_charger()
    check_balance()
    check_cell_permission()
    print(f'At 6.3 V and 80%: {input_amps(wheel, volts=6.3):.2f} A. '
          'Regulation, torque and transient peaks require measurement.')

    # LG MJ1 §§2.4, 5.3.5 and BQ25886 §7.5. This is a counterexample,
    # not a prediction of actual mismatch or an acceptable operating threshold.
    pack_high, cell_high = 8.241, 4.25
    delta = .30
    print(f'At {pack_high} V total with {delta:.2f} V cell difference, '
          f'the higher cell would be {(pack_high + delta) / 2:.4f} V '
          f'(MJ1 upper tolerance {cell_high:.2f} V).')
    print('2s1pmj1 charging: HOLD. No verified balancing or pack temperature control.')


if __name__ == '__main__':
    main()
