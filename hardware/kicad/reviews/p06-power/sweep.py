"""Run from the repository with --ti pointing to TI's SBOM859C archive."""
import argparse
import csv
import os
from math import ceil
from pathlib import Path
import re
import runpy
import sys
import tempfile
import zipfile

from margins import limits, pins

HERE = Path(__file__).resolve().parent
spice = runpy.run_path(str(HERE.parent / 'p04-power' / 'run.py'))


def exercise(run):
    write = csv.writer(sys.stdout, lineterminator='\n').writerow
    write(['rail', 'case', 'mV/us', 'switch_us', 'pF_each', 'ohm', 'raw_trip', 'opened', 'peak', 'at_ov', 'available_us'])
    for rail, cout in [('Pi', '23u'), ('A1', '22u')]:
        top, start, high, _, trip, limit = limits(rail == 'Pi')
        late = ceil(trip[1] * 1e6) / 1e6
        # Comparator model adds 0.4 mV to IN+ and sinks 5 nA per input.
        # Shift the inverting input to match the late static trip corner.
        offset = (late - 5e-9*top)/(1+top/75000) - 5 + .0004 + 5e-6
        for case, slope, delay, cap, load in [
            ('typical', 1, 1, 10, 100), ('late', .2, 1, 10, 100),
            ('late', 1, 1, 10, 100), ('late', 5, 1, 10, 100),
            ('late', 5, 1, 10, 5), ('light', 5, 1, 30, 1e6),
            ('delay', 5, 2, 30, 1e6), ('steep', 10, 1, 30, 1e6),
            ('slow_switch', 5, 4, 30, 1e6), ('steeper', 50, 1, 30, 1e6)
        ]:
            r = spice['simulate'](run, str(HERE / 'fast'), top=top, start=start, slope=slope*1e3,
                                  vos=0 if case == 'typical' else offset, cap=f'{cap}p',
                                  load=load, cout=cout if load < 1e6 else '10u',
                                  delay=f'{delay}u')
            if not (.5 < r['low'] < 1.07 and 1.23 < r['high'] < 1.5
                    and start < r['inhibited'] < r['opened'] and r['peak'] > start):
                raise ValueError(r)
            if case in ('late', 'typical', 'light', 'delay') and r['peak'] >= limit:
                raise ValueError('Recheck trial', r)
            if (case == 'steeper' or (case == 'slow_switch' and rail == 'Pi')) and r['peak'] <= limit:
                raise ValueError('Recheck fast ramp counterexample')
            write([rail, case, slope, delay, cap, load, r['inhibited'], r['opened'], r['peak'], r['at_ov'], ''])
        stuck(run, write, rail, top, start, offset, limit, late, high)
        phases(run, rail, top, start)


def stuck(run, write, rail, top, nominal, offset, limit, late, high):
    """Upper switch shorts to the input, bypassing the buck controller."""
    high = round(high, 5)
    # vin, raw uF, load uF, initial V, added uF, ESR mOhm, Ron mOhm, switch us
    cases = [(vin, raw, out, nominal, 0, 0, 12.2, 1)
             for vin in (6.6, 8.4) for raw, out in ((45, 22), (23, 10))]
    cases += [(8.4, 35, 17.5, nominal, bulk, esr, ron, delay)
              for bulk, esr, ron, delay in [
                  (0, 0, 12.2, 1), (140, 1, 12.2, 1), (140, 1, 8, 2),
                  (800, 12, 8, 2), (800, 12, 8, 4)]]
    cases.append((8.4, 35, 17.5, high, 0, 0, 12.2, 1))
    for vin, raw, out, start, bulk, esr, ron, delay in cases:
        template = (HERE / 'fast.cir').read_text()
        fault = template.replace('Vsys sys 0 7.4', f'Vsys sys 0 {vin}')
        network = f"""Vsw sw 0 PWL(0 {{start}} 5u {{start}} 5.01u {vin})
Rpath sw coil 50m
Lout coil raw 4.7u
Craw raw 0 {raw}u"""
        if bulk:
            network += f"\nRbulk out bank {esr}m\nCbulk bank 0 {bulk}u"
        fault = re.sub('^Vraw .*$', network, fault, flags=re.M)
        fault = fault.replace('ron=0.0122', f'ron={ron}m')
        # Only the first opening matters. Give the larger banks longer to charge.
        stop = 18 if not bulk else 28 if bulk == 800 else 23
        fault = re.sub(r'^\.tran .*$', f'.options method=gear\n.tran 10n {stop}u 0 10n', fault, flags=re.M)
        if not bulk:
            fault = fault.replace('.end', f""".meas tran detect when v(raw)={late} rise=1
.meas tran ceiling when v(out)={limit} rise=1
.end""")
        Path('short.cir').write_text(fault)
        r = spice['simulate'](run, str(Path.cwd() / 'short'), top=top,
                              start=start, vos=offset, load=1e6, cout=f'{out}u',
                              cap='30p', delay=f'{delay}u')
        if not start < r['inhibited'] < r['opened'] or r['peak'] <= start:
            raise ValueError(r)
        if not bulk and start == nominal and r['peak'] <= limit:
            raise ValueError('Recheck stuck-switch counterexample', r)
        if rail == 'Pi' and not bulk and r['at_ov'] < limit:
            raise ValueError('Review time to reach the OVLO threshold', r)
        label = f'stuck_{vin}V_{start:g}V_{raw}u_{out}u_{bulk}u_{esr}m_{ron}m'
        write([rail, label, '', delay, 30, 1e6, r['inhibited'], r['opened'], r['peak'], r['at_ov'],
               '' if bulk else round((r['ceiling']-r['detect'])*1e6, 4)])


