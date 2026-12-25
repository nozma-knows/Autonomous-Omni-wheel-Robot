# AMIR Rev A.3 component consolidation review

23 December 2026 · Decision record for the next schematic revision · Rev A.2 remains the electrical baseline

**Keep the four motor bridges. Try one quad voltage monitor on the robot supply. Keep the USB-powered monitors separate for this revision.** The most urgent electrical issue is whether the LiDAR monitor can release at the lowest valid operating voltage. The most urgent sourcing issues are the USB-C detector and encoder buffer.

**Historical trial.** The [subsequent A.3 schematic](../../rev-a3.md) uses a different combination of changes. The counts and diagrams below describe the earlier trial only. Preserve the [A.2 holds](../../rev-a2.md), including R803 and R814 absent, J901–J905 open, a qualified external J301 load, pack approval and scanner harness verification. Do not fabricate or energize the study.

## Board overview

Open the [interactive block diagram](board-diagram.html) and select a schematic sheet to see its ICs, connectors and supporting parts. The count menu switches between ICs, all parts except passives and all fitted parts. Print the page to include all nine subsystem descriptions. The [IC guide](ic-guide.csv) groups the exact part numbers by function and compares A.2 quantities with the proposed A.3 quantities.

## What the comparison buys

The full trial retains all functions, 118 test pads and both charge omissions. It changes 39 fitted positions into 14. The 397 → 372 result includes a reduction from 51 to 44 ICs. It would add seven distinct order codes. Use it to evaluate placement and routing, without setting a part-count target.

| Trial change | Fewer placements | Approximate courtyard area recovered, mm² | Decision |
|---|---:|---:|---|
| Replace two series current-setting pairs | 2 | 8.6 | First change to draft |
| Combine USB inverters in pairs | 4 | 51.6 | Try within each signal group |
| Combine logic inverters | 2 | 25.8 | Conditional on routing |
| Regroup drive and scanner AND gates | 2 | 46.7 | Static logic verified, timing open |
| Package eight encoder resistors in two arrays | 6 | 11.6 | Only if clean at the receiver |
| Combine four robot monitors and simplify dividers | 9 | 53.6 | Highest priority electrical trial |
| **Total** | **25** | **about 198** | **Upper estimate before extra filtering** |

Area uses bounding rectangles from the 85 × 75 mm KiCad study and representative KiCad library courtyards. The estimate sums both faces. It does not establish a smaller outline. Assumed widths × heights in mm are 2.96 × 1.46 for 0603, 4.10 × 3.40 for SOT-23-5/6, 2.90 × 2.20 for SC70-6, 7.70 × 5.50 for TSSOP-14, 3.10 × 3.70 for the resistor array and 5.26 × 5.26 for the RGP quad. Verify exact manufacturer patterns, thermal pads and assembly limits. Retain one local 100 nF bypass per replacement package. Four extra sense filters alone would bring the projection to 376.

### Assembly and sourcing

The [dated JLCPCB comparison](sourcing.csv) covers all 84 existing order codes plus alternatives. A five-board quantity screen using each public part page's listed overseas stock and USD tier gives $91.07 per A.2 board and $88.87 for the full trial, a saving of about $2.19 using unrounded totals. The remaining two adjustable singles move to a more expensive tier. These are theoretical material costs including the listed prices for scarce parts. Excludes setup, placement, attrition, minimum orders, X-ray, fabrication, freight and any design changes to accommodate substitutes. The earlier $90.89 estimate used a different stock and pricing snapshot. Check actual BOM matching and two-sided assembly with JLCPCB before freezing lands. No order or upload was made.

