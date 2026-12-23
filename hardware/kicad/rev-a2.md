# AMIR Rev A.2 development controller

[KiCad 10 project](AMIR-Rev-A2/AMIR-Rev-A2.kicad_pro) · [Overview](AMIR-Rev-A2/AMIR-Rev-A2.kicad_sch) · [Development sheet](AMIR-Rev-A2/development.kicad_sch) · [Probe map](../rev-a2-probes.csv) · [Population](../rev-a2-pcba.csv) · [Shared pin plan](../rev-a1-pins.csv) · [Evidence log](../phase-7-checks.csv)

**Schematic review only. Hold layout, ordering and power-up.** The first assembly should support the entire robot after commissioning. Install the five headers but ship without shunts. Omit R803 and R814. The pack, charging, scanner harness and brake have separate release conditions. No measurements on A.2 hardware exist.

## Bench sequence for the first prototype

Use this after schematic, footprint, assembly and unpowered checks. Record board ID, fitted links, load, instrument, rail minima/maxima, temperature, scope captures and failures in the evidence log. Use the bench supply, DMM and oscilloscope first. A logic analyzer is optional. Start without the Pi, scanner, wheels, USB or real cells.

**Change connections only when fully unpowered.** Remove all sources including USB, debug power and pack. Verify discharge with the meter. J102 switches operating loads, J103 interrupts propulsion. Opening either leaves parts of the board potentially live. The links carry enable signals only. They cannot disconnect a shorted switch. Never defeat an interlock or use solderless breadboards for load current.

| Stage | Closed links only | What to check before advancing |
|---|---|---|
| Cold | None | Confirm pin 1, polarity, fuse, power-to-ground resistance, probe continuity and both charge omissions. Verify J103 open. Check J801 dry contacts. Keep all loads unplugged. |
| Input | None | Start from a fused, current-limited 7.4 V source on J101 with J102 open. Begin at 100 mA for the input path alone. Check TP102, then close J102 and check TP104. TP105, TP929, TP927, TP906 and TP925 should remain unpowered. Stop on current limit, unexpected voltage or heating. |
| Controller | J901 LOGIC | Allow for measured startup current. Check TP929/930 near 5.11 V, TP931/932 at 3.3 V, reset TP403 and TP106 near SYS_IN/3 after reset. Check TP634 low. Program safe defaults, check watchdog, IMU and encoder counts by hand. |
| Pi supply | J901, J902 PI | Before fitting the Pi, use rated resistive loads at J601 with both 5 V pins and multiple returns. Measure TP927/928 and at load through representative steps up to 3 A. Check TP305 low when good. Test isolation on shutdown. Only then fit the Pi, with its USB-C power disconnected. |
| Scanner supply | J901, J904 SCAN | Test J906 with split dummy loads first. Check TP906/907, TP608/609, TP610 and the far end. With Pi absent, TP909 should be high and TP908 low. After harness release, add J902 and Pi, then confirm UART and explicit spin/stop with J903 and J905 still open. |
| Drive supply | J901, J903 DRIVE | Attach the qualified J301 load, leave motors disconnected and J905 open. Use J103 to apply drive power. Check TP925/926, TP314, TP308, TP312, TP703 high and TP634 low. Check the cutoff and logic-loss response. Qualify the clamp with a controlled return-energy fixture before motor tests. |
| One wheel | J901, J903, J905 ARM | With validated service firmware and wheels raised, use J908 or add J902 for Pi control. Require a fresh arm command. Check FL signals TP612–616, fault TP501 and interlocks TP701–704. Exercise stop, reset, watchdog and link loss before repeating on other channels. |
| Integrated robot | J901–905 | Add loads one at a time. Monitor all three rails under simultaneous starts, stops and low input. Confirm no motion on reset or fault recovery. Verify scanner shutdown separately. No floor tests before the Phase 7 safety checks. |
| Charger fixture | None | Separate test with master and cutoff off, a sink-capable pack simulator and no real cells. Follow the charging sequence below. |

