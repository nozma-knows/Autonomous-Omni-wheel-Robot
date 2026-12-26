# AMIR P1.0 · Single-supply controller

[Open in KiCad 10](AMIR-P1.kicad_pro) · [Root schematic](AMIR-P1.kicad_sch) · [Review PDF](AMIR-P1.pdf) · [Parts by reference](parts.csv) · [Phase 7 checks](../../phase-7-checks.csv)

**Unpowered schematic review.** Keep the pack, USB, Pi, scanner and motors disconnected. Leave the external switch contacts open. There is no PCB layout or fabrication release. This project is separate from [P0.9](../AMIR-Prototype/README.md). Keep its earlier holds in place. References vary between revisions.

The ten circuit sheets contain 160 placements and 71 bare probe pads. They include 16 ICs, 18 connectors, 63 resistors, 59 capacitors, two inductors, one ferrite and one LED. P0.9 had 223 placements. The reduction assumes the retail pack provides protection and balancing. Pending polarity protection and motor transient work could change the count.

## Reading the drawing

| Sheet | What to inspect |
|---|---|
| [01 Controller](controller.kicad_sch) | STM32F411, SWD, 3.3 V LDO and debug pads. The STM32 independent watchdog needs firmware configuration. PB0 is free. |
| [02 Feedback](sensors.kicad_sch) | Keep the SN74LVC541A for eight encoder lines and the LSM6DSO IMU. Verify cable pin order, PB3 debug release, I²C and sensor mounting. |
| [03 Drive permission](interlock.kicad_sch) | U303 isolates all eight commands. U304 conditions the two independent disable inputs. No arm latch or pair-fault logic gates. |
| [04 Wheels](wheels.kicad_sch) | Two DRV8411A dual bridges. Four PWM, direction and current channels with front and rear faults. VM / 6 gives about 0.859 V and 0.524 A nominal chopping per wheel. Confirm starting torque and VREF decay. |
| [05 Raspberry Pi](pi.kicad_sch) | UART3 to STM32 and UART5 to scanner. Verify J8 mating direction and contact current. Never feed the Pi USB-C port at the same time as J8. |
| [06 LiDAR](lidar.kicad_sch) | PA2/TIM9 drives CTRL directly. PC10 enables U601. PC12 reads BCM17 readiness. Check 3.3 V compatibility, crossover, leakage, spin polarity and recovery. No external spin latch. |
| [07 Distribution](distribution.kicad_sch) | Proposed fused, protected two-wire input. J701 switches the buck input. J702 cuts wheel power after the converter. PC4 senses the switched input. |
| [08 Main supply](buck.kicad_sch) | One [TPS568215](https://www.ti.com/lit/ds/symlink/tps568215.pdf#page=3) at 5.1546 V nominal, 400 kHz FCCM. EN has an internal pull-up. Verify the [load and capacitor assumptions](../../controller-scope.md#shared-buck-selection). |
| [09 Branch protection](protection.kicad_sch) | U802 protects the Pi, LDO and encoders. U902 protects the A1 spin and filtered core feeds. Both [TPS259481A](https://www.ti.com/lit/ds/symlink/tps25948.pdf#page=5) devices share MAIN_5V. Open RCBCTRL enables reverse blocking and open ITIMER selects fast response. Test startup and auto-retry. |
| [10 USB-C](charging.kicad_sch) | Retains 1200-series references. [BQ25886 and FUSB303B](../../battery-options.md#standalone-usb-c-charger-selection) use VBUS independently of the robot. Keep J1203 open. BAT and SYS have no positive path to the robot or pack. |

## Switches and motor inhibit

Each external switch needs an isolated auxiliary contact. This is a proposed harness, with **four additional signal wires** in total. Verify contact timing, DC current ratings, low-current reliability and premade leads. Never jumper the auxiliary inputs.

| Control | Power contact | Auxiliary contact |
|---|---|---|
| Master | J701 closes in RUN and opens in OFF | J1203 closes only in OFF after J701 opens. It can pass an active-low CC permission to the charger. |
| Wheel cutoff | J702 interrupts MAIN_5V to VM only | J703 must open before wheel power breaks and close after power returns. It passes the PC5 request when closed. |

[U303](https://www.ti.com/lit/ds/symlink/sn74lvc541a.pdf#page=10) needs both enables low. The [dual Schmitt buffer U304](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf#page=3) gives slow contact and VBUS edges hysteresis without storing an arm state. It does not debounce contacts. The **1 kΩ / 10 kΩ** VBUS divider presents about 3.91–5.00 V over a 4.3–5.5 V input. Check hot-plug spikes, slow ramps, power-off leakage and startup with USB already present.

- PC5 must default to high impedance. Only sink DRIVE_nREQ after a fresh zero and deliberate arm. R304 pulls OFF_RAW high if PC5 releases or J703 opens. PA3 reads the resulting first disable via R303. A high reading cannot distinguish an open contact from a released request.
- USB power asserts the second disable independently of CC classification, charge state or software. PC11 observes it via R313. The buffer then releases the bridge inputs to their internal pull-downs. Check both outputs during partial power.
- Firmware must release PC5, clear PWM and discard the session on either pair fault, a veto, command expiry or invalid feedback. Service IWDG only after successful control work. Treat scanner sessions separately. These behaviors still require implementation.

**Unresolved restart hazard.** If PC5 remains low and PWM keeps running, removing USB or reclosing J703 can restore those commands before a stalled MCU resets. A brief interruption can also be missed. With a separate logic fixture and motors absent, capture TP301, TP303, TP410 and TP411 across both edges, including a stalled control loop. Check reset, fault retry and fresh-arm behavior. Keep motion inhibited until a stale restart is prevented. If software cannot meet the requirement, retain the minimum hardware needed to remember the stop.

## Power and charge holds

1. **Pack** · J704 is a provisional keyed XT60PW-M footprint candidate. The [50E XH](../../battery-options.md#retail-2s-decision) falls short in the heavy-load model and does not mate directly. The [SmallRig fallback](../../battery-options.md#smallrig-4331-fallback) lacks a verified high-current plate and its own USB-C input bypasses the board veto. Never connect both chargers. Verify the actual connector, premade fused lead, polarity protection and pin numbering. PACK_IN, PACK_PROT and CHG_BAT are three separate positive nets. No cell tap or onboard BMS is present. Never use a bare RC pack. Verify the pack's discharge rating against measured loads.
2. **Charger** · VSET grounded selects 8.2 V provisionally. The [TS network](../../battery-options.md#onboard-charger-compatibility) enters warm regulation near 45 °C and suspends near 60 °C. Check balance onset, allowable charge voltage including tolerance, current, termination, NTC and installed use. R1205 and R1206 target 1.220 A input and 0.630 A charge before source limits. Verify both CC orientations, master-off isolation, reverse leakage, missing battery and complete charge timing on a battery simulator first. USB can energize SYS even with charge inhibited.
3. **Shared rail** · Use a separate current-limited fixture. Verify the roughly 20 mV remaining modeled margins, inrush, ripple, dropout and actual efficiency. Scope Pi, A1, MAIN_5V and VM during starting, coasting and cutoff. The old 3 mF bank is absent. The buck cannot be assumed to absorb returned energy. Verify both switch states and the need for transient protection before layout.

## Reproduce the review

Run from the repository root with Python 3 and KiCad 10 available.

```sh
python3 -B hardware/kicad/check_p1.py
python3 -B hardware/check_power.py
```

The first command runs ERC, exports the netlist and checks the parts snapshot, power boundaries, switch paths, pin mapping and charger isolation. The second prints sizing estimates for the new supply and charger, followed by clearly marked earlier reference cases. Neither proves operation.

The 26 December 2026 [JLCPCB snapshot](parts.csv) listed Standard assembly and sufficient stock for one set of all 53 codes. Only three [dual drivers](https://jlcpcb.com/partdetail/C22428260) were listed for two placements. Recheck stock, attrition, minimum lots and factory soldering of connector tabs at quote time. The snapshot is for review only.

**17 placements have no footprint assigned** · J501, J701–704, J1201, J1203, L801, L1201, U401–402, U801–802, U902, U1201 and U1203–1204. Verify the rest against drawings and mating faces. Check the 12-ball eFuse escape, inductor height, USB shell and chassis clearance before fixing the board outline. Keep all probe pads accessible from above.
