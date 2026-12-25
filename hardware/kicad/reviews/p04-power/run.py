"""Run the P0.4 sensitivity studies offline using KiCad/macOS or ngspice."""
import argparse
import csv
import ctypes as ct
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
KICAD = Path('/Applications/KiCad/KiCad.app/Contents')


def simulator():
    if shutil.which('ngspice'):
        def batch():
            result = subprocess.run(['ngspice', '-b', 'test.cir'], capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(result.stderr + result.stdout[-500:])
            return result.stdout + result.stderr
        Path('.spiceinit').write_text('set ngbehavior=ps\n')
        return batch

    lib = ct.CDLL(str(KICAD / 'Frameworks/libngspice.0.dylib'))
    lines = []

    @ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
    def output(msg, *_):
        lines.append(msg.decode(errors='replace'))
        return 0

    @ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)
    def on_exit(status, *_):
        lines.append(f'Error: ngspice exit {status}')
        return 0

    if lib.ngSpice_Init(output, None, on_exit, None, None, None, None):
        raise RuntimeError('ngspice initialization failed')
    for cm in sorted((KICAD / 'PlugIns/sim/ngspice').glob('*.cm')):
        lib.ngSpice_Command(f'codemodel {cm}'.encode())
    lib.ngSpice_Command(b'set ngbehavior=ps')

    def shared(callbacks=(output, on_exit)):  # retain both native callbacks
        lines.clear()
        for cmd in (b'source test.cir', b'run', b'destroy all', b'remcirc'):
            if lib.ngSpice_Command(cmd):
                raise RuntimeError('\n'.join(lines[-20:]))
        return '\n'.join(lines)
    return shared


def simulate(run, deck, compact=False, **params):
    circuit = (HERE / (deck + '.cir')).read_text()
    if compact:
        original = 'R810 raw ov 75k\nR811 ov a 10k\nR812 a b 10k\nR813 b 0 {trim}'
        replacement = ('R810 raw ov 34.8k\nR811 ov 0 10k' if params['trim'] == 1500
                       else 'R910 raw ov 75k\nR911 ov b 20k\nR913 b 0 1100')
        if original not in circuit:
            raise ValueError('Review backup network')
        circuit = circuit.replace(original, replacement)
    for key, value in params.items():
        circuit, count = re.subn(r'\b' + key + r'=\S+', f'{key}={value}', circuit)
        if count != 1:
            raise ValueError(key)
    Path('test.cir').write_text(circuit)
    log = run()
    names = re.findall(r'^\.meas \w+ (\w+)', circuit, re.M)
    values = {}
    for key in names:
        m = re.search(r'\b' + key + r'\s*=\s*([-+.\deE]+)', log)
        if not m or re.search('error:|aborted|failed!', log, re.I):
            raise RuntimeError(f'{deck} {params}\n{log[-1100:]}')
        values[key] = float(m[1])
    return values


def bank_values(count):
    if count == '82u':  # generic 82 uF at -20%, retained series resistor
        return dict(cbank='65.6u', rbank=.06065+.030)
    if not count:  # effectively open
        return dict(cbank='1p', rbank=1e9)
    return dict(cbank=f'{800*count}u', rbank=.06065+.012/count)


def motor(run, write):
    write(['bank', 'local_uF', 'event', 'peak_V'])
    for count in (0, '82u', 1, 2, 3):
        for local in (22, 44, 88.2):
            bank = dict(local=f'{local}u', **bank_values(count))
            for lm, emf in [(50, 0), (200, 0), (1000, 0), (1000, -4.5), (1000, 4.5)]:
                result = simulate(run, 'coast', lm=f'{lm}u', emf=emf, **bank)
                if abs(result['tail']) > .001:
                    raise ValueError('Winding current has not decayed')
                write([count, local, f'coast_{lm}uH_{emf}V', result['peak']])
            if count in (0, '82u'):
                continue  # current-source extrapolation far outside operating range
            for amps, width in [(2.836, 400), (4.6, 400), (4.6, 1000)]:
                peak = simulate(run, 'pulse', amps=amps, width=f'{width}u', **bank)['peak']
                write([count, local, f'pulse_{amps}A_{width}us', peak])
                if count == 3 and local == 44 and amps == 4.6:
                    if (peak < 7.2) != (width == 400):
                        raise ValueError('Check pulse calibration')
    write(['bank', 'gain_dB_10kHz', 'phase_deg_10kHz'])
    for count in (0, '82u', 1, 2, 3):
        ac = simulate(run, 'filter', **bank_values(count))
        write([count, ac['gain'], round(math.degrees(ac['phase']), 3)])


def protection(run, write):
    write(['rail', 'divider', 'case', 'mV_per_us', 'delay_us', 'load_ohm',
           'raw_at_EN_V', 'raw_at_open_V', 'output_peak_V'])
    for rail, upper, trim, start, cout, target in (
            ('Pi', 3480, 1500, 5.109, '23u', 5.2460),
            ('A1', 6200, 1100, 5.208, '22u', 5.4308)):
        for compact in (False, True):
            for case, slope, delay, load in [
                    ('typ', 1, 17, 100), ('late', .2, 20, 100), ('late', 1, 20, 100),
                    ('late', 5, 20, 100), ('late', 1, 20, 5), ('late', 1, 5, 100),
                    ('backup_only', 1, 17, 100)]:
                # Shift ideal reference to reproduce check_power.py's late static trip.
                # TI macro uses +0.4 mV internal offset and 5 nA pin currents.
                ratio = 1 + upper/75000
                ref = ((target-5e-9*upper)/ratio - .0004 + 5e-6 if case == 'late' else 5)
                r = simulate(run, 'cutoff', compact, upper=upper, trim=trim, start=start,
                             cout=cout, ref=ref, slope=1000*slope, dly=f'{delay}u',
                             load=load, primary=int(case != 'backup_only'))
                if not start < r['en_v'] < r['opened'] or not start < r['peak'] <= r['opened']+.001:
                    raise ValueError(r)
                if case == 'late' and abs(r['en_v'] - target - slope*.00046) > .0005:
                    raise ValueError('Review comparator model offset or delay')
                write([rail, 'compact' if compact else 'P0.4', case, slope, delay, load,
                       r['en_v'], r['opened'], r['peak']])
    write(['rail', 'divider', 'early_backup_V', 'late_backup_V'])
    for name, trim in [('Pi', 1500), ('A1', 1100)]:
        for compact in (False, True):
            results = []
            for s, threshold in [(-1, 1.18), (1, 1.23)]:
                pi_short = compact and name == 'Pi'
                top = (34800 if pi_short else 75000)*(1+s*.0025)
                bottom = (10000 if pi_short else 20000)*(1-s*.0025)
                if not pi_short:
                    bottom += trim*(1-s*.016)
                results.append(round(threshold*(1+top/bottom)+s*1e-7*top, 6))
            if results[0] <= (5.2082 if name == 'Pi' else 5.3261):
                raise ValueError('Backup overlaps normal range')
            write([name, 'compact' if compact else 'P0.4', *results])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ti', type=Path, help='local TI SBOM859C zip for cutoff tests')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        if args.ti:
            with zipfile.ZipFile(args.ti) as archive:
                Path(tmp, 'tlv1701.lib').write_bytes(archive.read('tlv1701.lib'))
        os.chdir(tmp)
        run = simulator()
        write = csv.writer(sys.stdout, lineterminator='\n').writerow
        motor(run, write)
        if args.ti:
            protection(run, write)
        else:
            print('Motor only. Supply --ti to test cutoff.', file=sys.stderr)
