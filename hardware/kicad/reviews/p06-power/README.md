# Faster Pi and scanner cutoff · P0.6 experiment

**Reject this change for layout.** The [P0.5 schematic](../../AMIR-Prototype/README.md#voltage-limits-and-motor-stops) remains the unpowered baseline. The proposed change improves gradual faults, loses the independent coarse cutoff and misses a shorted regulator switch. No component substitutions are approved.

## What fails

The most useful test starts with a charged 8.4 V pack equivalent, a nominal output and a light load. Force the high-side switch on through the existing 4.7 µH inductor. With 35 µF before the eFuse and 17.5 µF after it, the Pi output reaches **5.279 V by the time the eFuse sees the shutdown request**. Even an instantaneous switch at that point would miss 5.25 V.

| Simulated peak just after the switch | Pi, target ≤5.25 V | A1, target ≤5.50 V |
|---|---:|---:|
| [P0.5](../p04-power/results.txt) at 5 mV/µs, 100 Ω, assumed 20 µs EN delay | 5.346 V | 5.531 V |
| Trial at 5 mV/µs, 100 Ω, 1 µs OVLO delay | 5.237 V | 5.437 V |
| Trial at 5 mV/µs, light load, 2 µs | 5.245 V | 5.445 V |
| Same with 4 µs | 5.255 V | 5.455 V |
| Stuck on, 8.4 V, 35/17.5 µF, 1 µs | 5.352 V | 5.579 V |
| Stuck on, 8.4 V, 23/10 µF, 1 µs | 5.400 V | 5.637 V |

The late trip cases include comparator delay separately. The switch delays are trial inputs. TI lists **typical** 1 µs from OVLO crossing to the output starting to fall, with no guaranteed maximum. The model opens the entire path at once. The [TLV1702](https://www.ti.com/lit/ds/symlink/tlv1702.pdf) 560 ns typical release figure uses 100 mV overdrive. Actual small-signal delay, capacitance and load can change the results.

**What to look for next.** In the 23/10 µF case only 0.380 µs on the Pi and 0.822 µs on the A1 separate the raw late trip from the output reaching its limit. Those are combined sensing and disconnect budgets for this circuit and this fault. A replacement must be evaluated with its own threshold spread, on-resistance, delay and installed capacitance. Prefer a single stock protected converter or switch with documented maximum output excursion or bounded response. A faster switch alone leaves the Pi comparator delay. Keep the present limits until there is evidence for a different transient rating.

**Extra capacitance.** With 35/17.5 µF and nominal start, adding an idealized 140 µF, 1 mΩ branch after the switch helps at 12.2 mΩ switch resistance and 1 µs delay. At 8 mΩ and 2 µs it gives 5.289 V and 5.503 V. Even an 800 µF, 12 mΩ branch gives 5.263 V on the Pi at 8 mΩ and 4 µs. These are sensitivities, including an assumed lower switch resistance. The larger bank exceeds [TPS56837 Table 7-2](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=19) and needs loop and inrush work. Do not add either bank on this evidence.

## Trial wiring only

[TPS259481AYWPR Table 5-1 and §§6.3, 6.5–6.7, 7.3.2](https://www.ti.com/lit/ds/symlink/tps25948.pdf) allow OVLO to act as an active-low enable. The [simulation](fast.cir) reuses U802/U902, U1101 and U1102. This bias network is an experiment, not a vendor reference design.

- Swap U1102 inputs per channel. Pins 3 and 5 sense the divided raw rails, pins 2 and 6 take TRIP_REF. Outputs 1 and 7 sink in normal operation and release on overvoltage. A disconnected output requests shutdown.
- Feed each OVLO from REF5 through 10 kΩ with 3.60 kΩ to ground. Add 1.65 kΩ to its comparator output. This avoids scaling OVLO above its 1.5 V recommended maximum when the raw rail reaches battery voltage with REF5 healthy.
- Feed each EN from REF5 through 10 kΩ with 3.30 kΩ to ground. Connect the corresponding buck PG open drain to EN. Never add an external pull-up in this trial. [TPS56837 §6.3.10](https://www.ti.com/lit/ds/symlink/tps56837.pdf) checks feedback with deglitch delay. PG can float with VIN absent. A broken feedback network can hide a high raw voltage. With PG released and the comparator output shorted low, both control pins allow power at 5.8 V. P0.5 has a separate coarse raw-voltage divider. This experiment loses it.
- The [ADR4550B](https://www.analog.com/media/en/technical-documentation/data-sheets/adr4520_4525_4530_4533_4540_4550.pdf) now biases four dividers. Check loading, ground shifts and startup. The slow REF5 sweep checks order only. EN has 3.8 mV startup margin assuming 1 µA PG leakage. The lowest normal OVLO is only 6 mV above 0.5 V. The assumed 0–0.9 V sink range needs verification at small overdrive. During reference loss OVLO can leave the recommended range. Rapid collapse or a high reference fault remains unqualified.
- Normal startup and OVLO recovery differ. TI describes fast recovery without the usual dVdt ramp, about 85 µs typical. The simulation tests control levels only during recovery. It does not verify inrush, cycling or shutdown timing on loss of power.

| Changes relative to P0.5 | MPN | JLCPCB |
|---|---|---|
| R805, 75 Ω | 0603WAF750JT5E | [C4275](https://jlcpcb.com/partdetail/C4275) |
| R1102, R809, R909, 3.30 kΩ | TD03G3301BT | [C666978](https://jlcpcb.com/partdetail/C666978) |
| R808, R908, R810, R910, 10 kΩ | PTFR0603Q10K0N9 | [C51822132](https://jlcpcb.com/partdetail/C51822132) |
| R811, R911, 3.60 kΩ | TD03G3601BT | [C666983](https://jlcpcb.com/partdetail/C666983) |
| R812, R912, 1.65 kΩ. Remove R913 | RT0603BRD071K65L | [C705743](https://jlcpcb.com/partdetail/C705743) |

Net change would be one resistor, zero additional ICs. The listed 0603 candidates showed stock and SMT assembly on 2026-12-24. See the [existing catalog](../../../controller-candidates.csv) for unchanged parts. Assembly and quantity for a complete order are unverified.

## Reproduction

From the repository root, use the existing KiCad macOS ngspice library or ngspice on PATH and a local copy of [TI SBOM859C](https://www.ti.com/lit/zip/SBOM859). The TI model is excluded from the repository.

```sh
python3 -B hardware/kicad/reviews/p06-power/margins.py
python3 -B hardware/kicad/reviews/p06-power/sweep.py --ti /path/to/SBOM859.zip
```

[Static screen](margins.py) uses the [P0.5 load and tolerance assumptions](../../../check_power.py). The Pi nominal drops to 5.1045 V. The calculated load minimum is 4.9058 V, the upper normal raw value is 5.2035 V and the trip interval is 5.2093–5.2308 V. This leaves only 5.8 mV each for additional drop or normal ripple. A1 stays at 5.208 V nominal with a 5.3960–5.4308 V trip interval.

[Recorded output](results.txt) includes 20 ramps, 20 shorted-switch cases, 16 sequencing checkpoints and two stuck outputs. The runner checks expected failures too. A zero exit status means the study reproduced. It does not qualify the circuit.

- Ramps use the TI TLV1701 single-channel typical model as a proxy for each half of U1102. The late cases shift its threshold to the calculated upper corner. The 100 Ω and 5 Ω runs use 23 µF for logic and 22 µF for the scanner. Light load is 1 MΩ with 10 µF in the ramp tests.
- Stuck cases encode supply V, start V, raw µF, protected µF, extra µF, extra ESR in mΩ and switch mΩ in that order. An ideal 10 ns transition forces the inductor input high through 50 mΩ. This is a fault example with no buck control. It excludes saturation, PCB inductance, protection current limiting, battery dynamics and real loads.
- The raw voltages at OVLO assertion and opening are followed by protected peak, protected voltage at assertion and time from the late static threshold to the output limit where sampled. Each trial stops after the first opening. Keep the battery, Pi and scanner disconnected. Any later validation belongs on an isolated, current-limited dummy-load fixture.
