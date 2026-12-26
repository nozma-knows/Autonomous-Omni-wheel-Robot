# AMIR electrical review · motion, sensors and interlocks

[Rev A.3 project](AMIR-Rev-A3/AMIR-Rev-A3.kicad_sch) · [Power review](power-review.md) · [Phase 7 checks](../phase-7-checks.csv) · [Probe map](../rev-a3-probes.csv)

**Hold layout and powered use.** Keep R803 and R814 absent and J901–J905 open. The four individual bridges below belong to A.3. The [simplified prototype](../controller-scope.md) now evaluates two dual bridges first with pair-level fault reporting. See [P0.9](AMIR-Prototype/README.md) for the dual-driver draft. Keep the MCU, timer allocation and IMU as starting points. Resolve scanner restart and loss of control before reusing the interlocks.

## 07 and 09 · What happens when control stops?

[Safety](AMIR-Rev-A3/safety.kicad_sch) · [Development and scanner](AMIR-Rev-A3/development.kicad_sch) · [STWD100 §§3, 6 and Fig. 8](https://www.st.com/resource/en/datasheet/stwd100.pdf#page=5) · [U706 truth table](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf#page=10)

**L2 · The scanner can receive a new run signal without a new command.** U701's X option times out after 71–142 ms without a WDI edge. WD_OK goes low for 140–280 ms, then rises even if WDI stays stuck. The cycle repeats. U701 drives U703, not the MCU reset pin. With Pi and scanner rails healthy, NRST high and TIM9 still producing PWM, the netlist gives the following sequence.

| Event | Wheel latch U706 | A1_CTRL at TP908 |
| --- | --- | --- |
| Running with a valid arm | Set | Follows PWM |
| Watchdog asserts | Cleared asynchronously | Low |
| Watchdog releases while MCU remains stalled | Stays clear without a fresh clock edge | Follows PWM again |

U904 gates PWM with NRST and WD_OK. Q901 enables U905 from Pi rail presence, CORE_OK and SCAN_PG. Those signals can also recover while PWM remains active. This is a command-level result. Actual scanner motion depends on the harness and control polarity.

**First fix to evaluate** — Use the STM32 independent watchdog to force reset before U701 can release after a stall. Bound timeout and clock tolerance against the earliest release, including the last possible feed. Feed from completed control work only. Hold PA2 low across boot and require a new scanner command after reset or heartbeat expiry. A scanner stop must work independently of wheel arming. If reset timing or other automatic recoveries cannot meet that requirement, use a retained scanner inhibit. Do not treat the cycling WD_OK level as a latch.

**S1 · Pi or ROS loss can leave a previous wheel command active.** PI_ALIVE means that J601 pin 1 has voltage. Neither PI_ALIVE nor serial message age enters CLEAR_N. A healthy MCU can keep servicing WDI after the Pi hangs. An explicit MCU command timeout must drop PC5, clear stale requests and require deliberate rearm. Expire scanner permission separately on loss of its heartbeat, even when the wheel bridge is still communicating. Choose deadlines from measured stop distance and command timing. The watchdog maximum alone allows 142 ms before detection, plus electrical and mechanical stopping time.

**What works on paper.** All 13 veto inputs clear the wheel latch in the ideal model. Releasing a veto with PC12 held high does not rearm. J905 and the brake check are needed to arm. U706 samples LOAD_OK only at the rising edge. The [power review](power-review.md) explains the brake-load and cutoff limitations. A high DRVOFF removes commanded drive torque. It cannot ensure a particular coast distance.

## 04 · STM32, reset and debug

[Controller](AMIR-Rev-A3/controller.kicad_sch) · [Pin plan](../rev-a1-pins.csv) · [STM32F411 Tables 8–9](https://www.st.com/resource/en/datasheet/stm32f411re.pdf#page=40)

- **E3 · Keep the allocation.** TIM2/3/4/5 each have an encoder pair, TIM1 has four channels with independent duty and a shared period, and TIM9_CH1 drives PA2. USART6 on PC6/7, I²C1 on PB8/9, ADC1 inputs 10–14 and SWD on PA13/14 coexist. The hardware permits this combination. Firmware configuration, clock accuracy and simultaneous operation remain untested.
- **Reset defaults.** U402 monitors 3.3 V and pulls NRST low. R402 holds BOOT0 low. R403/404/406 pull arm, bridge wake and scanner PWM low. R405 disables U505 at reset. C408 is 4.7 µF nominal on the single VCAP1. Confirm effective capacitance and keep the return short. Set PB3 to TIM2_CH2 and disable SWO before pulling PB5 low. Retain SWD. Check TP403, TP505, TP607, TP633 and TP704 through cold start, brownout and debugger reset.
- **D2 · Service access.** J907 pin 1 is a voltage reference. NRST is separate at TP403. J908 pin 2 shares the MCU RX net with U603's push-pull output. Remove the Pi before driving it from a 3.3 V service adapter. Otherwise use high-impedance observation only. Do not power the board from either header.

## 05 · Wheels, current sensing and encoders

[Wheels](AMIR-Rev-A3/wheels.kicad_sch) · [DRV8243H Tables 5-2, 7-4, 7-11](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf#page=34)

- **E4 · Startup.** All four MODE pins are grounded for PH/EN. The 100 kΩ DIAG straps select latched fault response with off-state diagnostics disabled. A disconnected motor can therefore escape startup detection. Keep DRVOFF high and EN/PH low. Require each nFAULT to assert during wake, allow the 1 ms ready interval and acknowledge with the planned 30 µs low PC5 pulse, strictly between 20 and 40 µs at every bridge. Require all four faults to release before arming. A pulse also clears U706. EN low while awake and enabled drives both outputs high in PH/EN mode. Use DRVOFF for high impedance.
- **E2 · Current limits.** Each 3.9 kΩ sense resistor sees a parallel 94 kΩ divider. This gives 3.745 kΩ, about 0.967 A nominal chopping current and 0.59 V at the ADC at nominal trip. The mirror error is ±20% from above 0.2 through 0.8 A and ±50% from above 0.1 through 0.2 A. Use encoder counts for speed. Treat low-current readings as approximate and synchronize sampling to the conducting PWM interval.
- **ADC timing.** The divider presents about 24.44 kΩ. At 30 MHz, 12 bits, 6 kΩ switch resistance and 7 pF sampling capacitance, [ST Table 65 and Eq. 1](https://www.st.com/resource/en/datasheet/stm32f411re.pdf#page=114) give at least 63 acquisition cycles for a quarter-LSB settling screen. Start with [84 cycles](https://www.st.com/resource/en/reference_manual/rm0383-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=235) at that clock. Confirm channel-to-channel settling, PWM timing and injection with logic unpowered. This example excludes parasitics and applies only to A.3.
- **E1/B1 · Encoder signal quality.** U505 is the [Nexperia 74LVC541A](https://assets.nexperia.com/documents/data-sheet/74LVC541A.pdf#page=4), powered at 3.3 V with inputs rated through 5.5 V. At this supply check ≤0.8 V low, ≥2 V high and ≤10 ns/V transition time. The eight 100 Ω series resistors provide no idle bias. Disabling outputs does not bias inputs. Confirm push-pull versus open-collector operation, disconnected behavior and overshoot on the actual harness before deciding on pulls. Check direction and signed counts per full wheel revolution with a recorded decode mode.

**Smaller controller decision.** The [DRV8411A](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=12) offers two independent bridges per IC with a shared fault pin and automatic overcurrent retry. E2 accepts pair-level driver faults while retaining per-wheel sensing and control. Verify either fault latches off all eight inputs across retry. IN1/IN2 = 00 coasts, 11 brakes, and 01/10 drive opposite ways. Replaying PH/EN can drive a wheel at a nominal zero command. Test both directions, zero and disabled states before connecting motors. The [0.599 A trial](../battery-options.md#separate-charging-and-driving) needs a torque test and a reference voltage check at cutoff.

## 06 and 09 · Raspberry Pi, A1 and IMU

[Interfaces](AMIR-Rev-A3/interfaces.kicad_sch) · [BCM2711 GPIO alternate functions](https://datasheets.raspberrypi.com/bcm2711/bcm2711-peripherals.pdf#page=79)

- **GPIO conflict.** UART3 uses BCM4/5 and UART5 uses BCM12/13, all ALT4. The [legacy motor node](../../src/amir_hardware/amir_hardware/motor_controller_node.py) sets [BCM5, 12 and 13](../../src/amir_hardware/config/hardware.yaml) as outputs. BCM5 and 13 can fight U603 and U601 on the receive lines. Keep this node off the controller. Verify both UART overlays and pin ownership. The [encoder publisher](../../src/amir_hardware/amir_hardware/encoder_publisher_node.py) emits zero-motion placeholders. A Pi–MCU bridge and measured odometry are still needed.
- **L1/L2 · A1M8.** The [Slamtec interface table](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677814844000&version=1#page=10) specifies 115200 8N1 and current-sensitive RX. Its 2.9 V minimum TX high and 0.4 V maximum low fit [U601](https://www.ti.com/lit/ds/symlink/sn74lvc2g125.pdf#page=6). Verify the opposite direction under load. J906 is the controller end. Confirm both returns, plug orientation, CTRL polarity and disabled level with the original adapter. Check that the Pi TX line is idle high before enabling traffic. The [USB bench launch](../../src/amir_bringup/launch/rplidar_a1.launch.py) does not command the MCU spin output.
- **I1 · Keep U602 fitted.** [LSM6DSO mode 1](https://www.st.com/resource/en/datasheet/lsm6dso.pdf#page=8) matches CS high, SA0 low and grounded SDx/SCx. Read register 0x0F at 7-bit address 0x6A and expect 0x6C. Verify INT1 on PA4. With 4.7 kΩ pull-ups, the [I²C rise-time calculation](https://www.ti.com/lit/an/slva689/slva689.pdf#page=3) gives about 75 pF per line for 300 ns at 400 kHz. Start at 100 kHz and check edges before increasing speed. Record sensor orientation, stationary bias, timestamps and yaw sign before sensor fusion.

## Reproduction and first fixture checks

Run `python3 -B hardware/kicad/check_rev_a3.py` from the repository root. The program checks the wired reference, prints the two known control hazards and leaves all release holds in place. It does not run firmware or model analog transitions.

After the power holds are resolved, use an unloaded fixture first. Capture TP632 WDI, TP634 DRIVE_ENABLED, TP607 A1_SPIN and TP908 A1_CTRL through repeated watchdog cycles. Separately stop Pi messages while WDI continues, restart the Pi, interrupt scanner power and remove USB. Require no stale wheel or scanner restart. Check TP501–504 and TP703/704 before a restrained one-wheel test. Keep the qualified brake load in place for A.3 motor tests.
