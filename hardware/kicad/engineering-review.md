# AMIR Rev A.0 | Electrical engineering review

**22 December 2026 · Hold layout, fabrication, purchasing and powered tests of this draft.**

Keep the single Pi carrier, STM32, four current-limited bridges, independent motor cutoff, separate regulated rails, direct A1 interface and onboard USB-C charging. Revise the interlock electronics, current measurement and power margins first. **The clearest opportunity to simplify is the interlock implementation.** The largest uncertainty in the parts count is the unfinished charger. Removing protective functions to hit a placement target would make this review less useful.

Scope covers the saved [schematic](AMIR-Rev-A/AMIR-Rev-A.kicad_sch), [requirements](../phase-7-requirements.md), [electrical assumptions](../rev-a-electrical.md) and [verification record](../phase-7-checks.csv). No circuit changes, PCB layout, bench measurements or live stock reservations are part of this review.

## Findings that change the design

### 1. Slow reset signal into the safety logic · high confidence · sheets 04 and 07

U703 pin 9 sees NRST directly. R401 is 10 kΩ, C410 is 100 nF and U402 has an open-drain reset output. Even using the strongest end of the STM32's 30–50 kΩ pull-up range, the estimated 0.8 to 2.0 V crossing takes **490 µs** on release. The SN74LVC08A allows 8 ns/V, equivalent to **9.6 ns** over that interval. A slow transition can cause excess current or oscillation. Several other inputs use 10 kΩ pull-ups on open drains and need the same scrutiny. [ST reset characteristics](https://www.st.com/resource/en/datasheet/stm32f411re.pdf#page=104) · [TI gate input limits and application guidance](https://www.ti.com/lit/ds/symlink/sn74lvc08a.pdf#page=5)

