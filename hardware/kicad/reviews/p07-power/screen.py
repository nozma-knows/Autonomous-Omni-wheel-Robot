"""Screen P0.7 without editing the P0.5 board. Optional TI SNOM763 archive."""
import argparse
import csv
import os
from pathlib import Path
import runpy
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
TIGHT, PRECISION, STANDARD = .0008, .0025, .016  # initial tolerance + 60 K drift
RAILS = [('Pi', 75, 75000, 34800, 10000, 5.25), ('A1', 1800, 47000, 75000, 21100, 5.50)]


def check_snapshot():
    """Validate this trial inventory separately from the P0.5 parts catalog."""
    with (HERE / 'stock.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    parts = {}
    for row in rows:
        refs = row['References'].split()
        if (len(refs) != int(row['Qty']) or len(refs) > int(row['Listed_stock'])
                or row['Assembly'] != 'SMT' or 'Standard' not in row['Service']):
            raise ValueError(row)
        for ref in refs:
            if ref in parts:
                raise ValueError(ref)
            parts[ref] = row['JLCPCB']
    trial = {'U1102': 'C22450636', 'R805': 'C4275', 'R1102': 'C666978',
             'R1104': 'C666978', 'R1105': 'C326725'}
    if len(parts) != 62 or any(parts.get(ref) != code for ref, code in trial.items()):
        raise ValueError('Recheck trial parts')


def window(rail, trim, bottom, ovtop, ovbot, limit):
    pi = rail == 'Pi'
    fb = TIGHT if pi else PRECISION
    raw, trip = [], []
    for s in (-1, 1):
        top = 75000*(1+s*fb) + trim*(1+s*STANDARD)
        raw.append((.6+s*.009)*(1+top/(10000*(1-s*fb))) + s*.015)
        # Both noninverting inputs share R1101. Use the same reference budget
        # as P0.5 and the new comparator's 12 V table as a sensitivity case.
        ref_error = .004 + .004 + 2*1.2e-9*1016
        sense = 3300*(1+s*PRECISION)
        low = bottom*(1-s*(TIGHT if pi else PRECISION))
        trip.append((5+s*ref_error)*(1+sense/low) + s*1.2e-9*sense)
    load = raw[0] - (.100 if pi else .020 + .6*.145)
    if not (4.9 < load and raw[1] < trip[0] < trip[1] < limit):
        raise ValueError(rail, load, raw, trip)
    if not pi and raw[0] - .020 - .4*.100 < 5:
        raise ValueError('A1 motor undervoltage')
    print(f'{rail} load min {load:.6f}, raw max {raw[1]:.6f}, trip {trip[0]:.6f}–{trip[1]:.6f} V')
    print(f'  At 5 mV/us: {(limit-trip[1])*200:.3f} us from late trip to raw ceiling.')
    print(f'  At 8.4 V raw: OVLO {8.4*ovbot/(ovtop+ovbot):.3f} V nominal (recommended max 1.5 V).')
    return trip[1]


def integrated():
    # P0.5 upper operating values including ripple. Ideal resistors, zero delay.
    for name, early, late in [('KTS1693', 1.162, 1.238), ('TPS25981', 1.176, 1.224),
                              ('TPS25983', 1.10, 1.25), ('TPS25940', .97, 1.01)]:
        pi, a1 = (v*late/early for v in (5.2081, 5.3261))
        if pi <= 5.25 or a1 <= 5.50:
            raise ValueError(f'Revisit {name}')
        print(f'{name} optimistic late trip with fixed dividers: Pi {pi:.4f}, A1 {a1:.4f} V')
    # Hypothetical ±1% converter. Ignore interconnect, switch, ripple
    # and resistor error to find a lower bound for a Pi supply setpoint.
    print(f'Pi with ±1% converter and KTS1693: {4.90*1.01/.99*1.238/1.162:.4f} V late minimum')


def ramps(archive, trials):
    spice = runpy.run_path(str(HERE.parent / 'p04-power' / 'run.py'))
    with zipfile.ZipFile(archive) as z:
        Path('tlv1821.lib').write_bytes(z.read('tlv1821.lib'))
    run = spice['simulator']()
    print('rail,case,mV_per_us,EN_us,ohm,raw_at_EN_V,raw_at_open_V,peak_V,within_target')
    for (rail, trim, bottom, ovtop, ovbot, limit), late in trials:
        start = round(.6*(1+(75000+trim)/10000), 5)
        # The macro adds 0.5 mV internally. Shift its ideal reference to
        # reproduce the upper input-referred threshold. Bias here is 150 fA.
        ref = late/(1+3300/bottom) - .0005
        # Late backup: high top, low bottom, 100 nA sink at OVLO.
        ovtop *= 1 + PRECISION
        trim_ov = 1100 if rail == 'A1' else 0
        ovbot = (ovbot-trim_ov)*(1-PRECISION) + trim_ov*(1-STANDARD)
        for mode, slope, delay, load in [
            ('late', .2, 20, 100), ('late', 1, 20, 100), ('late', 5, 20, 100),
            ('light', 1, 20, 1e6), ('slower', 1, 21, 1e6),
            ('light', 5, 20, 1e6), ('slower', 5, 30, 1e6),
            ('steep', 50, 20, 1e6), ('backup', 1, 20, 1e6),
        ]:
            r = spice['simulate'](run, str(HERE / 'trial'), start=start, lower=bottom,
                                  ovtop=ovtop, ovbot=ovbot, ref=ref, slope=1000*slope,
                                  dly=f'{delay}u', primary=int(mode != 'backup'), load=load,
                                  cout='10u' if load == 1e6 else ('23u' if rail == 'Pi' else '22u'))
            if not (r['idle'] > 1.23 and late < r['en_v'] < r['opened']
                    and start < r['peak'] <= r['opened']+.002):
                raise ValueError(rail, mode, r)
            ok = r['peak'] <= limit
            if mode in ('steep', 'backup') and ok:
                raise ValueError('Recheck counterexample', rail, mode)
            if mode == 'slower' and rail == 'Pi' and ok:
                raise ValueError('Review slow switch margin')
            if mode == 'late' and slope == 5 and ok != (rail == 'A1'):
                raise ValueError('Recheck 5 mV/us case', rail)
            print(rail, mode, slope, delay, load, r['en_v'], r['opened'], r['peak'], ok, sep=',')

        # Match P0.6 forced high-side short, light load, measured to first opening.
        deck = (HERE / 'trial.cir').read_text()
        source = next(line for line in deck.splitlines() if line.startswith('Vraw '))
        tran = next(line for line in deck.splitlines() if line.startswith('.tran '))
        for raw, out in [(35, 17.5), (23, 10)]:
            fault = deck.replace('Vsys sys 0 7.4', 'Vsys sys 0 8.4')
            fault = fault.replace(source, f"""Vsw sw 0 PWL(0 {{start}} 250u {{start}} 250.01u 8.4)
Rpath sw coil 50m
Lout coil raw 4.7u
Craw raw 0 {raw}u""")
            fault = fault.replace(tran, f""".options method=gear
.tran 10n 263u 0 10n
.meas tran at_limit find v(raw) when v(out)={limit} rise=1 td=250u
.meas tran backup_at_limit find v(ov) when v(out)={limit} rise=1 td=250u""")
            Path('short.cir').write_text(fault)
            r = spice['simulate'](run, str(Path.cwd() / 'short'), start=start, lower=bottom,
                                  ovtop=ovtop, ovbot=ovbot, ref=ref, load=1e6, cout=f'{out}u')
            if not (r['idle'] > 1.23 and r['peak'] > limit and r['backup_at_limit'] < 1.23
                    and r['at_limit'] < r['opened'] and r['en_v'] < r['opened']):
                raise ValueError('Recheck stuck switch', r)
            print(rail, f'stuck_{raw}u_{out}u', '', 20, 1e6, r['en_v'], r['opened'],
                  r['peak'], False, sep=',')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ti', type=Path, help='local SNOM763.zip for ngspice')
    args = parser.parse_args()
    check_snapshot()
    integrated()
    trials = [(row, window(*row)) for row in RAILS]
    if args.ti:
        path = args.ti.resolve()
        with tempfile.TemporaryDirectory() as temp:
            os.chdir(temp)
            ramps(path, trials)
