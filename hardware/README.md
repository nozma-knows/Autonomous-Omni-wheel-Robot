# AMIR hardware

[Project home](../README.md) · [Inventory](bom.csv) · [Standalone A1 test](../docs/hardware.md#lidar-check)

**Start with [P1.0 in KiCad](kicad/AMIR-P1/AMIR-P1.kicad_pro), the [sheet guide](kicad/AMIR-P1/README.md), [review PDF](kicad/AMIR-P1/AMIR-P1.pdf), [actual placements](kicad/AMIR-P1/parts.csv), [simplified prototype architecture](controller-scope.md) and [JLCPCB shortlist](controller-candidates.csv).** The goal is one fully assembled board with stock parts, including every connector. Start with the [wheel and stop checks](controller-scope.md#stop-and-restart-behavior) on a separate fixture. Run `python3 -B hardware/check_power.py` for the candidate parts and load estimates.

**Rev A.3 is reference work. Fabrication is on hold.** Keep the design unpowered. Do not order boards, connect a battery or start layout. The schematic and supplier list are review materials. Passing offline checks does not establish electrical safety.

### Schematic review PDFs

[P0.9 motion, power, cell balancing and USB-C charging draft](kicad/AMIR-Prototype/AMIR-Prototype.pdf) · [KiCad and sheet guide](kicad/AMIR-Prototype/README.md)

[Rev A.2](kicad/reviews/AMIR-Rev-A2-review.pdf) · [Rev A.1](kicad/reviews/AMIR-Rev-A1-review.pdf) · [Rev A.0](kicad/reviews/AMIR-Rev-A-review.pdf)

The PDFs are review snapshots. Edit the native KiCad projects and regenerate the corresponding PDF when the schematic changes.

## Phase 7 controller and chassis

| Question | Where to look |
| --- | --- |
| What goes on each deck and how is it wired? | [Mechanical requirements](phase-7-requirements.md#physical-assembly) and [harness inventory](phase-7-requirements.md#harness-and-connector-inventory) |
| Which pack and charger should we use? | [BQ25886 and FUSB303B](battery-options.md#standalone-usb-c-charger-selection) on P1.0 sheet 10. [50E XH load and charging limits](battery-options.md#retail-2s-decision) and [SmallRig 4331 mount and inhibit](battery-options.md#smallrig-4331-fallback) remain unresolved. Purchase and charging on hold. [Earlier bare LiPo trial](battery-options.md#prototype-battery-choice) remains disabled. |
| What still needs measurement? | [Motion, sensors and interlocks](kicad/motion-review.md), [power](kicad/power-review.md), [verification checklist](phase-7-checks.csv) and [Rev A.3 engineering notes](kicad/rev-a3.md) |
| Where is the last reference schematic? | [KiCad 10 project](kicad/AMIR-Rev-A3/AMIR-Rev-A3.kicad_pro) and [schematic guide](kicad/README.md) |
| Which parts and signals belong to A.3? | [Rev A.3 population list](rev-a3-pcba.csv) and [pin assignments](rev-a1-pins.csv) |
| What changed from Rev A.0? | [Original engineering review](kicad/engineering-review.md), [component selection](rev-a-components.md) and [electrical estimates](rev-a-electrical.md) |

A.3 retains the A.1 MCU and Pi pin plan. Use the [A.3 probe map](rev-a3-probes.csv). Run `python3 -B hardware/kicad/check_rev_a3.py` from the repository root with KiCad 10 installed to check the A.3 reference.

## Separate bench prototype

The [GPIO wiring diagram](../docs/hardware.md#signal-paths) and [legacy software](../docs/bench.md) describe the original Raspberry Pi motor interface. **Never run the GPIO motor controller with either controller attached.** The UART assignments overlap BCM 5, 12 and 13. Keep 5 V encoder outputs off Pi GPIO.

The [LiDAR check](../docs/hardware.md#lidar-check) uses the USB adapter and leaves the drivetrain off. The [direct A1 interface](phase-7-requirements.md#direct-a1-interface) needs a verified crossover harness and independent spin control. Keep the A.3 enable link open.
