# P0.7 voltage protection study

**Do not adopt this trial.** Keep [P0.5](../../AMIR-Prototype/README.md#voltage-limits-and-motor-stops) unpowered. This study checks whether a catalog switch can replace the precision sensing circuit, then tests a same-part-count alternative that keeps the P0.5 backup. Neither clears the fault tests. No schematic or ordering file changes.

## Which limits matter?

- [Raspberry Pi 4B datasheet, Table 2 and power supply section](https://pip-assets.raspberrypi.com/categories/545-raspberry-pi-4-model-b/documents/RP-008341-DS-1-raspberry-pi-4-datasheet.pdf?disposition=inline#page=8) calls for a 5 V supply capable of 3 A. The 6 V figure is an absolute maximum. The [4.90–5.25 V project target](../../rev-a2.md#pi-and-scanner-power) includes a conservative design margin. I found no duration-dependent operating allowance for a spike at J8. Exceeding 5.25 V fails this screen. It does not predict damage.
- [TLV755P §§5.1 and 5.3](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) limits the shared U102 input and enable to 5.5 V in operation and 6 V absolute. The encoders also share the rail.
- [Slamtec A1M8 Figure 2-8](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677814844000&version=1#page=11) specifies 4.9–5.5 V at the scanner core and at most 50 mV ripple. The motor has a separate 5–9 V range. Keep the core limit. The simulation measures at the switch output. It gives no credit for filtering or cable drop during faults.

## Can one integrated switch handle each rail?

For each adjustable switch, choose an ideal divider that barely avoids tripping at the highest P0.5 normal voltage. Multiply that voltage by the ratio of maximum to minimum rising threshold. Even before delay or tolerance in the divider, every row exceeds both targets.

| Candidate | Published rising interval | Earliest achievable worst-case trip, Pi / A1 |
|---|---:|---:|
| [KTS1693EVB-TR pp. 4–5](https://www.kinet-ic.com/uploads/KTS1693-04d.pdf#page=4) | 1.162–1.238 V | 5.549 / 5.674 V |
| [TPS259814ARPWR](https://www.ti.com/lit/ds/symlink/tps25981.pdf) | 1.176–1.224 V | 5.421 / 5.544 V |
| [TPS259830LNRGER](https://www.ti.com/lit/ds/symlink/tps25983.pdf) | 1.10–1.25 V | 5.918 / 6.052 V |
| [TPS25940ARVCR](https://www.ti.com/lit/ds/symlink/tps25940.pdf) | 0.97–1.01 V | 5.423 / 5.546 V |

The KTS1693's 100 ns turn-off figure at 2 V/µs and 100 Ω cannot compensate for a late threshold. Even an idealized ±1% regulator with no switch or cable drop and no ripple gives at least 5.326 V at the latest trip when designed to supply 4.90 V minimum. [FPF2895UCX](https://www.onsemi.com/pdf/datasheet/fpf2895-d.pdf) offers 150 ns maximum under its specified test but the lowest selectable setting rises at 5.90–6.00 V. [TPS259823](https://www.ti.com/lit/ds/symlink/tps25982.pdf) starts at 7.39 V for its 7.6 V option. These are electrical exclusions. No sourcing recommendation for rejected devices.

[TI TPS62916](https://www.ti.com/lit/ds/symlink/tps62916.pdf) and [TPSM63606RDLR module](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) integrate conversion. Their regulation accuracy describes a functioning converter. Neither datasheet provided a guaranteed protected output maximum with a shorted high-side switch. A replacement needs evidence covering that fault to resolve it by itself.

## Same board connections, five placement changes

[TI TLV1822DGKR Table 4-2, §§5.7–5.8 and 7.4](https://www.ti.com/lit/ds/symlink/tlv1822.pdf) gives the same dual comparator pin assignment and open-drain outputs. The [TPS259481A](https://www.ti.com/lit/ds/symlink/tps25948.pdf) EN divider provides the pull-up. Keep independent raw-supply OVLO dividers per Figure 7-6. The [P0.6 experiment](../p06-power/README.md) instead used those pins for primary cutoff.

| Reference | Proposed for simulation | JLCPCB |
|---|---|---|
| U1102 | TLV1822DGKR, VSSOP-8 | [C22450636](https://jlcpcb.com/partdetail/C22450636) |
| R805 | 0603WAF750JT5E, 75 Ω | [C4275](https://jlcpcb.com/partdetail/C4275) |
| R1102 and R1104 | TD03G3301BT, 3.30 kΩ, 0.1%, 25 ppm/K | [C666978](https://jlcpcb.com/partdetail/C666978) |
| R1105 | RT0603BRD0747KL, 47 kΩ, 0.1%, 25 ppm/K | [C326725](https://jlcpcb.com/partdetail/C326725) |

The [December 25 listing snapshot](stock.csv) covers all 62 placements on sheets 08, 09 and 11 with these substitutions, matched to the P0.5 KiCad netlist. All 26 codes showed sufficient listed stock for one set and SMT assembly with Standard PCBA. U1102 showed 37 units and the two eFuses shared a listing of 40. P0.5's [TLV1702AIDGKR](https://jlcpcb.com/partdetail/C2870937) and [Q1 alternative](https://jlcpcb.com/partdetail/C130036) both showed zero. Stock fluctuates. Board-wide demand, attrition, footprints and a production quote remain unverified.

**Startup caveat.** TLV1822 outputs float during power-on reset for up to 200 µs after crossing 2.4 V. In P0.5 this releases the primary inhibit. Verify sequencing, residual rail charge and the input clamps on rapid power loss before any substitution. TI §7.4.1.2 limits upper-clamp current to 1 mA. The pin assignment alone cannot qualify the part.

## Simulation results

| Assumed fault | Pi output | A1 output |
|---|---:|---:|
| 1 mV/µs, 20 µs EN, light load | 5.24945 V | 5.38176 V |
| 1 mV/µs, 21 µs EN, light load | 5.25045 V | 5.38276 V |
| 5 mV/µs, 20 µs EN, 100 Ω | 5.329 V | 5.462 V |
| 5 mV/µs, 30 µs EN, light load | 5.381 V | 5.513 V |
| 8.4 V stuck switch, 35/17.5 µF | 5.617 V | 5.715 V |
| 8.4 V stuck switch, 23/10 µF | 5.654 V | 5.751 V |

The first two rows illustrate sensitivity to 1 µs of extra delay. Shown digits describe the simulation only. On the faster ramps and shorts the coarse backup can operate first. A sustained 8.4 V pass-through would place the nominal OVLO pins at 1.875 V and 1.844 V, above TI's recommended 1.5 V. The modeled first opening occurs before that point. Later operation remains unknown.

Run from the repository root with [TI SNOM763](https://www.ti.com/lit/zip/SNOM763) stored separately. Omit the argument to run just the inventory and DC checks.

```sh
python3 -B hardware/kicad/reviews/p07-power/screen.py --ti /path/to/SNOM763.zip
```

[Script](screen.py) · [Circuit](trial.cir) · [Recorded output](results.txt). The script checks for known failures. A successful run means the study reproduced. The TI model stays outside Git.

- DC estimates use [P0.5 assumptions](../../../check_power.py), ±4 mV reference error, ±4 mV comparator offset and ±1.2 nA bias. TI's table uses a 12 V supply and mid-supply common mode. Confirm actual errors at 6.6–8.4 V and 5 V common mode. The Pi low estimate is only 4.9058 V after assumed losses.
- The TLV1821 macro represents one channel with a fixed delay. Each run starts with settled supplies and waits 250 µs. The late static corner is injected via the ideal reference. The independent backup uses opposing resistor tolerances, 100 nA leakage and a 1.23 V rising threshold.
- Switches are idealized at 12.2 mΩ with assumed EN delays and 1 µs OVLO delay. The 100 Ω loads use 23/22 µF for Pi/A1. Light load is 1 MΩ and 10 µF for ramps. Short cases use a 10 ns input step through 50 mΩ and 4.7 µH, with raw/protected capacitance as listed. The short represents an injected failure, not a prediction of its likelihood.
- No physical measurements, current limiting, saturation, recovery, loop stability or thermal validation. Avoid injecting faults into a Pi, scanner or battery.

**Next decision.** Keep normal regulation, startup and load transients separate from catastrophic switch failure in the acceptance plan. Retain both voltage targets. If protection through a shorted regulator remains mandatory, prioritize an independently protected supply with documented fault behavior or qualify it on an isolated dummy-load fixture. Further divider tuning on this circuit cannot meet both targets in the simulated short.