**Preferred revision** — keep U701, U706 and all twelve conditions. Replace U703–U705 with two [SN74HCS21 dual four-input Schmitt ANDs](https://www.ti.com/lit/ds/symlink/sn74hcs21.pdf). Rewire as follows.

| Gate | Inputs | Result |
| --- | --- | --- |
| A1 | FL_nFAULT, FR_nFAULT, RL_nFAULT, RR_nFAULT | All four drivers healthy |
| A2 | NRST, WD_OK, BAT_OK, CUTOFF_OK | Controller and supply permits |
| B1 | DRV_PG, LOG_PG, USB_ABSENT, BRIDGE_nSLEEP | Rails and operating mode valid |
| B2 | A1 result, A2 result, B1 result, 3V3 | CLEAR_N to U706 pin 6 |

The proposed grouping matches the exported AND network in **4,096 of 4,096 static input states**. It saves one IC and one bypass capacitor. The benefit is slow-input tolerance. If sourcing fails, use three [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) with the existing grouping. [LCSC lists C2868022](https://www.lcsc.com/product-detail/C2868022.html). Confirm JLCPCB placement for the exact suffix, 3.3 V thresholds, sink currents, rail sequencing, propagation, U706 input slew and recovery time before accepting either choice. Both options require electrical review.

The truth table cannot prove fault detection or restart safety. An open nFAULT wire reads healthy through its pull-up. Require each individual low wake acknowledgement before accepting four highs. Keep PC5 independent of CLEAR_N. Hold ARM_REQUEST low through reset and recovery, require fresh commands and a new deliberate rising edge. Test each veto, reset at arbitrary command phases, watchdog timeout and repeated watchdog pulses. A working MCU can still receive stale Pi commands. Enforce the separate command timeout. [STWD100 sections 3 and 6](https://www.st.com/resource/en/datasheet/stwd100.pdf) · [SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf)

### 2. Pi and LiDAR supply margins overlap protection thresholds · high confidence · sheets 03 and 06

The first estimate used nominal values. The following screen uses the TPS56837 feedback range of 0.591–0.609 V under its specified 5 V continuous-mode conditions, independent 1% resistors and U304's 1.183–1.223 V rising OVLO threshold. It excludes leakage, connector drop, wiring, ripple and transient response. These are bounding cases, not predictions for every board. [TPS56837 §5.5](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=5) · [TPS25947 §6.5](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=9)

- R301/R302 give **4.831–5.157 V**. R310–R312 give **5.044–5.378 V** rising OVLO. The high supply corner exceeds the earliest trip by **113 mV**. A valid converter output could disconnect the Pi.
- At 3 A and U304's 45 mΩ maximum, the low case reaches **4.696 V** before contacts. Raspberry Pi specifies a 5.1 V supply and reports low voltage at 4.63 V ±5%. The upper detection corner is 4.862 V. A warning is possible even without a transient. [Pi power documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply)
- If the A1 matches the A1M8 v3 drawing, its scanner core requires 4.9–5.5 V and at most 50 mV ripple. The low V5 case already misses that minimum. The drawing calls for separate motor and core feeds. Confirm the actual revision before applying these limits. [Slamtec figures 2-6 to 2-8](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677786044000&version=1#page=10)

**Required revision** — solve feedback accuracy, worst-case series loss, OVLO and the most restrictive load maximum together. Evaluate tighter feedback resistors and a lower-loss protected Pi path. Raising V5 alone worsens the OVLO conflict. Require positive guaranteed margins at the actual pins, then scope simultaneous Pi boot, LiDAR spin-up and motor starts. Verify backfeed when U304 disconnects while U401 still drives PC6. LOG_PG senses the buck upstream of U304. It cannot establish that the Pi is alive.

### 3. Four current-sense inputs exceed the ADC source limit · high confidence · sheets 04 and 05

The ADC sees approximately 100 kΩ in parallel with (100 kΩ + 3.90 kΩ), **50.96 kΩ** under the current-source model. ST table 65 lists a 50 kΩ maximum, with tighter limits depending on sampling time. Simply extending sampling does not resolve that limit. [STM32F411 tables 65–66 and equation 1](https://www.st.com/resource/en/datasheet/stm32f411re.pdf#page=114)

**Preferred revision** — evaluate 47 kΩ pairs at R508/509, R519/520, R530/531 and R541/542. This reuses an existing SKU and keeps the voltage ratio. The modeled source falls to **24.44 kΩ**. The change also loads IPROPI, shifting nominal current regulation from 0.947 to **0.967 A** and the previous high static estimate from 1.109 to **1.133 A**. Recalculate the pack budget and choose the final trip point from loaded-wheel tests. Check ADC settling between channels, power-off injection, PWM sampling and overshoot. The VQFN sense error widens to ±20% from above 0.2 A through 0.8 A. Use encoders for speed feedback. [DRV8243-Q1 §§6.5.8 and 7.3.3](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf#page=16)

### 4. Power-stage assumptions need revision · high confidence in calculations · sheets 01 and 03

- **Shutdown order.** R111–R113 and U102 give a falling drive inhibit range of **6.699–7.241 V** with 1% resistors and ±2% threshold, before sense leakage. The proposed 7.2 V warning may arrive after propulsion is inhibited. Set warning and shutdown reserve from the highest trip, ADC error, measured sag and Linux shutdown time. This circuit stops drive only. It cannot switch off the Pi. [TPS3808 §6.5](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=6)
- **Motor rail.** U302 sees **603.4 µF nominal** including C325, two local 22 µF capacitors, four bridge 22 µF capacitors and smaller bypasses. TI's 500 kHz next-higher voltage row lists up to ten 22 µF reference ceramics. The 470 µF electrolytic has different ESR. Nameplate sums alone cannot prove stability. Model effective capacitance, ESR and wiring, retune feed-forward as needed, and test startup, loop response and load release. C308/C316 each calculate to a 1 ms external ramp against a typical 1.8 ms internal ramp. Evaluate leaving them unpopulated if internal startup passes, or increase deliberately if slower startup is required. [TPS56837 §§6.3 and 7, table 7-2 notes](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=19)
- **Cutoff.** Keep U103. DRV_PG can float high through R308 after MOT_IN disappears. U103 independently checks the switched input, but its nominal threshold is only 4.46 V. Stored energy can delay detection. Measure time from opening J103 to DRVOFF and wheel stop. If too slow, use an auxiliary switch contact for immediate inhibit. [TPS56837 table 6-2](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=16)
- **Braking.** Treat J301, U306 and Q301 as a bench experiment. The circuit dissipates no load energy with J301 empty. Keep U305 and its decoupling regardless of shunt choice because R703 uses BR_3V3 to disable all bridges. Capture coasting, reversal, cutoff and logic-loss waveforms with a guarded fixture. Select a permanent clamp only after measuring energy, response, SOA and heat. Reject a configuration exceeding the [FIT0450 7.5 V operating ceiling](https://www.dfrobot.com/product-1457.html) at a driven motor. Do not rely on a nominal 6.64 V shunt threshold as proof.

## What to keep, finish or defer

### Battery and charging · sheets 01 and 02

**Keep the fuse, keyed input, master switch, physical motor cutoff and reverse protection.** The reference pack has a 10 A continuous rating and a 22 ±5 A overcurrent cutoff. Its protection cannot replace wiring protection or guarantee an orderly shutdown. The previous 8.80 A simultaneous-start estimate becomes about 8.91 A with the 47 kΩ proposal, using the same 6.6 V, 85% efficiency stress assumptions. This is below the intended drive-enable voltage and excludes switching peaks. Test before fixing wire, fuse, switch and connector ratings. [Tenergy 31005-06](https://power.tenergy.com/tenergy-li-ion-batterypacks-31005-06/)

**Keep U101 provisionally.** Q101/Q102 are common-source and can conduct in either direction when enhanced. Their 4.5 V resistance rating is not assured throughout low-pack operation from the controller's published gate-drive points alone. Check actual VGS, drop, hot SOA, reverse connection with USB present and inrush. Below the input UV threshold this path may also prevent charging. Document supplier-approved recovery. [LTC4365 gate drive](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC4365.pdf#page=10) · [CSD17576Q5B](https://www.ti.com/lit/ds/symlink/csd17576q5b.pdf#page=3)

**Keep onboard USB-C. The captured implementation cannot charge as drawn.** R205 holds U205 off, R212 pulls U206 nCE up only when REGN is live, and CC_3A, TEMP_OK and PATH_nFAULT have no complete permission path. Do not bridge those signals. Finish two staged hardware decisions with default-off behavior.

1. Require stable USB bias and a valid 3 A attachment, confirmed master off, pack present and a healthy pass path before enabling the input. Make master sensing and pack detection work with Pi and MCU off. A BAT_BUS voltage alone cannot prove a connected pack. Check the raw VBUS veto independently on both plug orientations, hot plug, source downgrade and dropout. [TUSB320LAI table 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12)
2. Then require valid charger input, REGN, temperature window and maintained upstream permissions before allowing charge. REGN depends on input detection, so using it as a prerequisite for the input eFuse would deadlock startup. Verify no early charge pulse during bias ramp or loss. Ensure no drive on cable removal without deliberate rearming. STAT high alone cannot indicate completion. Test the full cycle on the intended adapter. D+/D− detection can limit an unknown adapter to 500 mA despite CC advertisement, and regulation can slow the safety timer. [BQ25886 §§8.3.3–8.3.4](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=15)

**Keep U207's independent temperature window.** The pack lists 0–45 °C charging. The charger's warm range still allows charging. With the BQ25886 outer suspend corners, a fixed upper resistor and an NTC shunted to ground need a cold-to-hot resistance ratio of at least 5.48. The existing planning envelope gives only 4.94 before the shunt, which further compresses that ratio. This screen uses ±5% NTC and the earlier 40/50 °C interpolation for 45 °C. It is not a supplier tolerance guarantee. Confirm the actual curve, hysteresis and thermal lag with a simulator. [BQ25886 JEITA thresholds](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=9) · [Semitec 103AT](https://www.semitec-global.com/uploads/2022/01/P12-13-AT-Thermistor.pdf)

**Reject a blind charger substitution.** The [BQ25887](https://www.ti.com/lit/ds/symlink/bq25887.pdf#page=4) integrates balancing but needs a cell midpoint that the proposed protected pack harness does not expose. Retain the BQ25886 as a candidate pending written confirmation of common-port charging, balancing, 8.442 V maximum regulation, current, termination, factory NTC and recovery. A qualified charging module is worth reconsidering if it meets these same conditions plus isolation, physical fit and JLCPCB assembly. No such replacement was verified here.

### Motion and sensing · sheets 04–06

- **Keep U401 and U505.** Four timer pairs, four PWM outputs and independent current channels fit the planned STM32 mapping. Release PB3 from debug before enabling U505. The eight-channel receiver already handles measured 5 V inputs and partial power-down. Verify drive type, A/B order, counts, noise and unpowered behavior on all four motors. Keep SWD and bypass capacitors. [STM32 alternate functions](https://www.st.com/resource/en/datasheet/stm32f411re.pdf#page=48) · [74LVC541A](https://assets.nexperia.com/documents/data-sheet/74LVC541A.pdf)
- **Keep U501–U504 for the one-wheel test.** MODE grounded, 8.2 kΩ trip and 100 kΩ DIAG straps support PH/EN, level 2 regulation and latched faults with off-state diagnostics disabled. Scope wake, allow the 1 ms ready interval and verify a nominal 30 µs nSLEEP pulse stays strictly between 20 and 40 µs. Measure loaded starts on the worst floor surface before raising current. A [DRV8874](https://www.ti.com/lit/ds/symlink/drv8874.pdf) needs a different reference and disable scheme. It offers no demonstrated simplification under the separate wake and inhibit requirement. [DRV8243-Q1 §§6.5, 6.7.2 and table 7-11](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf)
- **Finish the direct A1 interface.** Both U601 enables are high. Test pads end the UART and spin paths. Identify the exact unit and cable, then provide keyed power and signal connections, filtered core power, separate motor return routing, safe default-off spin control and sequencing. The A1M8 v3 drawing specifies 1.25 mm kit wiring. The 2 mm PH estimate is no basis for a footprint. Software must coordinate spin with the MCU because the USB SDK uses DTR. [Slamtec interface](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2&modificationDate=1677786044000&version=1#page=10) · [SDK](https://github.com/Slamtec/rplidar_sdk#start-spinning-motor)
- **Keep UART3 and UART5.** GPIO4/5 and GPIO12/13 match [BCM2711 alternate functions](https://datasheets.raspberrypi.com/bcm2711/bcm2711-peripherals.pdf#page=78). Disable the [legacy GPIO motor driver](../../src/amir_hardware/config/hardware.yaml) before connection. Its pins include 5, 12 and 13. Test both ports together at boot, including 115200 baud for A1. Keep the IMU footprint optional. For first motion tests, omit U602, C602/C603 and R602/R603 as a group if unused, and define unused MCU pin states.
- **Retain discrete buck candidates for now.** The [TPSM63606](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) integrates magnetics and bootstrap circuitry but still needs external filtering and thermal validation. Its 6 A rating alone cannot establish low-pack headroom, stability with this capacitance, or energy handling. Compare actual landed area, heat and assembly cost once the rails are re-specified.

## Release sequence

| Order | Evidence required to advance | Existing checks |
| --- | --- | --- |
| 1. Revise on paper | Select slow-input-compatible logic, update ADC networks and startup limits, close Pi/A1 supply margins and define charge permissions. Obtain pack and connector drawings. Rerun ERC and net checks against the new topology. | P1, P4, P5, E3, C1, C4, L1 |
| 2. Prove one channel on a separate current-limited fixture | Measure signed counts, starts, current, heat, wake, all inhibits and cutoff delay. Start unloaded with a physical cutoff, then apply controlled load. Use a battery simulator for charging. Keep this draft unpowered. | E1, E2, E4, P2, P3, B1, C3 |
| 3. Validate system and fit before layout | Check combined startup and braking, power-off backfeed, shutdown reserve, loop response, mated plugs and thermal clearance. The 65 × 84 mm outline and 40 mm bay are placeholders. Fit full-height parts and cables in a mock-up. | B2, P6, M1–M5 |
| 4. Release separately | Reconcile BOM, supplier codes, footprints, exposed pads, STEP fit, placement and orientation. Bench-test actual hardware and the entire charge cycle before floor operation. | J1, F1, C2, L2, S1–S4 |

## Reproduce the review

From the repository root with Python 3 and KiCad 10, run

```sh
python3 hardware/check_rev_a.py
python3 hardware/kicad/review_rev_a.py
```

The [review script](review_rev_a.py) invokes the existing ERC and netlist checks, then evaluates the saved A.0 circuit. KiCad 10.0.8 reported zero violations. All 45 planned pins matched. This is static analysis. The script prints adverse margins even when connectivity checks pass. It does not run SPICE, control hardware or release a board.

The netlist has 257 candidate placements, 73 supplier codes and 43 bare pads. Sixteen quantities differ from the [planning CSV](../rev-a-pcba.csv), including two adjustable supervisors instead of one and 53 instead of 34 resistors at 10 kΩ. At unchanged snapshot unit prices the captured material is about **$75.97 per board**, before unfinished circuits, PCB and assembly. The earlier five-board estimate is unsuitable for ordering. No live JLCPCB availability was confirmed for proposed replacements.
