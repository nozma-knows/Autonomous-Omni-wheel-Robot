# AMIR Rev A | Electrical design review

> **A.0 baseline.** The [Rev A.3 battery specification](battery-and-charging.md) supersedes the charge voltage and pack choices below. See also the [A.1 engineering notes](kicad/rev-a1.md) and [pin plan](rev-a1-pins.csv).

[76-line placement estimate](rev-a-pcba.csv) · [Signal assignments](rev-a-pins.csv) · [Offline calculator](check_rev_a.py) · [Verification record](phase-7-checks.csv)

**Status · [KiCad Rev A.0](kicad/README.md) drafted for review. Hold purchasing, layout and battery charging.** This is a design calculation for the Pi 4B, the four FIT0450s and direct A1. No measurements on this new circuit exist yet. The stock and price snapshot is from December 22, 2026. Component references below are manufacturer numbers. The CSV records package, vendor number, quantity, assembly method, price and source for each line.

## 4. Replacement validation

| Function | Rev A choice | Quantity for 5 boards / stock | Consequence |
|---|---|---:|---|
| Wheel drive | [DRV8243HQRXYRQ1](https://jlcpcb.com/partdetail/C3040833) | 20 / 34 | Hardware variant, 14-pin VQFN-HR. Replace the DRV8874 symbol, land pattern, current network and startup sequence. |
| Watchdog | [STWD100NXWY3F](https://jlcpcb.com/partdetail/C1852782) | 5 / 33 | SOT-23-5 with fixed timing. Replace TPS3431 timing and enable circuitry. Confirm WNX marking. |
| USB input | [TPS259472LRPWR](https://jlcpcb.com/partdetail/C2870148) | 5 / 45 | Latching current limiter with voltage clamp. Redraw the TPS259470L protection block, including OVCSEL and PG pins. |

### Drive and safe startup

Use [TI DRV8243-Q1](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf) sections 6.5, 6.7.2 and 7.3. The 4.5–35 V operating range and logic thresholds accommodate nominal 6 V and 3.3 V control. Connect MODE to ground for PH/EN, SR via 22 kΩ, DIAG via 100 kΩ for latched faults with off-state diagnostics disabled, and ITRIP via 8.2 kΩ for the 1.18 V setting. All strap resistors go to ground. Verify these at wake. EN low brakes an enabled motor. DRVOFF high disables both outputs.

1. Hold all DRVOFF inputs high by default. Pull common nSLEEP low at reset. Keep PWM zero. Hold the [SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) clear until the [TPS3808G33](https://www.ti.com/lit/ds/symlink/tps3808.pdf) releases reset and all enables are valid. Tie D and preset high. Use Q for PA3 feedback and the gate of Q702. Its open drain drives DRVOFF with a 10 kΩ pull-up to BR_3V3. Complementary Q goes to a test pad. Check power sequencing and fanout before connecting motors.
2. PC5 controls nSLEEP independently of the latch. Raise it after VM is good. Each nFAULT must go low during wake. Wait for all four and the 1 ms ready interval, then issue one nominal 30 µs low reset pulse on PC5. Verify the pulse exceeds the 20 µs reset filter bound and stays below the 40 µs sleep threshold on every bridge. Require four high nFAULT returns. Timeout, missing acknowledgement or a stuck line keeps propulsion disabled.
3. Keep each fault separately readable with a 10 kΩ pull-up. Combine all four with reset healthy, watchdog healthy, PC5 high, battery healthy, cutoff closed, drive power good and USB absent through 3.3 V AND gates. Any false condition asynchronously clears the latch. Only a new rising PC12 arm edge after explicit permission and a fresh command may set it. Keep PC12 low during transitions. Verify propagation and brownout behavior with the motor supply active and 3.3 V absent. Never mask nFAULT while driving. Disarm on stale commands by dropping PC5. Require a full wake and arm sequence on recovery.
4. [ST watchdog](https://www.st.com/resource/en/datasheet/stwd100.pdf) tables 5 and 7 and figure 13 specify the X timing option, 71–142 ms, nominal 102 ms, and N open-drain output. JLCPCB's generic description mentions 3.4 ms. Verify the exact suffix and measured timeout. Tie EN low, pull WDO up to 3.3 V and toggle PB0 every 20 ms only from a healthy control loop. WDO clears the latch independently of firmware. A periodic watchdog output must never restart drive. First software command timeout target is 100 ms. Measure total stopping distance including coasting.

**Per-wheel feedback.** IPROPI can clamp as high as 5.5 V. Fit 3.90 kΩ to ground and a 100 kΩ over 100 kΩ ADC tap, giving 3.825 kΩ effective sense resistance and at most about 2.78 V at the ADC under divider tolerances. Check unpowered injection, ADC settling and PWM sampling. Use a long acquisition interval or buffer if needed. Avoid adding capacitance directly to IPROPI without recalculating current-loop delay.

TI equation 2 gives 1.18 × 3070 / 3825 = **0.947 A nominal per wheel**. With threshold high, 1% resistors and 5% sense error the static estimate reaches 1.109 A. Switching overshoot and temperature still need testing. This replaces the old 1.5 A example. The [motor](https://www.dfrobot.com/product-1457.html) may need more starting torque on carpet. Measure this on one loaded wheel before changing the limit. Do not size for sustained four-wheel stall.

## 5. Battery selection

**Use [Tenergy 31005-06](https://power.tenergy.com/tenergy-li-ion-batterypacks-31005-06/) as the mechanical and power reference.** The flat protected 2S2P pack is 7.2 V, 7 Ah, 50.4 Wh, 10 A continuous, 194 g and 73 × 70 × 20 mm. The extra capacity over the preliminary 5–6 Ah target fits the existing envelope. The standard bare-lead price was $89.99. The similarly numbered square 31007-06 is 37 mm thick.

Orient 70 mm across the 106 mm support gap and 73 mm fore-aft. This leaves 18 mm on each side of the pack before the tray. The 85 × 90 × 25 mm placeholder has 15 × 17 × 5 mm total nominal spare space. Check wrapped tolerances, cable exit, restraint, fuse, plug access, chassis flex and ground clearance with a dummy pack.

**Supplier release conditions.** The stock SKU has bare leads. Request factory fitting of a cell-coupled [Semitec 103AT-2](https://www.semitec-global.com/uploads/2022/01/P12-13-AT-Thermistor.pdf) or documented equivalent and the harness below. Obtain the customized part number, drawing, NTC curve, discharge curve, wire ratings, BMS trip/recovery behavior, balancing method and written compatibility with common-port 2S charging at 8.4 V nominal, 8.442 V charger upper tolerance, about 1 A and 0.10 A termination. Protection alone does not establish balancing. If unsupported, change pack or charger and repeat the review. Never bypass the BMS, substitute a fixed resistor for temperature sensing or open the pack.

## 6. Power and protection

### Distribution

| From | To | Control |
|---|---|---|
| Pack protected output | Near-pack fuse → XT30 → opposed pass FETs → protected bus | Remains connected for charging. Unplug both USB and pack for service. |
| Protected bus | Master switch → logic buck → Pi feed, A1, encoders, local 3.3 V | Master off isolates operating loads. Check Linux shutdown before switching off. |
| Master output | Independent DC cutoff → motor buck → four bridges | Sense the switched input as well as motor power good. Opening the cutoff must clear the latch and leave logic running. |
| USB-C | Input protection → BQ25886 → protected bus on BAT | Only with master off. Decouple SYS locally. Carry no drivetrain current through SYS. |
| Raw VBUS | Separate USB control supply and isolated presence signal | Inhibit travel upstream of any charger fault or current negotiation. |

**Pack path.** Start with a [Littelfuse 0297010.WXNV](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/automotive-fuses/blade-fuses-shunt/mini/297/0297010-wxnv) 10 A MINI fuse and [FHMS201](https://www.littelfuse.com/assetdocs/sealed-in-line-ato-mini-fuse-holder-datasheet?assetguid=922e9907-2e64-4a9e-96d4-5985505920e6) holder. Verify time-current curve, interrupt capacity, temperature derating and every downstream wire under faults. Add branch fusing if needed. The fuse protects wiring and cannot enforce a precise 10 A operating ceiling.

Use [LTC4365](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC4365.pdf) with two back-to-back [CSD17576Q5B](https://www.ti.com/lit/ds/symlink/csd17576q5b.pdf) FETs. Initial independent 0.5 V divider targets are 5.5 V UV (100 kΩ / 10 kΩ) and 9.16 V OV (173.2 kΩ / 10 kΩ). Check leakage, hysteresis, inrush, minimum gate overdrive at low battery, reverse insertion with USB present, and charging through the pair. The FET's 4.5 V resistance specification requires proof of gate drive. Hold if unavailable. Verify the protected-side SMBJ9.0A pulse rating and clamp against all downstream limits. Below UV lockout onboard recovery may be blocked. Inhibit charge on missing pack or pass-path fault and use only supplier-approved recovery.

**Battery monitoring.** PC4 uses switched 20 kΩ over 10 kΩ with 10 nF. Read against calibrated VDDA. First warning target is 7.2 V loaded. Request a controlled stop and shutdown before propulsion trips. A separate TPS3808G01 on 162 kΩ over 10 kΩ gives approximately 6.97 V nominal hardware drive inhibit. Check divider and threshold corners, inrush sag, shutdown reserve and filtering. The master switch still needs to be turned off after shutdown. Re-evaluate if the cutoff wastes capacity or causes nuisance trips.

### Converters

Use two [TPS56837](https://www.ti.com/lit/ds/symlink/tps56837.pdf) stages, each with 10 kΩ MODE for 500 kHz and nominal 7.2 A valley protection. Follow tables 6-1 and 7-2, including the next higher voltage row for the motor rail. Keep switching loops separate and compact.

| Stage | Feedback upper / lower | Nominal | Inductor | Feed-forward starting value |
|---|---|---:|---|---:|
| Logic | 73.2 / 10 kΩ | 4.992 V | [Sunlord MWSA1004S-3R3MT](https://jlcpcb.com/partdetail/C408483), 3.3 µH, 11 A RMS, 16 A saturation | 150 pF |
| Drive | 90.9 / 10 kΩ | 6.054 V | [Sunlord MWSA1004S-4R7MT](https://jlcpcb.com/partdetail/C408484), 4.7 µH, 9 A RMS, 13 A saturation | 100 pF |

Per buck start with two 22 µF 25 V X7R ceramics on each side, 100 nF VIN bypass and 100 nF bootstrap. Check effective capacitance under bias, ripple, soft start, hot saturation, loop response and interference from bridge capacitors. At 98% duty the ideal drive minimum is 6.18 V before losses. Validate at the converter pins. Allocate 4.5 A logic peak including 3 A Pi allowance, 1 A A1 startup allowance and 0.5 A other loads. Measure all three. The [TLV75533P](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) dissipates about 0.25 W at 150 mA. Keep MCU and Pi 3.3 V separate.

Feed both Pi 5 V contacts and multiple grounds via a dedicated [TPS259470A](https://www.ti.com/lit/ds/symlink/tps25947.pdf) with reverse blocking. Initial 769 Ω ILM gives about 4.34 A nominal and 33.3 kΩ over 10 kΩ gives 5.20 V nominal OVLO. Validate worst-case trip range versus regulator and Pi limits, and measure minimum voltage at the Pi during boot. Allow for up to 135 mV eFuse drop at 3 A plus connector losses. Reject the header feed if voltage or contact temperature fails. Auto-retry of Pi power must never restore motion. Prohibit parallel Pi USB-C power.

**Braking energy.** Start with 470 µF / 16 V plus one 22 µF and 100 nF per bridge. The 470 µF alone stores only about 4.6 mJ more between 6.054 and 7.5 V. Budget a test shunt across the motor rail using a [TLV3012](https://www.ti.com/product/TLV3012), separate motor-side [3.3 V bias](https://www.ti.com/lit/ds/symlink/tps709.pdf), 43 kΩ over 10 kΩ sense, 1 MΩ positive feedback, [CSD17308Q3](https://www.ti.com/lit/ds/symlink/csd17308q3.pdf) and external 1 Ω pulse load. Nominal turn-on is about 6.64 V, roughly 44 W instantaneous. Use a rated, guarded bench load. Determine actual pulse energy, FET safe operating area, response time, failure behavior and thermal mounting before choosing a chassis resistor. Scope coast, reversal, cutoff and loss of logic power. Hold floor testing until transients stay within motor and electronics limits.

### Runtime and reserve

These are planning cases, with 90% converter efficiency and 60–80% usable energy from 50.4 Wh. Usable capacity depends strongly on sag and the proposed early cutoff. No runtime has been measured.

| Case | Logic at 5 V | Motor average per wheel at 6 V | Pack demand | Estimated runtime |
|---|---:|---:|---:|---:|
| Stationary | 1.5 A | 0 A | 8.3 W | 3.63–4.84 h |
| Mapping | 2.2 A | 0.35 A | 21.6 W | 1.40–1.87 h |
| Sustained heavy motion | 3 A | 0.70 A | 35.3 W | 0.86–1.14 h |

Simultaneous start at 6.6 V on the converter inputs, 85% efficiency, 4.5 A logic and four high static limits gives **8.80 A**. This stress case extends below nominal drive inhibit. Only 1.2 A remains to the pack's continuous rating before dynamics. Record pack-side current, minimum voltage, pulse duration and heat. Reduce limits or stagger starts if necessary. Stop if the measured load exceeds supplier ratings.

### Plug-in charging

**First supported supply target · 5 V USB-C advertising 3 A.** Use a full USB 2.0 cable and a wall adapter with a compatible charging signature. No PD request, dock or onboard USB source mode. For Rev A, inhibit on default or 1.5 A advertisement. This deliberately limits supply compatibility until a second input-current setting is validated.

- **Detection.** The [TUSB320LAI](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf) uses dedicated TPS70933 bias from VBUS. Set PORT low, ADDR open, EN_N low and VBUS_DET through 470 + 430 kΩ. Protect CC1, CC2, D+ and D− with [TPD4E05U06](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf). Pull OUT1/OUT2 to USB logic supply and decode both low for 3 A only after startup and valid attach. Keep VBUS presence sensing independent. Isolate unswitched signals to avoid back-powering either side. Test both orientations, dropout, advertisement downgrade and hot plug.
- **Input protection.** [TPS259472L](https://www.ti.com/lit/ds/symlink/tps25947.pdf) uses open OVCSEL for the nominal 5.7 V clamp. The specified threshold spans 5.25–6.2 V. Provide independent margin checks for all exposed pins. Leave ITIMER open for fastest current response. Start ILM at 1.30 kΩ (about 2.56 A) and tune dV/dt for measured inrush. Hold EN low until the source is qualified and the robot master is off. Check maximum source draw including bias and transient currents. A clamp has limited dissipation and cannot tolerate sustained high input indefinitely.
- **Boost charger.** Follow [BQ25886](https://www.ti.com/lit/ds/symlink/bq25886.pdf) sections 8.3 and 9.2. Disable OTG. VSET open targets 8.4 V. Use 499 Ω ILIM (2.22 A nominal), 3.90 kΩ ICHGSET (1.02 A nominal), [1 µH shielded inductor](https://jlcpcb.com/partdetail/C285734) rated 6 A with 7 A saturation, 47 nF BTST and 4.7 µF REGN. Target at least 1 µF effective VBUS, 10 µF minimum PMID/input, 10 µF BAT and 44 µF SYS. Check biased capacitance and USB attach capacitance, not just printed values. Preserve D+/D− detection. The charger's 500 mA unknown-adapter limit can override CC capability.
- **Temperature and charge enable.** Pull active-low CE up by default, overriding its internal pull-down. Permit charging only with valid pack, power path, temperature, USB qualification and load isolation. Tie the cell-mounted 103AT-2 to TS with 5.23 kΩ from REGN and 30.1 kΩ in parallel with the thermistor to ground. The default TI hot suspend point of 60°C is too high for Tenergy's 0–45°C charge range. Add a separate [LM393LV](https://www.ti.com/lit/ds/symlink/lm393lv.pdf) window on TS, referenced to REGN. Two 10 kΩ resistors set 1/2. A 10 kΩ upper and 20 kΩ lower set 2/3. Permit only inside that window, roughly 12–38°C nominal. Qualify comparator supply, REGN and pack presence separately so a floating output cannot grant permission. The offline check assumes ±1% resistors, ±5% NTC resistance and comparator threshold error of ±0.5% of REGN. It uses linear interpolation between 40 and 50°C for a 45°C estimate. Verify actual offsets, NTC tolerances, hysteresis, sensor placement, startup, shorts and opens with a simulator before a pack. Do not enable a real charge until this passes.
- **Indicators.** Amber steady for charging and flashing for fault via STAT. Green requires stable completion, input good, valid battery and enabled charging. STAT high can also mean disabled. Test the blink discriminator and prevent false green during startup and faults. Final timing and discrete gate counts depend on the schematic.
- **Time.** At nominal current the adapter must supply about 1.91 A at 5 V and 90% efficiency near full voltage. The 7 Ah model gives 6.84 h ideal plus 15–30% taper allowance, approximately **7.9–8.9 h** from empty. Verify normal termination before the 12 h nominal safety timer. At 500 mA input, the optimistic near-full pack current is only 0.27 A. Reject that pairing for a normal full cycle. Keep all safety timers enabled.

## 7. Connectors and passive selection

| Route | PCB end and cable | Fit or release check |
|---|---|---|
| Battery | Amass XT30PW-M30.G.Y and matched shrouded female pack end. Separate JST B2B-PH-K-S with PHR-2 thermistor lead. | Use manufacturer-terminated short 16 AWG power leads if approved. Key temperature separately. Verify polarity and retention. |
| Switches | Two WJ500V-5.08-2P loops, one each for master and propulsion. [Carling V1D1S00B-AZC00-000](https://www.digikey.com/en/products/detail/carling-technologies/V1D1S00B-AZC00-000/16420744) is a 20 A DC rocker candidate for each, with insulated terminations. | Confirm DC interrupt, capacitive inrush, strain relief, panel depth and emergency reach. This is a prototype cutoff, not a certified E-stop. Third terminal is for the guarded shunt test load. |
| Wheels ×4 | [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) B2B-XH-A / XHP-2 motor and B4B-XH-A / XHP-4 encoder. Use SXH-001T-P0.6 contacts with compatible insulation. Start at 22 AWG motor and 26 AWG encoder. | Verify actual factory connectors and polarity before footprints. Each corner has a twisted motor pair and separate 5 V, GND, A, B. Keep leads away from rollers. |
| A1 | Use the actual keyed factory mate once identified. A [PH seven-way](https://jlcpcb.com/partdetail/C157981) is priced only as the board end of a replacement pigtail. | [Slamtec](https://bucket-download.slamtec.com/8e7a1f4490a235717b43fccaf7dcae325dda7dc8/LD108_SLAMTEC_rplidar_datasheet_A1M8_v2.1_en.pdf#page=10) describes different interfaces. Confirm label, pitch, orientation, voltage levels, separate returns, spin polarity and current before fitting anything. Never assume the 2 mm PH header mates. |
| Pi 4 | XUNPU FH2.54-09-20PZS 2×20 female, underside. Pin 1 and header orientation marked on both faces. | Measure connector engagement, Pi USB/Ethernet height and step around tall parts. Include standoffs, insulation and airflow in the 40 mm bay. Taller socket or board cutout may be required. |
| USB and debug | GCT USB4105-GF-A on chassis edge. SWDIO, SWCLK, NRST, ground and 3.3 V reference on labeled test pads. | Check shell anchors and plug reach. No USB adapter or dock. Keep LiDAR and debug accessible without pulling the pack. |

Use 1% 0603 signal resistors unless tighter tolerances prove necessary. Place local 100 nF bypass capacitors at each supply group and each bridge. For [STM32F411RET6](https://www.st.com/resource/en/datasheet/stm32f411re.pdf) include 4.7 µF on the single VCAP_1, analog filtering, reset, defined BOOT0, VBAT routing and SWD access. Initially use the internal oscillator subject to UART error testing. Check both UARTs for framing errors and validate MCU message integrity checks. Include two 4.7 kΩ I²C pulls if the IMU is populated. Confirm individual ESD, pull and filter values with the real harnesses. The CSV budgets quantities before an electrical rules check. Reconcile every reference designator, NC pin and passive with the schematic before ordering.

### JLCPCB five-board estimate

Run `python3 hardware/check_rev_a.py` from the repository root. It reads the dated CSV locally and checks part numbers, quantities, pins, the current model and temperature-divider corners. Run with assertions enabled. No network, ROS or hardware is required.

| Five identical boards, USD | Estimate |
|---|---:|
| 275 placements per board, including optional IMU | $373.78 |
| Standard setup and single SMT-side stencil | $33.77 |
| 68 feeder loads | $104.04 |
| 4,410 SMT joints, 415 manual joints and manual labor | $17.44 |
| Estimated 75 leadless inspections | $36.75 |
| **Components and assembly, calculated before rounding** | **$565.79 total · $113.16 each** |

Use [Standard PCBA](https://jlcpcb.com/help/article/pcb-assembly-price) because the Type-C detector and optional IMU require it. Each price uses the public tier for five times the estimated quantity, with unique SKUs consolidated. All 76 lines covered the nominal run at the snapshot, before attrition, minimum buys or reservations. Expect factory manual placement of the underside header and through-hole connectors. Recheck tall parts, polarity and X-ray classifications in the quote.

Exclude bare PCBs, optional fixtures ($16.42 for two if required), packaging, freight, taxes, attrition, spares, pack, custom leads, switches, fuse, external brake load, Pi, A1, wheels and mechanical parts. A second SMT side or connector changes will change the estimate. The stock snapshot is not an order file. Recheck public inventory and the assembled quote after schematic and placement export.