A resistor bank can replace an electronic load for static checks. For example, a 1.8 Ω resistor at 5.1 V draws about 2.83 A and dissipates 14.5 W. Select and mount it for continuous dissipation with margin, guard the hot surface and measure actual current. Use a rated switching fixture for transients. Stop if outputs oscillate, exceed the limits below, or a protection path fails. Do not increase current limits to clear an unexplained fault.

**Service access.** J907 pins 1–4 are target 3.3 V sense, SWDIO, SWCLK and ground. Reset is TP403. J908 pins 1–3 are MCU TX, MCU RX and ground, at 3.3 V only. Do not feed power through either header. Remove the Pi before driving MCU RX externally. Use a high-impedance probe for passive capture. Keep SWO disabled before enabling encoder inputs. SWD halt can stop the watchdog heartbeat. Never debug with a moving drivetrain.

**Probe safety.** Attach earth-referenced scope grounds only to board ground after checking the entire bench grounding scheme. Use ground springs at nearby pads. Never clip ground to a motor output, shunt terminal, switching node or BR_LOAD. Use a differential probe or floating handheld DMM across R223. Keep current out of test pads.

## Motor energy and brake

The [supplies sheet](AMIR-Rev-A2/supplies.kicad_sch) targets VM = 5.898 V. U305 derives brake bias from VM so loss of MCU power need not disable the clamp. The [TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) compares BR_DIV against a [TLV431B](https://www.ti.com/lit/ds/symlink/tlv431.pdf) reference. U308 inverts the result and drives [Q301](https://www.ti.com/lit/ds/symlink/csd17308q3.pdf) through 150 Ω. Positive feedback gives nominal 6.625 V on and 6.483 V off. D301 handles lead flyback. This absorbs returned energy. Stopping distance, bridge control and J103 are separate checks.

**J301 requires an external, guarded, heatsunk 1 Ω pulse resistor.** Allow roughly 44 W while conducting at 6.6 V, plus transient margin. The [TE HSC1001R0J](https://www.te.com/en/product-1-1625999-4.html) is a bench candidate. Verify pulse curves, inductance, cooling and attachment before selection. A 26 mm high body may need a separate metal bracket outside the Pi stack. Keep the loop short and twisted, away from the battery and plastics. Allow for stuck-on heating and confirm fuse or thermal protection with that fault. Do not rely on a 10 A pack fuse to clear a 6 A shunt fault.

Measure resistance and contact integrity with power removed. U309 checks for voltage on the load return through R328/R329. R331–333 bleed leakage. Verify hot diode leakage and startup delay with J301 open on an unloaded fixture. U706 samples LOAD_OK only on a new arm edge. A short, a wrong resistor or a disconnection after arming can escape detection. J905 also participates in asynchronous clear. Verify every veto, the PC5 wake pulse and deliberate PC12 rearm before trusting the drive.

The [ngspice deck](brake-a2.cir) applies one hypothetical 400 µs return pulse to an isolated precharged bus. The adverse case uses 110.7 µF, 20 mΩ ESR, stacked trip errors, a 1.1 Ω load and a 25 mΩ idealized switch. The nominal case uses 221.4 µF and 10 mΩ ESR. These are simulation results. The 10 ns and 4 ns maximum-step runs agreed to within 1 mV on peak VM. Separate 5 ns and 2 ns trials timed out, so these values are sensitivity estimates only.

| Return current | Delay | Loop inductance | Peak VM |
|---|---:|---:|---:|
| 3 A nominal | 1 µs | 1 µH | 6.64 V |
| 4.6 A adverse | 3 µs | 2 µH | 7.01 V |
| 4.6 A adverse | 10 µs | 2 µH | 7.30 V |
| 4.6 A adverse | 3 µs | 15 µH | 7.20 V |
| 4.6 A adverse | 10 µs | 15 µH | 7.48 V |
| 4.6 A adverse | 30 µs | 15 µH | 8.27 V |
| 1 A without load | — | — | 9.54 V |

The 3 µs, 2 µH case reaches about 6.08 A and 11.7 mJ at the resistor. The model omits converter interaction, real control delays, bias startup, repeated pulses, motor inertia and heating. Do not size the resistor from one simulated pulse. **Target measured delay ≤3 µs, loop ≤2 µH and VM peak ≤7.2 V** as provisional engineering margins. Stop and redesign if those budgets fail. The [FIT0450 operating range](https://www.dfrobot.com/product-1457.html) ends at 7.5 V. The slow and open cases exceed it. Measure TP307, TP309–311 and TP306 during staged tests including cutoff, reversal and logic loss. Never test a missing load by disconnecting it during motion.

## Pi and scanner power

U301 and U901 use separate [TPS56837](https://www.ti.com/lit/ds/symlink/tps56837.pdf) converters. U304 uses a [TPS259481A](https://www.ti.com/lit/ds/symlink/tps25948.pdf) with reverse blocking, a nominal 4.39 A limit and an active-low supply-good monitor. U604 uses a [TPS259470A](https://www.ti.com/lit/ds/symlink/tps25947.pdf) for the scanner. The shared scanner rail splits into motor and filtered core feeds with distinct harness returns. Verify motor noise rejection at the core. Split regulation further if the filter is insufficient.

The [offline check](check_rev_a2.py) uses feedback limits of 0.591–0.609 V, individual resistor tolerances, 60 °C drift at 25 or 100 ppm/°C and ±15 mV ripple. The following are budgets, pending load measurements.

- V5 spans 5.010–5.209 V before ripple. At 3 A with 20 mΩ switch and 10 mΩ round-trip interconnect, the Pi minimum is 4.905 V. Aim for ≥4.90 V and ≤5.25 V at the Pi. Check actual header drop, temperature, startup and the [Pi undervoltage warning](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply) under load.
- SCAN_RAW spans 5.193–5.404 V before ripple. Allow 45 mΩ shared switch loss at 1 A total, 100 mΩ per cable circuit and 45 mΩ core bead. Estimated minima are 5.046 V core at 600 mA and 5.093 V motor at an assumed 400 mA. Verify simultaneous demand. Confirm core 4.9–5.5 V, ripple ≤50 mV and motor 5–9 V against the exact revision.
- **Fault limits remain open.** Rising overvoltage cutoff can reach 5.531 V on V5 and 5.736 V on SCAN_RAW. Neither guarantees the normal voltage ceiling during a regulator fault. Check permissible fault envelopes and add tighter independent protection where needed before connecting valuable loads. Check reverse isolation, regulator stability, recovery, thermal behavior and actual effective capacitance.
- At U102's low corner of 6.501 V, about 0.36 V of ideal drive headroom remains at 98% duty before losses. The high static load case gives 9.07 A at 6.6 V with 85% efficiency, four 1.133 A wheels, 3.5 A logic and 1 A scanner. A nominal 10 A pack has limited reserve. Measure peak duration, sag and cutoff response and set the controlled shutdown threshold before relying on it.

### A1M8 cable

The supplied photograph identifies **A1M8** and the marking **STC-A0278-R05**. It does not establish the connector mapping or guarantee compatibility with the [A1M8 v3 data sheet](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677786044000&version=1#page=10). Compare the split harness to the [kit manual](https://bucket-download.slamtec.com/af084741a46129dfcf2b516110be558561d55767/LM108_SLAMTEC_rplidarkit_usermanual_A1M8_v2.2_en.pdf#page=11). Map the original adapter and cable unpowered, photograph both mating faces with pin 1 indicated and record continuity for each conductor. Never infer function from color.

J906 is a custom seven-position 2 mm JST PH **controller end**. Use a removable crossover to the actual motor and core plugs. Pin order is 1 motor supply, 2 control, 3 motor return, 4 filtered core supply, 5 scanner TX, 6 scanner RX, 7 core return. Keep both returns separate until the board. Verify polarity, current, control pull-ups, valid high and low levels and off state before mating. No simultaneous USB adapter.

U601 and U905 require Pi 3.3 V present, scanner power good and core monitor valid. U902's nominal 4.86 V threshold is a sequencing aid only. Spin also requires NRST, watchdog OK and MCU PWM. Check active-high control against the original adapter before use. UART5 runs at 115200 8N1. UART3 serves the MCU. Pi voltage cannot prove Linux is alive. Firmware must enforce command expiry, stop on link loss and require a fresh start after reset or watchdog recovery. Verify brief recovery pulses and ROS driver exit. The existing USB DTR path cannot do this on its own.

## USB-C charging

**R803 and R814 stay unpopulated.** The first breaks upstream attach permission. The second disconnects Q802 drive, with R811 holding its gate low. Raw VBUS still vetoes propulsion. J801 needs isolated pack-seated and break-before-make master-off contacts in series. J202 needs a factory cell-mounted 103AT-2 or a verified equivalent. Do not bridge these inputs. Removing the charge enables does not isolate the battery terminals.

The [BQ25886](https://www.ti.com/lit/ds/symlink/bq25886.pdf) has VSET grounded for a provisional 8.2 V target, specified 8.159–8.241 V over the stated temperature range. R211 targets 1.024 A with approximately 0.10 A termination. This sacrifices some capacity and may prevent balancing on certain packs. Never treat a reduced charge voltage as proof of compatibility. R223 is a charger-only 10 mΩ shunt. TP921 minus TP922 gives about +10 mV/A toward the pack. Account for the drop in regulator and termination measurements.

**Request written confirmation** for the exact [Tenergy 31005-06 reference or alternate pack](https://power.tenergy.com/tenergy-li-ion-batterypacks-31005-06/). Obtain the cell and protection specifications, common protected charge/discharge port, BMS cutoff and recovery, balance start voltage and current at this profile, allowed CV tolerances, CC and termination current, temperature limits, factory thermistor curve and placement, connector drawing, peak discharge duration, fuse and lead ratings. The stock listing alone does not resolve these. If balancing requires higher CV, revisit the charger or choose another pack before enabling it.

1. With both omissions, prove no USB_EN or charge current during attach, unplug, reset, brownout and master switching. Check TP202, TP204, TP806 and TP921/922. Verify drive veto independently.
2. On a dedicated development unit with a **source/sink battery simulator**, qualify the input with only R803 populated and R814 absent. Verify both plug orientations, 5 V / 3 A advertisement, source detection, weak-source rejection, inrush, REGN, power-good and reverse isolation. An ordinary source-only supply cannot absorb charge current.
3. Only after approving the pack profile and proving both inhibits, qualify both fitted parts on the simulator. Sweep thermistor resistance including open and short, path faults, missing pack, contact transitions, timeouts and bias ramps. Measure CC, CV, termination, restart, input draw and heating. Check that charge-disabled or a fault cannot look like a full battery. The static truth table cannot establish analog timing.
4. Require a separate review of those traces and supplier evidence before any supervised real-pack charge. Never use initial charging to discover a pack's limits.

## Before layout

Resolve the scanner harness, driver and power limits, brake mounting, charger compatibility, connector ratings and mechanical stack. Reserve top-side access for shunts, J907/J908, pin 1 and legible probe IDs even with the Pi installed. Keep rail/ground pairs adjacent, route TP921/922 as Kelvin taps, and keep load-current loops short. Check probe access with the shelf removed and the service harness fitted. The 65 × 84 mm outline is only a placeholder. Verify package drawings, exposed pads, J601 underside orientation and the 0.5 mm pitch U304 ball escape with JLCPCB before deciding board dimensions and layer count.

The snapshot covers 397 fitted positions, 82 above [A.1](rev-a1.md), plus two omissions and 118 bare pads. Five-board pricing gives about $90.89 in components per board across 84 codes. Confirm stock, attrition, 23 manual positions, Standard service, X-ray and assembly quote. The estimate excludes fabrication, assembly, freight, shunt caps, switches, external load, heat sink, harnesses and pack. No footprints, placement file or routing are released.

Run from the repository root with KiCad 10 and Python 3. The second command uses standalone ngspice if available. The deck was also run with KiCad's bundled ngspice 45.2.

```sh
python3 -B hardware/kicad/check_rev_a2.py
ngspice -b hardware/kicad/brake-a2.cir
```
