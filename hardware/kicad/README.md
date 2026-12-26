# AMIR controller schematics

The prototype uses `Motion.kicad_sym` and Rev A uses `AMIR.kicad_sym`. Each has a local `sym-lib-table`. Keep both files beside the sheets. The local `PWR_FLAG` comes from the [KiCad power library](https://gitlab.com/kicad/libraries/kicad-symbols) under the [KiCad libraries license](https://www.kicad.org/libraries/license/). This lets the same electrical checks run with an empty global symbol table.

## P1.0 · Current single-supply prototype

[Open in KiCad](AMIR-P1/AMIR-P1.kicad_pro) · [Sheet guide and holds](AMIR-P1/README.md) · [Review PDF](AMIR-P1/AMIR-P1.pdf) · [Parts](AMIR-P1/parts.csv)

Run `python3 -B hardware/kicad/check_p1.py` from the repository root. Battery and charging paths remain isolated. Keep all external contacts open. No power, layout or fabrication.

## P0.9 · Earlier controller prototype

[Project and sheet guide](AMIR-Prototype/README.md) · [Open in KiCad](AMIR-Prototype/AMIR-Prototype.kicad_pro) · [Review PDF](AMIR-Prototype/AMIR-Prototype.pdf)

This separate draft covers motion, feedback, drive inhibit, the Pi 4B, direct RPLIDAR A1 and three regulated supplies. Sheets 11 and 12 add battery protection, passive balancing and USB-C charging. Balance and charge remain disabled. Their positive paths remain open. WH_EN, SAFE_OK, SCAN_OK and SPIN_OK are held low pending the external interlocks. Keep it unpowered. Run `python3 -B hardware/kicad/check_prototype.py` from the repository root.

## Rev A.3 · simplified power draft

Open the [KiCad 10 project](AMIR-Rev-A3/AMIR-Rev-A3.kicad_pro) and [review the power changes](rev-a3.md). See the [architecture review](reviews/power-architecture/README.md) for module alternatives, voltage margins and the optional motion-only assembly. Use the [A.3 population](../rev-a3-pcba.csv) and [probe map](../rev-a3-probes.csv). Run `python3 -B hardware/kicad/check_rev_a3.py` from the repository root. Charging stays disabled. Hold layout, purchasing and power-up.

## Rev A.2 · preliminary placement P1

Use the [separate layout project](AMIR-Rev-A2-Layout/README.md) for the 136 × 96 mm fit study. It contains the assigned schematic, an unrouted PCB and a footprint review list. The original schematic below remains the electrical baseline. The study carries open USB-C clearance errors and all A.2 engineering holds.

## Rev A.2 · development controller

Open [AMIR-Rev-A2.kicad_pro](AMIR-Rev-A2/AMIR-Rev-A2.kicad_pro) in KiCad 10. Start with [the bring-up guide](rev-a2.md), [sheet 09](AMIR-Rev-A2/development.kicad_sch), [probe map](../rev-a2-probes.csv) and [assembly snapshot](../rev-a2-pcba.csv). A.2 reuses the [A.1 MCU and Pi pins](../rev-a1-pins.csv). Run `python3 -B hardware/kicad/check_rev_a2.py` from the repository root.

**Hold layout, ordering and power-up.** J901–J905 ship open. R803 and R814 stay unpopulated. J301 needs a qualified external brake load. J906 is the controller end of a custom cable. See the [open checks](../phase-7-checks.csv).

## Rev A.1 · previous engineering draft

Open [AMIR-Rev-A1.kicad_pro](AMIR-Rev-A1/AMIR-Rev-A1.kicad_pro) in KiCad 10. See the [design changes, simulation and bench gates](rev-a1.md), [pin plan](../rev-a1-pins.csv) and [population list](../rev-a1-pcba.csv). Run `python3 hardware/kicad/check_rev_a1.py` from the repository root.

**Hold layout, ordering and powered use.** Leave R803 unpopulated. The direct A1 interface is inhibited. J301 requires a qualified external load on a separate test fixture. The measurements in the [verification record](../phase-7-checks.csv) remain open.

## Rev A.0 · archived baseline

See the [Rev A.0 engineering review](engineering-review.md) for the required changes, design alternatives and validation sequence.

**Engineering draft. Hold fabrication, charging and powered tests.** Open [AMIR-Rev-A.kicad_pro](AMIR-Rev-A/AMIR-Rev-A.kicad_pro) in KiCad 10, then start Schematic Editor. Double-click a sheet on the [overview](AMIR-Rev-A/AMIR-Rev-A.kicad_sch) to enter it. Keep the [project symbols](AMIR-Rev-A/AMIR.kicad_sym) and [library table](AMIR-Rev-A/sym-lib-table) alongside the sheets. Edit the native files directly.

Global labels carry signals between sheets. Plain labels connect within a sheet. All supplies share a ground reference. Sheet numbers form the first digit of the reference designators. Test points are bare board pads.

| Sheet | Review focus |
| --- | --- |
| [01 Battery](AMIR-Rev-A/battery.kicad_sch) | J101 expects a protected, externally fused 2S pack. J102 switches operating loads. J103 interrupts only propulsion. U103 monitors the cutoff return separately from converter power good. |
| [02 USB-C](AMIR-Rev-A/charging.kicad_sch) | Check sink detection, protected input, boost stage, NTC and independent temperature window. Input and charge enables remain inhibited by design. |
| [03 Supplies](AMIR-Rev-A/supplies.kicad_sch) | U301 feeds V5 through L301. U302 feeds VM through L302. Power flags mark the two post-inductor supplies because ERC treats inductors as passive. J301 is for a guarded bench load only. |
| [04 Controller](AMIR-Rev-A/controller.kicad_sch) | STM32F411RET6, reset supervisor, SWD pads, VCAP, boot and startup biases. PB3 requires SWO disabled before enabling U505. |
| [05 Wheels](AMIR-Rev-A/wheels.kicad_sch) | Four DRV8243H bridges, current taps and 5 V quadrature inputs through U505. Confirm every connector against the actual harness. |
| [06 Pi and sensors](AMIR-Rev-A/interfaces.kicad_sch) | Underside J601, UART3, UART5, disabled A1 buffer, optional IMU. Never connect parallel Pi USB-C power. |
| [07 Interlocks](AMIR-Rev-A/safety.kicad_sch) | U703–U705 combine twelve conditions. U706 requires a fresh arm edge after clear. Verify Q702 and every fault path with the bridges unloaded. |

## Decisions and open work

- **Charging** — U205 EN has a pull-down. U206 nCE has a pull-up to REGN. CC_3A and TEMP_OK are observation points. Finish independent pack detection, pass-path health, master-off sensing, qualified attach, power sequencing and fault recovery before enabling either stage. Verify actual bias rise and loss with a simulator. STAT alone cannot drive a reliable green completion lamp. Obtain supplier confirmation of balancing, BMS, charge limits and cell NTC.
- **Drive inhibit** — Q702 inverts latch Q with an open drain. BR_3V3 supplies the pull-up independently of MCU power. The [DRV8243H recommended logic range](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf) ends at 5.5 V. Keep the 6 V motor bus off this input. Verify the transistor sink at minimum gate voltage, motor-side bias ramp, residual bus energy and cutoff delay. A separate PC5 wake pulse is still required.
- **Interfaces** — Both U601 enables are tied high. The A1 ends at labeled test pads pending its revision, cable order, supply returns, logic levels and spin circuit. Review Pi UART backfeed and ADC injection when one supply falls. Verify motor and encoder pin order, levels and polarity. The legacy Pi GPIO motor software conflicts with this wiring.
- **Assembly** — No footprints or PCB layout have been released. Independently check custom pin maps, thermal pads, connector orientation, passive ratings, power loops, protection, thermal limits and mechanical fit. The draft has 257 candidate placements across 73 supplier codes plus 43 test pads. The [budget](../rev-a-pcba.csv) estimates 275 placements across 76 codes. Differences include an extra adjustable supervisor, changed bias networks and deferred interface and charge circuitry. Reconcile quantities, footprints and stock after review.

See the [electrical calculations](../rev-a-electrical.md), [signal assignments](../rev-a-pins.csv) and [hardware checks](../phase-7-checks.csv).

## Offline verification

From the repository root, with Python 3 and KiCad 10 installed, run

```sh
python3 hardware/check_rev_a.py
python3 hardware/kicad/check_schematic.py
```

The second command finds kicad-cli on PATH or in the standard macOS app bundle. Set KICAD_CLI for other locations. It runs ERC and inspects an exported XML netlist for the planned pins, supplier identifiers, supplies, wheel channels, drive interlocks and review holds. The checks cannot validate electrical limits, physical pinouts or timing.

To export a fresh PDF on macOS, run

```sh
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli sch export pdf \
  -o /tmp/AMIR-Rev-A-review.pdf hardware/kicad/AMIR-Rev-A/AMIR-Rev-A.kicad_sch
```
