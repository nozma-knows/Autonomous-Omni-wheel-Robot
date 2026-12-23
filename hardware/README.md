# AMIR hardware

[Project home](../README.md) · [Inventory](bom.csv) · [Standalone A1 test](../docs/hardware.md#lidar-check)

**Rev A.2 is an engineering prototype. Fabrication is on hold.** Keep the design unpowered. Do not order boards, connect a battery or start layout. The schematic and supplier list are review materials. Passing offline checks does not establish electrical safety.

### Schematic review PDFs

[Rev A.2 · current draft](kicad/reviews/AMIR-Rev-A2-review.pdf) · [Rev A.1](kicad/reviews/AMIR-Rev-A1-review.pdf) · [Rev A.0](kicad/reviews/AMIR-Rev-A-review.pdf)

The PDFs are review snapshots. Edit the native KiCad projects and regenerate the corresponding PDF when the schematic changes.

## Phase 7 controller and chassis

| Question | Where to look |
| --- | --- |
| What goes on each deck and how is it wired? | [Mechanical requirements](phase-7-requirements.md#physical-assembly) and [harness inventory](phase-7-requirements.md#harness-and-connector-inventory) |
| What still needs measurement? | [Verification checklist](phase-7-checks.csv) and [Rev A.2 engineering notes](kicad/rev-a2.md) |
| Which schematic should I open? | [KiCad 10 project](kicad/AMIR-Rev-A2/AMIR-Rev-A2.kicad_pro) and [schematic guide](kicad/README.md) |
| Which parts and signals belong to this revision? | [Rev A.2 population list](rev-a2-pcba.csv) and [pin assignments](rev-a1-pins.csv) |
| What changed from Rev A.0? | [Original engineering review](kicad/engineering-review.md), [component selection](rev-a-components.md) and [electrical estimates](rev-a-electrical.md) |

The earlier A.0 and A.1 projects remain available for comparison. A.2 shares the A.1 MCU and Pi pin plan. Use the [A.2 probe map](rev-a2-probes.csv) and A.2 population table. Run `python3 hardware/kicad/check_rev_a2.py` from the repository root with KiCad 10 installed to check the current draft.

## Separate bench prototype

The [GPIO wiring diagram](../docs/hardware.md#signal-paths) and [legacy software](../docs/bench.md) describe the original Raspberry Pi motor interface. **Never run the GPIO motor controller with the Rev A board attached.** The UART assignments overlap BCM 5, 12 and 13. Keep 5 V encoder outputs off Pi GPIO.

The [LiDAR check](../docs/hardware.md#lidar-check) uses the USB adapter and leaves the drivetrain off. The [direct A1 interface](phase-7-requirements.md#direct-a1-interface) needs a verified crossover harness and ships with its enable link open.
