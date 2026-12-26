"""Offline E1 study. A successful run reproduces the holds, never authorizes power."""
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from check_schematic import export, require


def inventory(base, study):
    """Each alternative uses the original controller and charger exactly once."""
    groups = {key: {} for key in ('Shared', 'Charger', 'P09_pack', 'E1_study')}
    for tree in (base, study):
        for comp in tree.findall('components/comp'):
            ref = comp.get('ref')
            if ref.startswith('TP'):
                require(comp.find("property[@name='exclude_from_bom']") is not None, ref)
                continue
            sheet = comp.find('sheetpath').get('names')
            group = ('E1_study' if tree is study else 'P09_pack' if sheet.startswith('/11 ')
                     else 'Charger' if sheet.startswith('/12 ') else 'Shared')
            groups[group][ref] = tuple(comp.findtext(f"fields/field[@name='{k}']")
                                       for k in ('JLCPCB', 'MPN'))
    counts = [len(g) for g in groups.values()]
    # Bind the assumptions in the electrical screen to fitted values.
    values = {c.get('ref'): c.findtext('value') for c in study.findall('components/comp')}
    for value, refs in [('100', 'R101 R102 R103 R104 R107 R108'), ('10', 'R105'),
                        ('220n', 'C101 C102 C103'), ('100n', 'C107 C202'),
                        ('5m / 3 W', 'R106'), ('5k1', 'R109 R111'), ('1M', 'R110 R112'),
                        ('3k83', 'R205'), ('1k', 'R206'), ('680', 'R207 R209')]:
        for ref in refs.split():
            require(values.get(ref) == value, f'{ref} expected {value}')
    require(counts == [168, 34, 21, 43], f'Revisit placement comparison {counts}')
    types = [0, 0]
    with (HERE / 'comparison.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            code = row['JLCPCB']
            require('Standard' in row['Service'] and row['Assembly'] in
                    ('SMT Assembly', 'Wave Soldering'), code)
            quantities = []
            for key, group in groups.items():
                refs = row[key].split()
                for ref in refs:
                    require(group.pop(ref, None) == (code, row['MPN']), f'{key} {ref}')
                quantities.append(len(refs))
            for i, key in enumerate(('P09_qty', 'E1_qty')):
                demand = sum(quantities[:2]) + quantities[2 + i]
                require(demand == int(row[key]) <= int(row['Stock']), f'{key} {code}')
                types[i] += int(demand > 0)
    require(not any(groups.values()), 'Missing catalog rows')
    print(f'P0.9 vs E1 substitution: 223 vs 245 placements, {types} supplier code counts.')


def wiring(study):
    """Pin order per TI Table 5-1 and DYY Fig. 6-5. EP represented by pad 21."""
    expected = {
        'J101': 'B_PLUS B_MINUS', 'J102': '- TAP -',
        'U101': 'MID MID MID MID BOT SRP SRN WAKE DSG CHG B_MINUS SCL SDA ALERT_N '
                'VREG RSRC BAT TOP MID MID B_MINUS',
        'U201': '- - SDA NRST VREG B_MINUS SCL ALERT_N REQ_N GRANT SWDIO SWCLK - - - -',
        'U202': 'LED_IN P_MINUS B_MINUS REQ_N', 'U203': 'LED_OUT B_MINUS P_MINUS GRANT_N',
        'Q101': 'SH_LOW SH_LOW SH_LOW DSG_G DRAIN DRAIN DRAIN DRAIN',
        'Q102': 'P_MINUS P_MINUS P_MINUS CHG_G DRAIN DRAIN DRAIN DRAIN',
        'D101': 'BAT_D B_PLUS', 'D102': 'REG_D B_PLUS', 'SW201': 'B_PLUS B_PLUS KEY KEY',
    }
    for prefix, first, pairs in (
        ('R', 101, 'B_PLUS TOP,TAP MID,B_MINUS BOT,BAT_D BAT,REG_D RSRC,B_MINUS SH_LOW,'
                   'B_MINUS SRP,SH_LOW SRN,DSG DSG_G,DSG_G SH_LOW,CHG CHG_G,CHG_G P_MINUS'),
        ('C', 101, 'TOP MID,MID BOT,BOT B_MINUS,BAT B_MINUS,RSRC B_MINUS,VREG B_MINUS,SRP SRN'),
        ('R', 201, 'VREG NRST,VREG SDA,VREG SCL,VREG ALERT_N,KEY WAKE,WAKE B_MINUS,'
                   'REQ_5V LED_IN,VREG REQ_N,GRANT LED_OUT,GRANT B_MINUS'),
        ('C', 201, 'VREG B_MINUS,VREG B_MINUS,NRST B_MINUS'),
        ('TP', 101, 'TOP,MID,BOT,B_MINUS,DSG_G,CHG_G,P_MINUS,VREG'),
        ('TP', 201, 'GRANT_N,P_MINUS,VREG,B_MINUS,NRST,SWDIO,SWCLK,SDA,SCL,ALERT_N,WAKE,GRANT,REQ_5V,REQ_N'),
    ):
        for n, pair in enumerate(pairs.split(','), first):
            expected[f'{prefix}{n}'] = pair
    nodes = {}
    names = set()
    for net in study.findall('nets/net'):
        name = net.get('name').split('/')[-1]
        require(name not in names, f'Split net {name}')
        names.add(name)
        for node in net.findall('node'):
            key = node.get('ref'), node.get('pin')
            require(key not in nodes, f'Duplicate pin {key}')
            nodes[key] = '-' if name.startswith('unconnected-') else name
    total = len(nodes)
    for ref, signals in expected.items():
        for i, name in enumerate(signals.split()):
            pin = 'ABCD'[i] if ref == 'SW201' else str(i + 1)
            require(nodes.pop((ref, pin), None) == name, f'{ref}.{pin} expected {name}')
    require(not nodes, f'Unexpected pins {nodes}')
    print(f'Checked {total} pin connections including the isolated request and grant.')


def electrical():
    # One 100 ohm input resistor at each end. Ignore internal switch resistance
    # for the DC current ceiling. This does not bound capacitor discharge spikes.
    tol = .016
    limit = 4.2 / (200 * (1 - tol))
    require(limit < .050 and 100 * (1 + tol) * 220e-9 * 1.1 < 200e-6, 'Cell input RC')
    print(f'Single cell DC bleed ceiling {limit*1000:.2f} mA. No pulse or duty guarantee.')
    # Two 220 nF capacitors see a moving tap with both end nodes stiff.
    # TRM 6.16 average injection examples. No guaranteed minimum net discharge.
    for current in (2e-6, 2e-9):
        t = 440e-9 * .2 / current
        print(f'Open tap, illustrative {current*1e9:g} nA net: {t:g} s to shift 200 mV.')
    # R106, 1% and 50 ppm/K over an illustrative 75 K. TI 6.19.
    for mv, lo, hi, load in ((10, 8.83, 11.32, 1.024), (60, 57.42, 62.15, 8)):
        low, high = lo / (5 * 1.01375), hi / (5 * .98625)
        require(low > load, 'Trip overlaps nominal current')
        print(f'{mv} mV example: {low:.2f} to {high:.2f} A before delay and layout errors.')
    ratio = (1 + tol) / (1 - tol)
    wake = 6 / (1 + 3.83 * ratio), 8.4 / (1 + 3.83 / ratio)
    require(1.2 < wake[0] < wake[1] < 1.8, 'Review TS divider')
    print(f'Unloaded wake divider {wake[0]:.3f} to {wake[1]:.3f} V.')
    # TI 6.18 low-supply CHG corner. Example only, P_MINUS near B_MINUS.
    vgs = (6.6 - .4 - .010 * 10 - 1.75) * 1e6 / (1e6 + 5100)
    require(vgs < 4.5, 'Review CHG drive finding')
    print(f'HOLD: CHG drive example {vgs:.2f} V, below the 4.5 V resistance test point.')


def faults():
    """Counterexamples from TI SLUUCJ0A §§6.15–16, 10, 12.2.3. No MCU code."""
    # First-order sensitivity model only. Start at equal cell voltages.
    # Current is the effective NET average sink on MID, not a guaranteed
    # pulse rate. Clamp the rails, ignore leakage elsewhere and stop at trip.
    def readings(start_mv, current_na, ms):
        drift_mv = current_na * ms / 440  # nA * ms / nF
        return start_mv - drift_mv, start_mv + drift_mv

    def trips(pair):
        return min(pair) <= 3000, max(pair) >= 4200  # provisional UV and OV

    require(readings(3900, 2000, 0) == readings(3900, 0, 0), 'Tap initial condition')
    for sink, ms in ((2000, 44), (2, 44000)):
        pair = readings(3900, sink, ms)
        require(sum(pair) == 7800 and trips(pair) == (False, False), 'Tap still plausible')
        require(trips(readings(3900, sink, 1.5 * ms)) == (False, True), 'OV threshold')
        # A lower cell crossing UV need not create OV on its neighbor. UV
        # maps to DSG only. In series the DSG body diode can admit charge.
        low = readings(3200, sink, ms)
        require(trips(low) == trips(low[::-1]) == (True, False), 'UV only')
    require(trips(readings(3900, 0, 60000)) == (False, False), 'Leakage cancellation')
    print('HOLD: open midpoint can pass voltage checks. UV alone does not stop charging.')
    # Hypothesis: healthy autonomous FETs, both watchdog masks set, stuck
    # grant, no other faults. Model the longest documented bleed permission.
    # Last balance command and last healthy communication are at t=0.
    def stalled(t, last_rx=0):
        hwd = t - last_rx >= 1
        return not hwd, t < 20  # FET path eligible, bleed may still run

    require(stalled(.99) == (True, True), 'Watchdog timing')
    require(stalled(1) == stalled(19.99) == (False, True), 'Independent timers')
    require(stalled(20) == (False, False), 'Balance expiry')
    require(stalled(2, last_rx=2) == (True, True), 'Traffic clears HWD')
    print('HOLD: HWD alone neither guarantees immediate bleed stop nor latched shutdown.')
    # A frozen policy can keep polling. Valid traffic is not proof of fresh checks.
    require(all(stalled(k / 2, (k - 1) / 2)[0] for k in range(1, 51)), 'Polling case')
    print('HOLD: half-second polling can keep the watchdog satisfied during a stale grant.')


if __name__ == '__main__':
    trial = export(HERE / 'AMIR-BQ76907.kicad_sch')
    wiring(trial)
    inventory(export(HERE.parents[1] / 'AMIR-Prototype/AMIR-Prototype.kicad_sch'), trial)
    electrical()
    faults()
