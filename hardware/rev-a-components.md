# AMIR controller Rev A | Component selection

> **A.0 baseline.** Use the [A.1 engineering notes](kicad/rev-a1.md), [current population list](rev-a1-pcba.csv) and [current pin plan](rev-a1-pins.csv) for the revised circuit.

[Electrical design and calculations](rev-a-electrical.md) · [JLCPCB part list](rev-a-pcba.csv) · [Requirements](phase-7-requirements.md) · [Inventory](bom.csv) · [Proposed pin assignments](rev-a-pins.csv) · [Verification record](phase-7-checks.csv)

**For schematic review.** The [electrical design](rev-a-electrical.md) records supplier data, power and cost assumptions, selected passives and hardware verification holds. Pricing includes the optional IMU. No bench qualification or orders yet.

## Motion and sensing

| Function | Qty | Preferred manufacturer part | Reason for selection |
|---|---:|---|---|
| Motion MCU | 1 | [ST STM32F411RET6](https://www.st.com/en/microcontrollers-microprocessors/stm32f411re.html) | LQFP64 exposes all four encoder timers while leaving a four-channel PWM timer, ADC inputs, UART and debug pins available together. |
| Encoder receiver | 1 | [Nexperia 74LVC541APW](https://assets.nexperia.com/documents/data-sheet/74LVC541A.pdf) | One 3.3 V, non-inverting octal buffer for all four A/B pairs. Inputs tolerate 5.5 V, have Schmitt action and support partial power-down. |
| Motor bridge | 4 | [TI DRV8243HQRXYRQ1](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf) | Hardware variant with PH/EN, current feedback and separate wake and drive inhibit. Review reset timing and thermal-pad routing. |
| External watchdog | 1 | [ST STWD100NXWY3F](https://www.st.com/resource/en/datasheet/stwd100.pdf) | Independent fixed timeout with an active-low open-drain output clears the hardware latch. |
| Optional IMU | 1 | [ST LSM6DSOTR](https://www.st.com/resource/en/datasheet/lsm6dso.pdf) | Six-axis device on the MCU’s 3.3 V I²C bus. Leave unpopulated initially if vibration, placement or software support is unresolved. |

### Can all four wheels run at once?

The [pin plan](rev-a-pins.csv) assigns signal pins using the [STM32F411 datasheet](https://www.st.com/resource/en/datasheet/stm32f411re.pdf), timer section and tables 8–9. MCU pin numbers refer to LQFP64. Pi numbers refer to [physical J8 positions](https://github.com/gpiozero/gpiozero/blob/master/gpiozero/pins/data.py#L466-L487). Power, ground, BOOT straps, NRST, oscillator, VCAP and decoupling still need schematic review.

- **Encoders.** Use TIM2, TIM3, TIM4 and TIM5 in FL, FR, RL and RR order. Handle 16-bit wrap on TIM3/4. Pull both buffer enables high until PB3 has left its debug function. Keep two-wire SWD, disable SWO and verify no contention during reset or programming. Check actual encoder output type, required pull-ups, cable noise and transients on all eight lines.
- **Drive.** Use TIM1 channels 1–4 at a common PWM frequency with independent duty cycles. Each bridge gets its own PH direction, EN PWM, nFAULT and IPROPI line. Sample the four feedback channels and pack voltage sequentially with ADC1. Verify timing against PWM and calibrate each channel. With PH/EN control, EN low brakes while awake. DRVOFF high disables the outputs. PC5 controls common nSLEEP separately.
- **Fault handling.** Clear the drive latch on any unhealthy hardware input. Keep DRVOFF asserted through wake and fault acknowledgement. Require a new arm edge after recovery. The physical cutoff interrupts propulsion power. Follow the [startup sequence](rev-a-electrical.md#drive-and-safe-startup).
- **LiDAR.** TIM9 reserves independent spin control. Keep the direct harness, level interface and control polarity open until the exact A1 revision is identified. Scans go to the Pi at 115200 baud.

### Pi 4 Model B serial links

Use UART3 on BCM4/5 for the MCU and UART5 on BCM12/13 for the A1. Use TX/RX only, cross TX to RX and share ground. Check both [BCM2711 functions](https://datasheets.raspberrypi.com/bcm2711/bcm2711-peripherals.pdf#page=78) and [firmware overlays](https://github.com/raspberrypi/firmware/blob/master/boot/overlays/README) on the actual Pi image. Confirm concurrent traffic, device names and boot states before fitting the controller.

**Do not run the existing GPIO motor node with this wiring.** Its [defaults](../src/amir_hardware/config/hardware.yaml) drive BCM5, 12 and 13. This could put two outputs on the same wire. Replace that node with the serial bridge and remove conflicting GPIO peripherals before connection.

## Power and interfaces

The [power review](rev-a-electrical.md#6-power-and-protection) specifies the Tenergy 31005-06 reference, protected Pi feed, separate TPS56837 converters, independent motor cutoff, shunt test and charge interlocks. [Connectors and supporting parts](rev-a-electrical.md#7-connectors-and-passive-selection) are provisional until the actual harnesses and stack are measured.

Use the [verification record](phase-7-checks.csv) before freezing footprints. Start with one loaded wheel and a current-limited bench supply. Keep the actual pack disconnected until supplier and charge-safety checks pass.
