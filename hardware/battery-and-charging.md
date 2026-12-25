# AMIR Rev A.3 battery and charging specification

**Archived Rev A.3 proposal. The custom battery plan is retired.** See the [current retail options](controller-scope.md#power-and-usb-c). Purchasing, layout and powered use remain on hold. The stock pack has bare leads. No custom part number, approved drawing or measured charge cycle exists yet. Keep **R803 and R814 unpopulated** and **J901–J905 open**. The battery input can still be live with the master off.

[Supplier request](battery-supplier-request.md) · [Schematic guide](kicad/rev-a3.md) · [Verification log](phase-7-checks.csv)

## Historical pack proposal

Specify a factory-built derivative of the [Tenergy 31005-06](https://power.tenergy.com/tenergy-li-ion-batterypacks-31005-06/). The values below apply to this design request. Confirm the delivered assembly against a signed drawing and pack specification.

| Item | Requirement |
| --- | --- |
| Cells | Flat 2S2P rechargeable Li-ion, four matched LG MJ1 18650 cells, 7.2 V nominal, 7 Ah nameplate, 50.4 Wh nominal. Obtain minimum capacity and test conditions. Expect less usable energy with the reduced charge voltage and early drive cutoff. |
| Protection | Factory protection for each series group against overcharge and overdischarge, plus overcurrent and short-circuit protection. One protected two-wire port for both directions. Require documented balancing under the actual charge profile. No external cell taps. |
| Discharge | At least 10 A continuous through the complete assembly at intended operating temperatures. Obtain pulse limits versus duration, duty cycle and temperature, impedance and protective trip/recovery curves. The base listing's 22 ± 5 A cutoff is a fault threshold. |
| Temperature | Factory-bonded, electrically insulated [SEMITEC 103AT-2](https://www.semitec-global.com/products/thermistor_at/), 10 kΩ ±1% at 25 °C, B25/85 3435 K ±1%, independent two-wire pair. Require placement drawing and resistance table. Review any substitute before accepting it. |
| Packaging | Removable, insulated and strain relieved. Base body 73 × 70 × 20 mm, 194 g. Orient 70 mm across the chassis, 73 mm fore–aft. Reserve 85 × 90 × 25 mm underneath for the installation. Confirm maximum wrapped size including protection, tray clearance, lead exit, bend radius, retention and wheel/ground clearance on a mock-up. |

**Deciding condition for this pack.** The charger sees total voltage only. At the low regulation corner, 8.159 V divided equally gives 4.0795 V per group at the charger before wiring losses. Individual groups can differ. A balancer that wakes only near 4.2 V per group might never operate. Require written evidence of balance onset, current and effectiveness through repeated partial charges, including the taper and termination below. Reject an incompatible pack and seek a compatible factory assembly. Changing VSET requires a new review. The 8.4 V option can reach 8.442 V.

## Harness and switches

| Interface | Assignment and acceptance |
| --- | --- |
| J101, Amass XT30PW-M30.G.Y | **1 PACK_IN positive, 2 GND negative** in the AMIR schematic. Factory fit a recessed female cable mate, subject to drawing approval. Prefer flexible 16 AWG copper where rated for the current, termination and insulation temperature. Confirm actual lengths on the installed tray. |
| Positive fuse | Fit close to the pack, upstream of the removable power connection. Candidate [Littelfuse 0297010.WXNV](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/automotive-fuses/blade-fuses-shunt/mini/297/0297010-wxnv) 10 A MINI, 32 V DC with [FHMS201 holder](https://www.littelfuse.com/assetdocs/fuse-holder-brochure2022?assetguid=b04f3712-6b2d-4c40-a36a-e051935607f2#page=11). Qualify the 14 AWG pigtail transitions, ambient derating, time-current curve, inrush, interrupt rating against pack fault current and protection of the smallest wire. |
| J202, JST PH 2 mm | PHR-2 cable housing to B2B-PH-K-S(LF)(SN). **1 TS, 2 board GND**. Both sensor leads float relative to pack power before connection. No pack voltage or fixed substitute resistor. |
| J801, robot side | **1 USB_3V3, 2 KEY_RETURN**. Series dry contacts close only with the pack fully seated and master off. Use an isolated break-before-make master auxiliary. No battery voltage on this loop. Prove it opens before power contacts separate. |
| J102 / J103 | J102 disconnects BAT_BUS from SYS_IN for charging. J103 independently disconnects SYS_IN from MOT_IN. Verify DC switching ratings. Unplug USB and disconnect the pack for service. |

**Polarity inspection is mandatory.** The [A.2 placement study](kicad/AMIR-Rev-A2-Layout/README.md) reverses stock KiCad XT30 pad numbering. Match the molded +/− marks to mating-face drawings and the actual board nets. Check continuity on the unpowered board and loose harness before assembly. Verify finished pack polarity with a voltmeter before mating. Never use continuity mode across a live pack.

## USB-C charge profile

Use the onboard [TI BQ25886RGER](https://www.ti.com/lit/ds/symlink/bq25886.pdf) with the robot switched off. The Pi and MCU need no power. These are controller targets pending supplier approval and measurement.

| Parameter | Rev A.3 decision |
| --- | --- |
| Source | Dedicated 5 V USB-C wall supply advertising 3 A on CC, with a verified dedicated charging port (DCP) signature on D+/D−. Use a 3 A C-to-C cable carrying USB 2.0 data. No higher-voltage USB PD request. |
| Input | U203 must see a stable 3 A advertisement. Lower advertisements inhibit startup. R210 = 499 Ω sets about 2.22 A nominal input limit before source detection and optimization. U205 adds input protection. Independent D+/D− detection can still restrict an unknown adapter to 0.5 A. Qualify the supply and cable together. |
| Constant voltage | U206 pin 6 VSET grounded, OTG off. **8.20 V nominal, 8.159–8.241 V** at BAT in normal regulation for IC junction −40 to 85 °C. Measure separately at the pack after R223, protection FETs, fuse and leads. Retain 8.4 V tolerance on the robot input. |
| Constant current | R211 = 3.90 kΩ ±1%, 3900 / 3810 = **1.024 A nominal**. Screening estimate 0.937–1.111 A including resistor tolerance and TI's ±7.5% at 1 A, 6.2 or 7.6 V BAT, 0–85 °C junction. Verify the actual range across the entire cycle. Base pack standard charge is 1.4 A. |
| Precharge and end of charge | About 102 mA each (one tenth of programmed current). Fast-charge transition near 6 V rising. Termination requires BAT above the recharge threshold and current below termination. Auto-recharge about 200 mV below regulation, nominally 8.0 V. Verify actual thresholds, tolerances and pack acceptance. |
| Temperature | Stay inside the supplier's charge limits and **0–45 °C cell temperature**, whichever is narrower. U207 further restricts charging to nominal 0.5 < TS/REGN < 2/3, about 6.33–16.03 kΩ at J202 with R213/R214. Verify temperature trips including tolerances, thermal lag, open and short. Retain charger temperature derating. |
| Timing | Nominal 2 h precharge and 12 h charge safety timers (10.8–13.2 h for the latter). Input or thermal regulation can suspend termination and slow the timer. Interruptions can reset it. 7 Ah / 1.024 A gives 6.84 h of equivalent constant current only. Measure actual elapsed time through taper and restart. |
| Status and motion | Amber D201 steady during charge, blinking on reported faults or possibly missing pack. Dark is ambiguous. Powered VBUS vetoes drive even if charging is disabled, complete or faulted. Remove the cable and explicitly rearm. A dead cable can be electrically invisible. |

At 90% assumed conversion efficiency, 8.2 V × 1.024 A needs about 1.87 A from 5 V before auxiliary loads. Verify total input current including startup and cable losses. TP921 minus TP922 measures charger current across R223 (10 mΩ, +10 mV/A toward the pack). Use a differential measurement. A grounded probe clip on either shunt terminal could short the battery.

## Power margin and release checks

The [rail budget](kicad/check_rev_a2.py) carried into A.3 assumes four current-limited channels at 1.133 A each, 3.5 A logic and 1 A scanner. At high rail tolerances and 85% efficiency the estimate is
`(4 × 1.133 × 6.0161 + 3.5 × 5.2087 + 1 × 5.4041) / (0.85 × 6.6) ≈ 9.07 A`.
This is a low-input stress case before inrush. Only about 0.93 A remains against the pack rating. A 10 A fuse may need substantial continuous derating. Measure duty cycle, simultaneous starts, sag, contact and fuse heating. Limit or stagger starts or revise the power path if margins fail. Do not simply increase the fuse rating.

[U102 BAT_OK](kicad/rev-a3.md) can inhibit drive at 6.529–7.082 V falling on SYS_IN. Set the software stop and Pi shutdown reserve from measured sag and shutdown time, ahead of the hardware veto. U101 or the pack protection can disconnect the charge path at low voltage. Require supplier-approved recovery instructions. Never bypass protection to wake a pack.

Record results in the [verification log](phase-7-checks.csv). Keep these gates separate.

1. **P1, M4** — obtain the exact pack drawing, balancing and protection data, charge acceptance and harness ratings. Verify mechanical fit and polarity. Resolve fuse and current margins before committing the layout.
2. **C1, C4** — after separate prototype approval, follow the [staged simulator checks](kicad/rev-a2.md#usb-c-charging). Start with both omissions. Use a source/sink battery simulator for charging tests. A conventional source-only bench supply cannot absorb charge. Verify zero unintended charge, both cable orientations, weak and unknown sources, missing pack, temperature faults, switch transitions, reverse isolation and brownouts.
3. **C2, C3** — on the simulator capture full voltage/current traces, termination, timeout, recharge, thermal behavior and drive inhibit through plug and unplug. Require review against the signed supplier limits before a supervised real-pack cycle in the chassis. Stop if limits are exceeded or protection trips. Record measured capacity and run time only after qualification.
