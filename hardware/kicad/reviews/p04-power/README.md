# P0.4 power simulation review

[Design](../../AMIR-Prototype/README.md) · [Recorded results](results.txt) · [Runner](run.py)

**Decision.** Keep both precision shutdown channels. The [P0.5 follow-up](../p05-power/README.md) implements the three-resistor reduction below. Leave bulk storage undecided until we know the returned current. Keep the [existing power and fabrication holds](../../AMIR-Prototype/README.md#voltage-limits-and-motor-stops). These simulations cover selected faults in an already powered circuit. There are no hardware measurements.

## Overvoltage cutoff

The [cutoff model](cutoff.cir) drives the raw rail with a rising ramp from its nominal voltage, after the common reference and 7.4 V supply settle. The table shows peak voltage immediately after the eFuse at 100 Ω. The project limits are 5.25 V and 5.50 V. Voltages close to the limits are sensitive to model assumptions.

| Rising fault | Pi | Scanner |
|---|---:|---:|
| Typical comparator, 1 mV/µs, 17 µs EN delay | 5.249 V | 5.430 V |
| Late trip, 0.2 mV/µs, 20 µs EN delay | 5.249 V | 5.434 V |
| Late trip, 1 mV/µs, 20 µs EN delay | 5.266 V | 5.450 V |
| Late trip, 5 mV/µs, 20 µs EN delay | 5.346 V | 5.531 V |
| Backup alone, 1 mV/µs, original dividers | 5.521 V | 5.602 V |

Even a 5 Ω load gives 5.253 V on the Pi in the 1 mV/µs late case. Removing the reference and comparator would lose the earlier trip. Adjusting R1102 alone cannot keep the current ~28 mV threshold spread, clear the 5.208 V high normal estimate and reserve 20 mV for a 20 µs delay below 5.25 V. Only 42 mV is available. **First seek a faster cutoff with a documented maximum delay.** Simply routing the comparator to OVLO would require changes to polarity, bias, recovery and the independent backup.

- TI lists the [SBOM859C family model](https://www.ti.com/lit/zip/SBOM859) on the [TLV1702 page](https://www.ti.com/product/TLV1702). The archive uses the TLV1701 single-channel subcircuit. The late cases shift an ideal reference to reproduce the [calculated](../../../check_power.py) high static trips of 5.2460 and 5.4308 V, including the macro's typical offset and bias. This approximates combined tolerances. It does not model a physical ADR4550 drifting by that amount.
- U802/U902 use ideal delayed switches with 12.2 mΩ on resistance. [TPS25948 §§6.6–6.7, 7.3.2](https://www.ti.com/lit/ds/symlink/tps25948.pdf#page=11) list typical timings under specific loads. The 1 µs OVLO response and 5, 17 or 20 µs EN delays are test assumptions. No maximum is inferred. EN trips at 1.1 V with assumed 10 pF pin loading. OVLO uses the late 1.23 V threshold with nominal resistors in transients. Backup-only disables EN's effect. Output capacitances are 23 µF and 22 µF. External equipment, scanner bead network, current limiting, retry, ground offsets, supply loss and reference startup are excluded.
- Ramp rates are sensitivities. Actual fault slew and post-trip voltage must be checked using isolated dummy loads. No fault injection with a Pi or A1 attached.

### Fewer resistors without losing the backup

Use TI Figure 7-6. Keep R808/R809 and R908/R909, the precision channels, bypass and all other protection. This proposal reduces 182 placements to 179 with the same 20 ICs. The recorded P0.4 cases preserve the pre-change baseline. The compact cases match P0.5.

| Branch | Proposed connections | Calculated backup trip, original → proposed |
|---|---|---|
| Pi | LG_RAW → 34.8 kΩ → LG_OV → 10 kΩ → GND. Replace R810, retain R811 and reconnect it directly to ground. Delete R812/R813. | 5.264–5.554 → 5.262–5.535 V |
| A1 | LS_RAW → 75 kΩ → LS_OV → 20 kΩ → 1.1 kΩ → GND. Keep R910/R913 and replace R911/R912 with one part. | 5.343–5.635 → 5.343–5.635 V |

Opposing errors use 0.1% plus 25 ppm/K over 60 K for precision resistors, 1% plus 100 ppm/K for the trim, ±100 nA leakage and 1.18–1.23 V OVLO. The Pi divider draws about 114 µA instead of 53 µA. Both compact networks gave the same primary peaks to 1 mV. Neither backup meets the peak target alone. Recheck pin voltage range and recovery in faults.

JLCPCB listed all five divider parts for Standard SMT, 0603, on 2026-12-24. Recheck stock at quote. The new parts are Yageo [AT0603BRD0734K8L, C855814](https://jlcpcb.com/partdetail/C855814) and [RT0603BRD0720KL, C723637](https://jlcpcb.com/partdetail/C723637). The retained parts are [PTFR0603B10K0P9, C328421](https://jlcpcb.com/partdetail/C328421), [RT0603BRD0775KL, C723587](https://jlcpcb.com/partdetail/C723587) and [0603WAF1101T5E, C22764](https://jlcpcb.com/partdetail/C22764). Full-board supply remains open, especially the [comparator](https://jlcpcb.com/partdetail/C2870937) with eight listed.

## Motor supply

[Coast](coast.cir) and [forced pulses](pulse.cir) answer different questions. The first calculates the decay of current already in the windings. The second imposes a net current independent of motor behavior. Both start at 6.0312 V and assume no converter sinking. Maxima below cover 22, 44 and 88.2 µF effective local capacitance.

| Extra storage | Highest coast | 2.836 A × 400 µs | 4.6 A × 400 µs | 4.6 A × 1 ms |
|---|---:|---:|---:|---:|
| None | 12.60 V | — | — | — |
| Generic 82 µF | 8.35 V | — | — | — |
| 1 × 1000 µF | 6.40 V | 7.60 V | 8.58 V | 11.93 V |
| 2 × 1000 µF | 6.38 V | 6.91 V | 7.46 V | 9.16 V |
| 3 × 1000 µF | 6.37 V | 6.68 V | 7.08 V | 8.22 V |

Values above the 7.2 V design target flag cases to investigate. Large excursions are mathematical extrapolations beyond the intended operating range. Real devices may conduct or fail first. Dashes indicate skipped forced pulses. The earlier 7.09 V comparison omitted local capacitance.

- **Coast.** Four synchronized [DRV8411A](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=12) channels release to 00 at an assumed 0.709 A each. Identical windings in parallel have a combined L/4 and R/4. Per wheel use 2.2 Ω and 50, 200 or 1000 µH at zero back EMF. Also try ±4.5 V at 1000 µH to cover both current polarities relative to rotation. Positive EMF opposes the initial current. Two generic body diodes are lumped into one equivalent. L1001 starts at 2.836 A with one last 2 µs high interval at 8.4 V, then freewheels. These are illustrative values, not measured FIT0450 parameters or a switching model. No PWM sequence, sustained mechanical regeneration, repeated stops, active braking, trace inductance or heating is simulated.
- **Pulse.** 2.836 A is four times the current sensitivity estimate, not a sustained return current specification. 4.6 A is the inherited hypothetical stress test. Neither establishes the pulse width. Bank capacitance is −20%, ESR 12 mΩ per 1000 µF can or assumed 30 mΩ for 82 µF, plus 50.65 mΩ R1008 and 10 mΩ wiring. Keep R1009. Local ceramics are ideal.
- **Converter.** The [AC sweep](filter.cir) covers the passive 4.7 µH filter, 88.3 kΩ/10 kΩ feedback and 100 pF feedforward network at 44 µF local, 15 mΩ assumed DCR and 3 Ω load. The switch-node to FB gain at 10 kHz changes from −6.1 dB without bulk to −30.8 dB with one can and −32.1 dB with three. This is not loop gain or phase margin. Even one can exceeds the standard [TPS56837 Table 7-2](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=19) range. TI allows larger capacitance with compensation tuning. [SLVME12](https://www.ti.com/lit/zip/SLVME12) is encrypted for PSpice and could not run in ngspice. Stability, cold start, dropout, reverse conduction and load steps remain unverified.

**Next decision.** Keep ramp-to-coast and hardware coast on fault. Measure VM at the bridges and returned current during shutdown, normal stops and repeated stops in both directions on an isolated fixture or staged prototype. One can is the first reduction worth evaluating if pulses are short. Require ≤7.2 V including spikes and stable regulator behavior before adopting it. Do not size a sustained energy clamp from the forced pulse alone.

## Repeat the study

Run from this directory. The motor tests use KiCad's bundled ngspice on macOS or a standalone ngspice with XSPICE. For the cutoff cases supply the [TI comparator archive](https://www.ti.com/lit/zip/SBOM859) locally. No model is redistributed. The runner uses temporary files and does not contact the network.

```sh
python3 -B run.py
python3 -B run.py --ti /path/to/SBOM859.zip > /tmp/p04-results.txt
diff -u results.txt /tmp/p04-results.txt
```

Recorded with ngspice 45.2 on macOS and TI's 2023 TLV1701 v2.0 library. Results are successive comma-separated tables. Different solver versions can vary slightly. Model values are a snapshot, so recheck them after schematic edits.
