# AMIR A.2 · placement study P1

[Open in KiCad 10](AMIR-Rev-A2-Layout.kicad_pro) · [PCB](AMIR-Rev-A2-Layout.kicad_pcb) · [Assigned schematic](AMIR-Rev-A2-Layout.kicad_sch) · [Placement directory](placement.csv)

**Unrouted fit study. Hold fabrication, assembly and power-up.** The assigned schematic is a separate copy of [Rev A.2](../AMIR-Rev-A2/AMIR-Rev-A2.kicad_sch). Use the schematic in this folder when updating this PCB. Keep J901–J905 open and R803 and R814 unpopulated. Follow the [original engineering holds](../rev-a2.md), including pack qualification, charger inhibition, the external brake load and A1 harness checks.

## Inspect the board

Open PCB Editor from this project. Toggle the ratsnest off to inspect placement and use the 3D Viewer to inspect both sides. For library updates and 3D export, use the standard KiCad 10 footprint and 3D model packages. Keep the project tables, [local footprints](AMIR_Study.pretty) and [body envelopes](envelopes) together.

- Front is up in the top view. J101, master, cutoff, brake and the A1 harness face the front area. J501–J508 pair motor and encoder connections at each wheel. The logic and motor converters sit on the left, the scanner converter on the right.
- The MCU and IMU are near the middle. J601 mounts underneath. The five service headers are accessible from the top. J201 faces the rear, with SWD and UART near the rear right.
- The directory uses footprint anchors from the upper left in mm, X right and Y down. Angles use KiCad conventions. A connector anchor may be pad 1 or another library datum. This review snapshot includes 397 fitted components, 2 DNP positions, 118 bare 1 mm probe pads and 4 mounting holes. Use the [probe directory](../../rev-a2-probes.csv) for signal names. Reference and value text is hidden for this study. Finish silk labels and check actual probe access before release.

## Mechanical assumptions

P1 tries a four-layer, 1.6 mm board with 136 × 96 mm outline and 3 mm corner radii. This gives the wheel cables and service headers room for a first fit check. The old 65 × 84 mm placeholder does not constrain this study. The KiCad upper left is (80, 55) and the center is (148, 103) mm.

| Feature | What to verify with an unpowered mock-up |
| --- | --- |
| Pi 4 | Four 2.7 mm M2.5 holes use X = 39 and 97, Y = 23.5 and 72.5 mm. J601 pin 1 is (43.87, 24.77), pin 2 is (43.87, 22.23). Check the 58 × 49 pattern and underside orientation against the actual Pi. |
| Stack height | The generic socket cannot establish the required separation. Check a tall socket or riser, matching standoffs, header engagement, solder tails, USB and Ethernet shells, cooling, Wi-Fi antenna, connector latches and space for tools within the nominal 40 mm bay. Check edge support under connector insertion forces. |
| Cables | Centered on the [160 × 180 deck](../../phase-7-requirements.md), the board leaves 12 mm at each side and 42 mm front and rear. The nearest slot edge is 49 mm from center, only 1 mm beyond the PCB. Check the actual plug and bend paths. The rear USB-C plug needs a clear approach. |
| Shelf | With the same axes the board extends 13 mm past each side of the 110 mm shelf. Post centers at (±45, ±60) are 12 mm beyond the board ends. Check hardware diameters, shelf removal, scanner cable and battery placement in the full assembly. |

Import the STEP at board center. It omits the Pi, mated plugs, leads, jumper caps and fasteners. Eight local STEP models approximate package bodies with blocks. Other library shapes can differ from the purchased parts. Print the fit plot at 100% with scaling disabled and measure 136 mm across the outline before cutting.

## Footprint review before routing

All 43 electrical footprint types are provisional. The [assembly snapshot](../../rev-a2-pcba.csv) specifies the intended parts. Match actual manufacturer drawings, pin 1, mask, paste, thermal pads, tolerances and assembly capability before release.

| References | Basis and remaining work |
| --- | --- |
| J201 | [GCT USB4105 drawing](https://gct.co/files/drawings/usb4105.pdf), top mount, edge 3.675 mm from anchor. The four outer ground pad numbers A1, A12, B1 and B12 report **0.1944 mm** copper to locating hole clearance against **0.25 mm**. Keep the drawing's hole and land dimensions. Confirm the process with the fabricator or change the connector before routing. |
| J101 | Local version of KiCad's AMASS XT30PW-M horizontal footprint. The positive mark at X = 31.5 mm is pad 1 PACK_IN, negative at X = 36.5 is pad 2 GND. Stock library numbering is reversed relative to this schematic. Verify the keyed mate and continuity. Preserve the local version. See the [KiCad library license](https://www.kicad.org/libraries/license/). |
| J102, J103, J301, J801, J601, J906 | Phoenix MKDS proxy for WJ500V blocks, generic Pi socket and PH7 controller end for the custom scanner cable. Check wire entry, pitch, drill, tail dimensions, orientation, pin order and cable reach. |
| U301, U302, U901, U501–U504 | TI [RPA0010A](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=32) and [RXY0014A](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf#page=72). Review compound lands, current paths, exposed copper, thermal vias and stencil apertures. |
| U205, U604, U304 | TI [RPW0010A](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=73) and [YWP0012A](https://www.ti.com/lit/ds/symlink/tps25948.pdf#page=65). Check inner lands, mask registration and escape routing. |
| U201, U203, U706, U808, U601, U603, U905 | [DQA](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf#page=29), [RWB](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=36), [DCT and DCU](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf#page=20). Verify the exact drawing revision, pin order and pitch for each order code. |
| Q101, Q102, Q301, L201 | [Q5B](https://www.ti.com/lit/ds/symlink/csd17576q5b.pdf#page=9) and [Q3](https://www.ti.com/lit/ds/symlink/csd17308q3.pdf#page=10) use a segmented common drain. Rework the stencil and review the thermal path. L201 uses a provisional 5.7 × 5.4 mm body pending its supplier drawing. |

The [local rule](AMIR-Rev-A2-Layout.kicad_dru) permits 0.15 mm pad spacing only between pads of the same U101, Q301 or U602. Confirm this with the chosen stack-up and process. No hole clearance override is applied. Refine the automatically grouped passives and test pads around decoupling loops, switching nodes, sense returns and IMU isolation. Size copper and via arrays from measured currents and thermal limits.

## Repeat the review

Run from the repository root with KiCad 10. Set KICAD_CLI for the Python check if the CLI is outside PATH or the standard macOS install. The export commands assume kicad-cli is on PATH.

```sh
python3 -B hardware/kicad/check_layout.py
P=AMIR-Rev-A2-Layout
board="hardware/kicad/$P/$P.kicad_pcb"
kicad-cli pcb export step --no-dnp --user-origin 148x103mm -o AMIR-A2-placement.step "$board"
kicad-cli pcb export pdf --mode-single --scale 1 --black-and-white --no-property-popups \
  -l F.Silkscreen,F.Cu,Edge.Cuts,Dwgs.User -o AMIR-A2-fit.pdf "$board"
```

The placement check compares the exported netlists, runs ERC and the A.2 checks, checks fitted poses against the CSV and runs DRC with schematic parity. It reports unrouted connections and the known J201 clearance findings without treating them as placement regressions. A successful check does **not** clear the fabrication hold.