def phases(run, rail, top, start):
    # Use voltage checkpoints at both EN and OVLO, not the ideal transient
    # switch. TI's retry and slew-control state machine is not in this model.
    header = (HERE / 'fast.cir').read_text().split('* First opening')[0]
    header = header.replace('top=3300', f'top={top}').replace(
        '0 {start} 5u {start} {5u+(5.9-start)/slope} 5.9',
        f'0 0 50u {start} 320u {start} 340u 5.8 480u 5.8 500u {start} '
        f'700u {start} 710u 5.8 1040u 5.8 1060u {start}')
    header = header.replace('Vref ref 0 5', 'Vref ref 0 PWL(0 0 200u 5 740u 5 840u 0 930u 0 1030u 5)')
    header = header.replace('Vpg pg_bad 0 0', 'Vpg pg_bad 0 PWL(0 1 109u 1 110u 0 1200u 0)')
    seq = [('pg_held', 90, False), ('ref_rising', 150, False), ('ready', 280, True),
           ('fault', 400, False), ('recovered', 650, True), ('loss', 900, False),
           ('fault_powerup', 1035, False), ('restored', 1190, True)]
    measures = ''.join(f'.meas tran {node}{t} find v({node}) at={t}u\n'
                       for _, t, _ in seq for node in ('en', 'ov'))
    Path('test.cir').write_text(header + '.tran 50n 1200u 0 50n\n' + measures + '.end\n')
    log = run()
    if re.search('error:|aborted|failed!', log, re.I):
        raise RuntimeError(log[-1100:])

    def at(node, t):
        return float(re.search(fr'\b{node}{t}\s*=\s*([-+.\deE]+)', log)[1])
    for name, t, allow in seq:
        en, ov = at('en', t), at('ov', t)
        if not (en > 1.23 and ov < 1.07 if allow else en < 1.07 or ov > 1.23):
            raise ValueError(rail, name, en, ov)
        print(f'# {rail} {name} {t} us EN={en:.4f} OVLO={ov:.4f} allow={allow}')

    # Model a shorted comparator output, with FB reporting good despite
    # excessive raw voltage. A safety counterexample, not a passing response.
    header = header.replace('Xcmp sense threshold sys 0 sink TLV1701', 'Rshort sink 0 1')
    Path('test.cir').write_text(header + '.tran 50n 420u 0 50n\n'
                                '.meas tran en400 find v(en) at=400u\n'
                                '.meas tran ov400 find v(ov) at=400u\n.end\n')
    log = run()
    if not (at('en', 400) > 1.23 and at('ov', 400) < 1.07):
        raise ValueError('Recheck missing independent veto')
    print(f'# {rail} stuck sink with PG released at 5.8 V: UNPROTECTED')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ti', type=Path, required=True)
    args = parser.parse_args()
    pins()
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(args.ti) as archive:
            Path(tmp, 'tlv1701.lib').write_bytes(archive.read('tlv1701.lib'))
        os.chdir(tmp)
        exercise(spice['simulator']())