| Position | Snapshot for five boards | Alternate to evaluate |
|---|---|---|
| U203 · [TUSB320LAIRWBR](https://jlcpcb.com/partdetail/C132554) | 0 of 5 needed | [TUSB320IRWBR C80170](https://jlcpcb.com/partdetail/C80170) listed 2,964. Compare [enable and power-up timing](https://www.ti.com/lit/ds/symlink/tusb320.pdf#page=4) to [LAI pin 11](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=3). Verify the grounded enable strap, dead-battery attach, 900 kΩ sense, startup, 3 A decoding and both cable orientations. HAI uses opposite enable polarity. |
| U505 · [74LVC541APW,118](https://jlcpcb.com/partdetail/C6093) | 2 of 5 needed | [SN74LVC541APWR C113281](https://jlcpcb.com/partdetail/C113281) listed 15,346. [TI](https://www.ti.com/lit/ds/symlink/sn74lvc541a.pdf) supports 5.5 V inputs and partial power down. Compare pin mapping, disabled outputs and permitted edge rates to the [Nexperia Schmitt inputs](https://www.nexperia.com/product/74LVC541APW). Scope the real harness before substitution. |

Neither alternate is included in the trial. Substituting both at listed prices would add about $3.73 per board to either case before any circuit changes. All other baseline codes covered the raw five-board quantity in this snapshot. Check availability again, especially U501–504 with 28 listed against 20 needed. Stock is neither reserved nor guaranteed.

## Why monitor voltage at all?

A regulator tries to hold a voltage. A supervisor changes a hardware signal when the voltage crosses a threshold and usually delays re-enabling the load. For example, if starting four wheels pulls down the battery while the Pi is rebooting, the drive latch must clear even if no software is running. Once voltage recovers, it still takes a fresh arm edge to allow movement. A pack BMS protects cells at its own limits. It cannot see a disconnected motor switch, a missing brake resistor or a sagging scanner feed.

The nine [TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf) devices do different jobs. Five run from robot 3V3 and four from USB_3V3. Cross-connecting those supplies would defeat off-state charging isolation.

| Device | What it actually qualifies | Disposition |
|---|---|---|
| U102 | SYS_IN above about 6.76 V. Clears the drive latch if battery voltage sags. Does not shut down Linux. | Quad channel 1. Keep battery ADC for advance warning. |
| U103 | MOT_IN present downstream of the physical cutoff. The [converter PG output](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=16) can float high when input disappears. | Quad channel 2. Keep J103 and measure stored-energy decay. |
| U309 | BR_LOAD voltage through the external brake load at arming. This is only a presence screen. | Quad channel 3. A wrong value, short or later disconnection can escape detection. |
| U902 | A1_CORE after the scanner switch and bead. Converter PG only sees the upstream supply. | Quad channel 4L. Recalculate release margin below. |
| U402 | Holds NRST low on weak controller power. NRST also gates drive, spin and the battery ADC. | Retain dedicated reset. Internal MCU brownout alone needs proof of equivalent external timing and state. |
| U801 | USB bias present and both CC outputs indicating 3 A continuously for about 0.57 s. | Keep. A startup glitch must not qualify a weak source. |
| U802 | Checks raw pack voltage through D801 and shares PATH_nFAULT with U101. | Keep. An energized charge bus alone does not prove pack presence. Verify the independent seated contact. |
| U804 | Checks REGN, the charger bias used by the temperature circuit, near 4.09 V. | Keep until bias and power-good behavior through startup and faults is measured. |
| U809 | Delays green indication roughly 5.7 s after a charging state was observed and STAT goes high. | Advisory only. Could go if the full indicator requirement changes. Keep for this review. |

**Why six packages instead of the earlier four-package proposal?** The four robot measurements have separate outputs, equal nominal 20 ms release delays and a shared supply. The USB functions have different timing and reset requirements. U801 and U809 use independent reset gating. The [TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf) has only one manual-reset input, on channel 1. A second quad covering U801/U802/U804 would still need U809, a new threshold divider and a redesigned delay. With 100 nF, equation 8 gives about 414 ms instead of 570 ms. Concentrating source, pack and bias vetoes on one device adds shared failure risk. Defer the second quad. U706 and U808 also stay separate because they use different supplies.

### Proposed robot monitor and a startup risk

Evaluate **TPS386000RGPR, C702221**, open drain, with separate pull-ups on BAT_OK, CUTOFF_OK, LOAD_SENSE and CORE_OK. Preserve U402 and the independent [STWD100X](https://www.st.com/resource/en/datasheet/stwd100.pdf) watchdog. Its typical 102 ms timeout is much shorter than the quad's roughly 600 ms. Keep all four CT pins open for nominal 20 ms release. Tie unused MR to a defined high, keep SENSE4H inactive per TI, define WDI and leave unused WDO isolated. Check low-bias output validity and the grounded thermal pad. Keep dividers at the sense pins and load traces away from switch nodes. Evaluate local input filters against fault delay.

| Sense | A.2 nominal falling | Trial divider, upper / lower | Trial falling range | Trial maximum rising |
|---|---:|---|---:|---:|
| SYS_IN | 6.764 V | 160 kΩ / 10 kΩ | 6.529–7.082 V | 7.258 V |
| MOT_IN | 4.455 V | 100 kΩ / 10 kΩ | 4.229–4.578 V | 4.691 V |
| BR_LOAD | 4.455 V | 1 kΩ / 100 Ω | 4.231–4.575 V | 4.689 V |
| A1_CORE | 4.860 V | 110 kΩ / 10 kΩ, both 0.1% | 4.727–4.873 V | 4.994 V |

**U902 can prevent a valid scanner startup.** A.2's worst-case rising threshold screens at 5.261 V. The [existing power budget](../../rev-a2.md#pi-and-scanner-power) gives approximately 5.106 V minimum at the board sense node before the assumed 60 mV cable drop, or 5.046 V at the scanner. These extremes may not coincide, but release is not guaranteed. The trial gives about 112 mV static margin at the board. Its falling threshold is below the provisional 4.9 V scanner minimum. Treat CORE_OK as a sequencing signal only. If continuous undervoltage protection at the scanner is required, set a separate load-side requirement and redesign the window. Test rising and falling ramps, spin inrush and communication dropout at both ends of the actual harness.

Calculations use Vtrip = Vref × (1 + Rtop/Rbottom) ± 25 nA × Rtop. For rising edges include maximum hysteresis. A.2 uses 405 mV ±2%, up to 3% hysteresis. The quad uses 396–404 mV and up to 10 mV hysteresis. Resistor tolerances include an assumed 60 °C shift at 100 ppm/°C for 1% parts or 25 ppm/°C for precision parts. This extends the A.2 battery calculation with drift. Bounds exclude board leakage, noise and additional dynamic drops. Measure cutoff response and verify adequate restart reserve under sag. Inject loss of the quad supply and a stuck-high output while the bridges are unloaded. A shared open-drain failure could make multiple pull-ups appear healthy. Keep the separate cutoff, independent drive disable, reset and watchdog.

For count reconciliation replace U102/U103/U309/U902 and their four local bypass capacitors with one quad and one bypass. R111–113 become one 160 kΩ part, retain R114. R914–916 become the precision pair. Preserve all output pull-ups. The exact retained capacitor references in the ledger are bookkeeping choices pending placement.

## Remaining decisions by circuit

### Drive, control and development

- **Four wheel channels.** [E2](../../../phase-7-requirements.md) calls for independent drive, current limits, feedback and fault reporting. The [DRV8411A](https://www.ti.com/lit/ds/symlink/drv8411a.pdf) has two current outputs, one fault pin per pair and automatic retry. It lacks the existing dedicated DRVOFF path. Two chips would require independent fault detection and new hardware inhibition. At 1 A per motor, a simple I²R comparison gives 0.80 W per dual package versus about 0.085 W per [DRV8243H](https://www.ti.com/lit/ds/symlink/drv8243-q1.pdf) at the quoted typical resistances. Different data-sheet conditions, switching, duty cycle and temperature limit that comparison. Two HTSSOP courtyards would save only about 16 mm² over four draft RXY packages before the added circuitry. Five DRV8411APWPR were listed against ten needed. Retain the four singles and test one loaded wheel at the proposed 0.967 A nominal limit before committing. Check torque, current accuracy, startup peak and four-channel heating. The 12 A figure is a peak rating.
- **Wheel passives.** Keep the eight 10 kΩ enable/direction pulls despite driver internal pulls until leakage, reset and noise margins are known. Keep independent current programming, ADC scaling, fault pull-ups and local bulk/bypass parts. Evaluate two isolated [YC164-FR-07100RL arrays](https://jlcpcb.com/partdetail/C136838) for R510/511/521/522 and R532/533/543/544 at U505. The current placements span the chassis connector edges. Keep discrete series resistors if arrays worsen return paths, edge timing, crosstalk or serviceability. Verify resistor pairing and package land pattern. Avoid commoned networks.
- **MCU and sensors.** Keep the STM32F411, its regulator capacitors, boot biases, diagnostic LED, reset and debug access. Four hardware encoder timers and four PWM channels are already allocated. Check PB3 debug release, signed counts, ADC settling and off-state currents. Keep the 5 V tolerant encoder buffer given measured 5 V levels. Keep the LSM6DSO and its local decoupling. Verify axes, vibration and timing before using IMU data in navigation.
- **Buffers and connectors.** Keep U601/U603/U905. A TSSOP-14 [SN74LVC125A](https://www.ti.com/lit/ds/symlink/sn74lvc125a.pdf) replaces two dual packages but its 42.35 mm² courtyard exceeds their combined 25.65 mm² plus one 4.32 mm² bypass. The board needs five buffered channels with separate enable conditions. Keep the Pi interface, four motor and four encoder plugs, J906 crossover, five open service links, SWD, serial and all test pads. Verify the A1M8 pinout and spin polarity, connector access and J601 orientation for the actual variant. Remove the upper shelf for debugging.

### Logic and interlocks

- Pair U204/U208, U805/U807 and U702/U903 into **three [SN74LVC2G14DCKR](https://www.ti.com/product/SN74LVC2G14/part-details/SN74LVC2G14DCKR)** devices. The first two use USB_3V3, the last uses 3V3. Keep U308 on BR_3V3. Preserve polarity, Schmitt inputs and one bypass per package. The USB pairs keep source detection separate from charging status. One hex inverter would save one more package but occupy more area and put all four functions on one die. The logic pair is roughly 34 mm apart in the trial. Keep independent parts if combining them lengthens noise-sensitive traces. U702 also separates the MCU input from the hardware USB veto.
- Replace U703–705 and U904 with **three [SN74HCS11PWR](https://www.ti.com/lit/ds/symlink/sn74hcs11.pdf)** triple three-input Schmitt AND packages. Two chips implement the 13-input clear tree in six gates. The third implements LOAD_OK, COMM_OK and SPIN_PWM. Tie the third LOAD_OK input high. Keep the USB-powered U803/U806. The existing 24 two-input gates are all used. Wider inputs save one package. Avoid ordinary HC gates on slow reset and open-drain inputs.
- [verify.py](verify.py) evaluates the old gate connections from the exported pins and compares all four results to the proposed tree and the intended conditions over 262,144 static combinations. Gate regrouping removes internal nodes including CPU_OK while preserving the four outputs. It cannot establish safe timing. Check glitches, latch setup/hold, minimum clear pulse, propagation, simultaneous faults, lost heartbeat, USB insertion and deliberate rearm. Preserve DRVOFF hardware priority and the physical propulsion cutoff.

### Battery, power and charging

- **Pack.** Keep input fuse at the pack, protected cells, keyed connector, back-to-back FETs, reverse polarity and voltage window, separate power and drive disconnects, switched ADC and thermistor. U101 monitors the pack path. U102 instead enforces drive headroom downstream of the switch. Confirm actual pack protection, NTC, balancing at 8.2 V, startup sag and peak duration. The existing high load estimate is 9.07 A before inrush. A nameplate 10 A limit alone is insufficient evidence.
- **Power conversion.** Retain separate logic, motor and scanner rails for the first electrical trial. The [TPS56837](https://www.ti.com/lit/ds/symlink/tps56837.pdf) 8 A rating suggests excess capacity for the estimated 1 A scanner load. Its dedicated setpoint, independent enable and low-input duty cycle still matter. A 5.0 V shared rail cannot cover the current motor-feed voltage budget after switch and cable drops. A smaller scanner converter is worth comparing after startup current and ripple measurements. A shared multi-output converter must not let the independent drive cutoff disable the other rails. Retain local filtering and check effective capacitance at bias, loop stability, inductor limits, switch-node geometry and heat.
- **Current limits.** Replace R318/R319 with one 1.10 kΩ 1% C22764 and R610/R611 with one 1.65 kΩ 1% C22845. Both intermediate nodes are private. Recheck single-fault behavior, power and tolerance at each [Pi](https://www.ti.com/lit/ds/symlink/tps25948.pdf) and [scanner](https://www.ti.com/lit/ds/symlink/tps25947.pdf) eFuse. Keep reverse blocking and independent shutdown. The Pi planning minimum of 4.905 V has only 5 mV above the chosen 4.90 V design goal. Existing overvoltage trip maxima of 5.531 V and 5.736 V require load-specific review. Do not round the precision feedback or trip strings for fewer parts. Verify U304 pad escape and assembly inspection.
- **Brake.** Keep independent bias U305, comparator, reference, gate drive, shunt FET and external guarded resistor pending returned-energy measurements. R331–333 share leakage bleed power. At 6.6 V each 1 kΩ part dissipates 44 mW, while a single equivalent would dissipate about 131 mW, exceeding an ordinary 100 mW 0603 rating. Test with qualified pulse load, short wiring and controlled energy, including cutoff and logic loss. The present sensing circuit cannot prove resistor value or continuous presence.
- **Charging.** The [BQ25886](https://www.ti.com/lit/ds/symlink/bq25886.pdf) integrates USB D+/D− detection, boost charging and a temperature input. It does not implement our entire USB-C policy. Maintain the [CC detector](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf), input protection, U207 temperature window, pack-seated/master-off contacts, protected charge path and independent drive veto. Verify that the charger's own source detection permits the intended current. Its STAT high can mean full or disabled. Preserve U807/U808/U809 and check for false completion after a prior charge, a fault or disconnect. Status must work with MCU and Pi off. The indicator sequence is evidence of activity, never proof of a balanced or safe pack. Revisit charger selection after supplier confirmation. Keep both charge omissions throughout design review.

## Evidence and next checks

- [Reference ledger](references.csv) includes all 517 electrical references with connected pins. Both compact schematic exports matched the original assigned pin nets and values across 1,430 pin entries. The four mechanical holes are outside the electrical ledger. “Preserve” describes scope, not part approval.
- [Supply snapshot](sourcing.csv) gives order codes, quantities per board and five-board pricing tiers. Alternative pricing assumes one per board except two dual motor drivers. Catalog entries do not validate footprints or factory capability.
- Run `python3 -B hardware/kicad/check_rev_a2.py` with KiCad 10 for the baseline and `python3 -B hardware/kicad/reviews/rev-a3/verify.py` for the frozen review. The latter checks the population against the project BOM and models the proposed regrouping. Add `--kicad` to the review command to rerun ERC and compare the connected pin labels with a fresh export. Regenerate the review if connectivity changes. Neither command tests real voltages or switching behavior.
- **Before routing**, resolve the two supply shortages, validate monitor thresholds and boot behavior, then test the loaded wheel, clamp, pack, charge interlocks and Pi load steps in the [project evidence log](../../../phase-7-checks.csv). Recheck the full schematic, land patterns, mated cables and thermal paths. Both compact boards remain unrouted with four J201 pad-to-hole clearance errors each.
