# AMIR battery and onboard USB-C charging

**Preferred approach** — Mount the USB-C port and a standalone charger IC on the JLCPCB-assembled controller. Use a standard retail 2S LiPo with a separate protection IC on the controller. Follow the IC vendor’s application circuit. The Pi and motion MCU can remain off throughout charging.

**Decided** — Plug a charger into the assembled robot. Leave the battery and robot power cable in place. Charge with the robot off. The [UGREEN PB720](https://us.ugreen.com/products/ugreen-100w-20000mah-power-bank) with the SC100 cable is ruled out because both jobs need C1.

## Prototype battery choice

**Hold purchase and battery connection. Reject the direct balance connection.** The Gaoneng GNB50002S5A body fits the preliminary tray and its listed cell current exceeds the estimated demand. The protected path still needs verification. Installed charging remains unverified. The proposed MP2672 balance connection fails the [cutoff check](#balance-connection). Keep this combination out of layout. Use a current-limited bench supply for drive testing. Treat the pack and its exposed leads as unprotected.

- **Pack** — [Gaoneng](https://www.gaoneng.shop/products/2pcs---gaoneng-gnb-2s-7.4v-5000mah-5c-lipo-battery-xt60-for-radiamaster-tx16s) specifies 2S1P, 5 Ah, 5C, 0.2–1C charge and 178 ±6 g. [RaceDayQuads](https://www.racedayquads.com/products/gaoneng-7-4v-2s-5000mah-5c-lipo-battery-w-xt60) listed singles at $26.99. Its table says 7.6 V, conflicting with its title. Require the [exact 7.4 V, 37 Wh label](https://img-va.myshopline.com/image/store/2000408386/1640672930478/ce21520d7e59403d9112ba9531f1f717.jpeg?h=1000&q=80&w=1000). Exclude LiHV substitutions.
- **Fit and load** — The 53 × 81 × 20 mm body leaves 32 × 9 × 5 mm total clearance in the provisional tray. Verify both lead exits, abrasion protection and retention without compressing the pouch. [Rotor Village](https://rotorvillage.ca/gnb-5000mah-2s-lipo-xt60-radiomaster-tx16s-battery/) confirms XT60, JST-XH and 5C continuous. That screens at 25 A for the pack, well above the [7.83 A estimate](#separate-charging-and-driving). Leads, fuse, protection circuit and measured peaks set the robot limit.
- **Two permanent plugs** — Use [XT60PW-M](https://jlcpcb.com/partdetail/C98732) for main current and [B3B-XH-A(LF)(SN)](https://jlcpcb.com/partdetail/C144394) for the three-position balance plug. Confirm polarity, keying and cable reach. JLCPCB lists both for factory wave soldering. Keep a correctly rated fuse near pack positive using a premade harness. A board cutoff cannot protect loose leads or an upstream short.

### Installed charging

The Gaoneng listing shows installation in a radio transmitter and includes a [printed instruction leaflet](https://img-va.myshopline.com/image/store/2000408386/1640672930478/761cc11ba8a043deb7eea9074722a5b1.jpeg?h=1000&q=80&w=1000). Only the cover was available for review. The listed charge rate alone cannot establish where charging is permitted. Look for the exact pack instructions covering installed charging, per-cell limits and temperature. If they require removal, exclude this pack. Keep the dedicated USB-C port and both cables in place.

### Balance connection

**Reject a wire or series resistor from the cell junction to MP2672 MID when the charger shares the protected output.** In [HYCON §10](https://datasheet.lcsc.com/datasheet/pdf/90ce4cf43db74515b75ff3acebde0584.pdf?productCode=C116509#page=10) the positive terminal is common. The protection switches separate battery negative from output negative.

1. Assume USB is absent and a short persists across the protected output after the discharge switch opens. The short pulls charger ground up to battery positive.
2. At 3.7 V per cell the junction is at 3.7 V and charger ground is at 7.4 V relative to battery negative. The unloaded MID input would see **−3.7 V**. At 4.2 V per cell it would see **−4.2 V**. The [MP2672 absolute minimum is −0.3 V](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MP2672/#page=7).
3. A series resistor drops no voltage at zero current. If an internal clamp conducts instead, current can flow from pack positive through the short, charger ground, clamp and resistor back to the midpoint, discharging the upper cell around the cutoff. Actual clamp behavior is unknown. Never join the two grounds or parallel the outer balance wires with the main leads.

**Possible alternative for review only.** Keep the charger and robot on the protected terminals. Keep all cell taps and balancing on the battery side. MPS permits grounding MID to disable balancing (pp. 6, 22, 24). This also loses the charger's individual cell checks. [Do not float MID](https://forum.monolithicpower.com/t/mp2672-optional-cell-balancing/1293/2). A separate balancer would need to work with independent cell protection. [TI BQ29200DRBR, Fig. 9](https://www.ti.com/lit/ds/symlink/bq29209.pdf#page=13) is an example with 10 mA balancing, secondary overvoltage detection and no discharge cutoff. [JLCPCB C2865505](https://jlcpcb.com/partdetail/C2865505) listed SMT assembly and stock on 24 December. TI recommends disabling balancing below 6 V. Check battery-side disable control, storage current, balancing rate, open-wire behavior and support parts. No new circuit or BOM addition approved.

### Protection selection

Study [HYCON HY2120-CB, §§6, 9–11](https://www.hycontek.com/wp-content/uploads/DS-HY2120_EN.pdf) ([C116509](https://jlcpcb.com/partdetail/C116509)). It monitors each cell, controls separate charge and discharge switches and detects overcurrent and shorts without firmware. The CB suffix matters. Its nominal 4.28 V and 2.90 V per-cell thresholds are emergency backups. Maintain the earlier 6.6 V loaded converter cutoff for driving and verify individual cell limits separately. A pack voltage alone can conceal a weak cell.

**Nine proposed placements** in the [LiPo protection group](controller-candidates.csv). HYCON §10 shows the IC, two N-channel MOSFETs, two 330 Ω resistors, one 2 kΩ resistor and two 100 nF capacitors. Use two [TI CSD17576Q5B](https://www.ti.com/lit/ds/symlink/csd17576q5b.pdf#page=3). The ninth part is a proposed [10 mΩ sense resistor](https://www.digikey.com/en/products/detail/yageo/PA2512FKF7T0R01E/9696548) in the measured path. This addition needs validation. With only two low-resistance switches, the nominal 200 mV threshold divided by 2 × 2.4 mΩ would imply about 42 A. Including 10 mΩ brings that example to 13.5 A. At 8 A the resistor dissipates 0.64 W.

### Cutoff across temperature

Run `python3 -B hardware/check_power.py` for the fault and resistance calculations. [HYCON §§9 and 12](https://datasheet.lcsc.com/datasheet/pdf/90ce4cf43db74515b75ff3acebde0584.pdf?productCode=C116509#page=9) specify 170–230 mV and 6–14 ms at 25 °C. The temperature plots are typical. At 4.5 V gate drive, zero to 2.9 mΩ per switch and ±1% shunt tolerance give 10.69–23.23 A before delay and PCB losses. Zero accounts for the lack of a specified minimum switch resistance. The late trip could exceed the wiring rating.

At 8 A and 170 mV the full sensed path must stay below **21.25 mΩ**. As a sensitivity check, hold the detector threshold fixed, scale the maximum switch resistance using the typical [TI Fig. 8](https://www.ti.com/lit/ds/symlink/csd17576q5b.pdf#page=6) curve and allow 100 ppm/°C shunt drift. At a hypothetical 100 °C switch case and shunt temperature, only 2.84 mΩ remains for other sensed resistance. Adding 3 mΩ would give **7.94 A**, below the 8 A budget. This example concerns component temperatures only. Actual temperatures and trip thresholds are unknown. Keep the fuse near pack positive.

### Before charging in place

- Require pack instructions and a revised circuit that passes the cutoff check. With current-limited simulated cells that can absorb charge, check both plug orders, either plug absent, an open tap, USB insertion and each switch open. Verify pin limits and measure residual cell currents. A missing or invalid tap must inhibit charging and drive. Keep robot power off the charger SYS path.
- Use a controlled load and current-limited fixture for overload testing. Never short a real pack. Measure actual peaks, hot path voltage drop, temperature, trip current and delay. Check short detection separately (0.6–1.4 V at 7 V supply, 150–400 µs delay at 25 °C), fuse time-current curve, lead limits and switch pulse ratings. Verify the wheels stay disabled on recovery until rearmed.
- Verify the MP2672 standalone 8.4 V setting including ±0.5% tolerance, individual cell balance and a pack-contact temperature probe. The vendor lists 1–5 A charge for this pack. Check actual charge current with the intended 5 V USB-C supply and source detection. The HY2120-CB permits zero-volt charging, so it cannot by itself block recovery of a damaged or excessively depleted cell. Require charge lockout for unsafe cell voltage and temperature. No full charger BOM or live validation is claimed.

## Earlier smart battery study

**Deferred — RRC Power Solutions RRC2057, P/N 100569, 7.20 V / 6.90 Ah.** [Mouser US](https://www.mouser.com/en/c/power/batteries/battery-packs/?battery+chemistry=Lithium+Ion+%28Li-Ion%29&subcategory=Battery) listed 328-RRC2057 singly at $118.07 on the December 24 screen. This is a stock, protected 2S2P battery with its own cell monitoring and temperature protection. Leave this pack and its smart charger out of the LiPo trial.

- **Fit** — The [current data sheet, revision I](https://www.rrc-ps.com/fileadmin/Dokumente/Data-Sheets/DS_RRC2057.pdf#page=4) gives 49.7 Wh nominal from voltage × capacity, 230 g and a maximum body of 77.65 across × 85.35 fore–aft × 23 mm. That leaves 7.35 × 4.65 × 2 mm **total** in the [provisional tray](phase-7-requirements.md#dimensions-to-reconcile-in-fusion). Allow extra room for contacts, retention, cable slots and removal. The body alone fits.
- **Driving** — The [load estimate](#separate-charging-and-driving) of 7.83 A leaves 1.67 A to the published 9.50 A maximum. That maximum is a ceiling for screening, with no additional pulse allowance. Verify duration, sag, contact temperature, startup and reversals before relying on the pack.
- **Connection** — RRC lists the [RRC-MC20-180-10, P/N 210518](https://www.mouser.com/datasheet/2/836/DS_RRC_MC20_180_10-1891815.pdf) as a mate. One keyed interface carries power and smart-battery signals. Check alignment with the underside tray before choosing this orientation. [JLCPCB C6785899](https://jlcpcb.com/partdetail/C6785899) lists wave soldering but showed zero stock. [Newark 85AH7029](https://www.newark.com/rrc-power-solutions/rrc-mc20-180-10/battery-contact-copper-alloy-th/dp/85AH7029) listed singles. Verify [JLCPCB sourcing](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service) and factory assembly before layout. Keep a fuse close to pack positive. At the connector's 30 mΩ maximum per contact, two power contacts at 8 A could drop 0.48 V and dissipate 3.84 W combined. Measure the actual drop. The converter minimum applies **after** all losses.

### Charging the RRC2057

The [manual, p. 4](https://www.rrc-ps.com/fileadmin/Dokumente/Manuals/Manual_RRC2057.pdf#page=4) requires an SMBus charger. The battery tells the charger what voltage and current to supply as conditions change. Its limits are 8.40 V, 4.83 A and 0–45 °C. Do not set a fixed charger to those maxima. Both the BQ25886 and standalone MP2672 are excluded for this pack.

[RRC's FAQ §§2.3–3.2](https://www.rrc-ps.com/en/faq) describes automatic charge requests, protection against excessive imbalance and the 300 Ω identification pin. Temperature travels over SMBus. **Cell balancing during charging remains unverified for this revision.** The [older data sheet](https://www.rrc-ps.com/fileadmin/Dokumente/Gen1/DS_RRC2057_D.pdf) explicitly lists balancing but covers a different 8.7 V version. Do not transfer its ratings or features. Keep the balancing check open.

**Onboard option for review only** — The [LTC4100, Fig. 1 and controlled charging algorithm](https://www.analog.com/media/en/technical-documentation/data-sheets/4100fc.pdf) can receive the pack's requests directly with the Pi and motion MCU off. [ADI addresses the 300 Ω signal here](https://ez.analog.com/power/f/q-a/555514/how-to-design-ltc4100-for-300ohm-ntc-of-smartbattery). This changes the proposed supply to USB-C Power Delivery. It still uses one dedicated port with the battery installed. No architecture change has been approved.

- [LTC4100EG#TRPBF](https://jlcpcb.com/partdetail/C580838) needs external switching and input MOSFETs, an inductor, two sense resistors, input and output capacitors, compensation, programming and signal resistors, SMBus pull-ups and a logic supply alive during charging. Its buck converter needs more than 5 V to finish charging. Check wake from shipping mode, low voltage behavior, regulation tolerance, charge requests above the IC's 4.095 A command range, temperature faults, lost messages and termination before considering a live pack.
- [HUSB238_002DD](https://jlcpcb.com/partdetail/C7471904) can request a 15 V USB-C PD supply using resistors with no host. [Hynetek pp. 9–12 and ordering table](https://www.hynetek.com/uploadfiles/site/219/news/c16af076-8c40-4e8d-b126-b4f9b83e86ea.pdf) show the bypass, settings and external power switch. This variant can accept lower offers. Inhibit charging on inadequate contracts and limit actual draw to the negotiated current. Check VBUS protection, start-up and backfeed. GPIO Type-C current detection alone cannot request 15 V.
- **Decision** — The simpler LiPo trial takes priority. Leave the RRC-specific parts out of the prototype. The [RRC-PMM20](https://www.rrc-ps.com/en/power-management/battery-chargers/products/RRC-PMM20) is the manufacturer's matched charger option. It is a separate board with cable headers. No extra board has been selected.

## Excluded two-wire reference

Do not buy the [Liion Wholesale 2s1pmj1](https://liionwholesale.com/products/2s1p-3-7v-3500mah-18650-battery-with-wires-and-connector-lg-mj1-cell-inside) for onboard charging. Its 70 × 38 × 22 mm body and 10 A continuous rating were useful for early estimates. The 20 A fault cutoff is not a pulse rating.

### Charging decision

The [seller](https://liionwholesale.com/products/2s1p-3-7v-3500mah-18650-battery-with-wires-and-connector-lg-mj1-cell-inside) lists MJ1 cells, two leads, an 8.4 V full charge, 1.675 A standard current and pack protection. Three details prevent signing off the BQ25886 pairing.

1. **Cell balance.** [LG MJ1 §5.3.5, items 9 and 10](https://power.tenergy.com/content/datasheet/30708_datasheet.pdf#page=10) lists imbalance protection and cell voltage balancing separately for multi-cell packs. The seller does not document either function. This is a gap in the evidence. The BQ25886 cannot balance the cells, and the MP2672 would need a factory midpoint lead. Never open a pack to add one.
2. **Voltage and current.** A nominal 1 A trial is below the standard charge current. [TI §7.5](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=7) gives up to 8.442 V on the 8.4 V setting, beyond the seller’s stated full voltage. Even the lower 8.2 V setting can reach 8.241 V. With a hypothetical 0.30 V cell difference, that total permits 4.2705 V on one cell, above the [MJ1 upper tolerance of 4.25 V](https://power.tenergy.com/content/datasheet/30708_datasheet.pdf#page=4). Lowering pack voltage cannot establish cell safety.
3. **Temperature.** LG specifies 0–45 °C for charging. The pack’s 75 °C emergency cutoff and [TI’s default warm region](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=20) both allow operation outside that range. A [wired probe](https://www.digikey.com/en/products/detail/semitec-usa-corp/103AT-11/16578928) alone cannot detect loss of thermal contact. The [existing thermistor analysis](kicad/reviews/power-architecture/README.md#charging-alternatives) also finds that merely retuning the divider fails the assumed limits.

**Replacement screen** — Require published support for the charging method, temperature limits, cell protection and either internal balancing or an accessible compatible midpoint. Check the discharge rating against measured starts. A [Wattnine 2S pack with a balance connector](https://wattnine.in/product/7-4v-2600mah-rechargeable-lithium-battery-pack-with-warranty-includes-bms-balance-pin-2s-1p/) lists testing only through 2 A. The [RRC2057 data sheet](https://www.rrc-ps.com/fileadmin/Dokumente/Data-Sheets/DS_RRC2057.pdf#page=5) names the RRC-PMM20 as a compatible charger module. [RRC recommends 12 V and at least 48 W for 2S](https://www.rrc-ps.com/en/power-management/battery-chargers/products/RRC-PMM20). This would require a different USB supply path, and JLCPCB placement is unverified. Neither qualifies as a drop-in replacement. The LiPo study above uses a factory balance lead and board-mounted protection.

## Charger candidates

- **Two-wire charger candidate** — [TI BQ25886RGER, Figure 20](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=25) · [C2765094](https://jlcpcb.com/partdetail/C2765094). Boosts 5 V USB to charge two cells in series. Includes charge regulation, termination, temperature input, safety timers and a status output. TI shows one inductor, six required capacitor positions, three setting resistors, two temperature network resistors and an external thermistor. The extra PMID capacitance and status lights are separate. Effective capacitance can require multiple parts per position. Confirm the pack accepts the selected voltage over tolerance. For example, the 8.4 V setting spans 8.358–8.442 V at −40 to 85 °C junction temperature. Check the pack’s balance threshold before considering 8.2 V.
- **Balance charger under review** — [MPS MP2672GD-0000-Z, standalone circuit on p. 2 and balancing on pp. 24–25](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MP2672/#page=2) · [C2837210](https://jlcpcb.com/partdetail/C2837210). Adds integrated cell balancing. Needs a factory midpoint lead and an external balance resistor to use it, plus the inductor, capacitors, voltage and current settings, input voltage divider and temperature network. Verify input current limiting separately. Do not open a pack or bypass its protection to add the midpoint.
- **USB-C input** — Evaluate [TUSB320LIRWBR, Table 3 and §7.3.3](https://www.ti.com/lit/ds/symlink/tusb320li.pdf#page=12) · [C2836598](https://jlcpcb.com/partdetail/C2836598) in sink GPIO mode with the [USB4105-GF-A port](https://jlcpcb.com/partdetail/C3020560). It reads the current advertised on the USB-C configuration pins without firmware. Budget supply bypass, VBUS detection resistor and output pull-ups. Verify startup supply, gating, ESD, reverse blocking and total input current. The BQ25886 also checks D+/D− and uses the lower detected or programmed current limit. Test with the intended 5 V / 3 A source and data cable. A weak or unidentified source must never be overdrawn.

The [JLCPCB shortlist](controller-candidates.csv) records stock and assembly service for these parts on 24 December 2026. No charger pairing is cleared. The [direct MP2672 tap fails](#balance-connection). The USB detector is a separate function. Final support parts, interlock, thermal performance and the complete assembly quote remain open. There is no verified total placement count yet.

## Retail pack screen

Other packs considered before the [LiPo trial](#prototype-battery-choice).

| Pack | Finding |
|---|---|
| [PowerBox PowerPak 2.5X2 ECO](https://www.powerbox-americas.com/products/powerpak-2-5x2-eco) | Built-in balancing. US listing says 8.4 V, [March 2026 manual §2.2](https://www.powerbox-systems.com/data/dokumente/00000860/EN/Downloads/Bedienungsanleitung/Operating%20instructions%20PowerPak.pdf#page=6) says 8.2 V. No verified continuous current or discharge protection for this use. Exclude. |
| [Tenergy 31005-06](https://power.tenergy.com/tenergy-li-ion-batterypacks-31005-06/) | 7 Ah, 10 A. Listed as built to order. Its standard version also lacks documented balancing and sensor leads. |
| [PowerPackHub EVE 21700-50E 2P2S](https://powerpackhub.com/collections/lithium-ion-nmc-battery-packs/products/eve-21700-50e-2p2s-battery-pack-7-4v-10000mah-protected) | 10 Ah, 10 A, built-in protection and DC plugs. The listing leaves balancing, charge current and tolerance, temperature sensing and connector ratings unclear. At 72 × 47 × 43 mm it also needs a deeper tray. Hold. |
| [PowerPackHub Samsung 30Q 2S, FAQ 4](https://powerpackhub.com/collections/lithium-ion-nmc-battery-packs/products/samsung-30q-2s-18650-battery-pack-7-4v-3000mah-15a-rc) | XT30 option and balance lead, but the seller explicitly confirms no internal protection board. Reject. |

## Separate charging and driving

The [9.07 A estimate](battery-and-charging.md#power-margin-and-release-checks) uses the older single-bridge settings at 85% efficiency and a separate scanner supply. Using the same 80% and scanner allowance as the dual trial below, the old 1.133 A wheel case requires 9.76 A input. At 8 A input the equal share is 0.746 A per wheel before margin. These are power estimates, not recommended current settings. Run `python3 -B hardware/check_power.py` from the repository root to reproduce the [new calculations](check_power.py). These estimate sustained input during simultaneous high load. No peak has been measured.

- **Wheel cutoff** · [TI DRV8411A §8.4.2](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=17) requires VREF ≤ VM when VM is below 3.6 V. The old 22 kΩ / 10 kΩ divider on 3.3 V holds VREF at 1.031 V with the wheel rail off. Exclude that connection.
- **Trial setting** · Feed a shared [10 kΩ](https://jlcpcb.com/partdetail/C25804) / [2 kΩ](https://jlcpcb.com/partdetail/C22975) divider from switched VM, retaining 100 nF and 8.2 kΩ per IPROPI. At nominal 5.898 V, TI Eq. 3 gives `(5.898 / 6) / (8200 × 0.0002) ≈ 0.599 A` per wheel. The divider settles to zero after cutoff. Its nominal RC time constant is 167 µs. A fast VM collapse can still leave VREF too high. Scope both together on startup, cutoff, rapid discharge and recovery without motors. Check both VREF inputs loading the divider and the effect of ripple and braking on the limit. Hold drive testing until verified.
- **Assumptions** · Use 3.5 A logic at 5.2199 V and 1 A scanner at 6.0162 V for budgeting only. Keep scanner hardware on its specified supply. Use VM = 6.0162 V for both wheel power and the divider, 1% resistors plus 100 ppm/K over 60 K in adverse directions and 10% low sense gain. [TI §6.5](https://www.ti.com/lit/ds/symlink/drv8411a.pdf#page=7) specifies ±6% at 1 A. The 10% case at lower current is a sensitivity check.
- **Result** · At 0.709 A per wheel with 6.6 V at the converters after wiring losses, estimated input is 7.83 A at 80% efficiency or 7.37 A at 85%. At 6.3 V and 80% it rises to 8.20 A before checking dropout. The 8 A proposed steady budget leaves little reserve, especially against the [7.94 A hot example](#cutoff-across-temperature). Measure peak load, starting torque and trip delay.

- **Startup** — Keep drives disarmed through Pi boot and scanner spin-up, then ramp wheel commands together. Inhibit drive before the loaded converter inputs fall below 6.6 V, allowing for sensing error and response delay. Raise the threshold if the converters lose regulation sooner. Require explicit rearm. Verify VREF tracks the driver’s allowed range when wheel power is removed. The driver’s blanking, delay and automatic retry mean the chopping threshold cannot bound instantaneous current.

### Minimum bench check

Use a current-limited bench supply and a compatible motor-driver test setup with the battery and USB charger disconnected. Keep Rev A.3 unpowered. Legacy L298N measurements cannot establish a DRV8411A trip.

1. Secure the chassis, start with one wheel and verify the shared reference, current chopping and reliable starts under representative load. Stop if the wheel fails to turn. Avoid deliberate stalls. If torque is insufficient, revisit the current budget before increasing the setting.
2. Check power-on inrush, scanner spin-up, four-wheel starts, direction changes and stops. Start with wheels clear, then use a restrained load fixture. Check both full and low input, approaching the cutoff from above. Verify clean cutoff and no automatic restart. Use a suitable energy sink or verified braking protection for reversals.
3. Capture total supply current and minimum converter input voltage together with a scope and current probe or differential shunt measurement. Record sustained and peak amps, pulse duration, rail dips and any limiting. A supply in current limit clips the result. Do not infer peaks from its display. Reject resets, hot connections, steady load above the target or excursions beyond any component’s rating. With no published pulse allowance, give no credit above the continuous rating. Check the final pack, lead, fuse and connector limits separately before battery operation.

### Power path

For the earlier alternative, [TI §7.3](https://www.ti.com/lit/ds/symlink/bq25886.pdf#page=6) allows 5 A RMS through the BQ25886 internal discharge switch, with 9 A allowed for only 1 µs. Keep robot loads on a separate fused, switched branch of the protected pack. Do not power the drivetrain through the charger’s SYS pin. Check the selected IC’s required SYS capacitors even if unused.

Shut down the Pi and turn the master off to isolate robot loads before charging. Keep a hardware drive inhibit whenever USB power is present, including faults and charge completion. Unplugging must leave the wheels disarmed. An unpowered cable may be electrically invisible. Keep the independent motor cutoff. [Rev A.3](kicad/rev-a3.md) remains on hold with R803 and R814 absent.

## Fallback only · battery-mounted charger

<details>
<summary>ZG-V50 research, retained in case the onboard approach proves impractical</summary>

The [ZGCINE ZG-V50](https://zgcine.com/products/zgcine-zg-v50-v-mount-battery-50wh-pocket-size-with-pd-fast-charging) camera battery contains the charger, protection and charge display. Its [two separate sockets](https://zgcine.com/cdn/shop/products/2_19f64994-7249-4b3f-b4eb-d957ec8f5a3f.jpg?v=1684747010) are on the same end. Keep the DC lead inside and expose only USB-C through a rear opening marked **CHARGE**. The USB-C socket is electrically bidirectional. AMIR would reserve it for charging.

This would replace the [2S pack and controller-mounted charge port](controller-scope.md#power-and-usb-c) with a 14.8 V nominal battery and a pack-mounted port. **This change would require approval. Never connect this pack to Rev A, the Pi, LiDAR or motors directly.** All Rev A charging and fabrication holds remain in force.

### What plugs in

- **Battery** — [B&H listed one ZG-V50 for $99](https://www.bhphotovideo.com/c/product/1751554-REG/zgcine_zg_v50_v_mount_battery_50wh_pocket.html) on 24 December 2026. The [manufacturer manual, sections 3–4](https://cdn.shopify.com/s/files/1/0554/9477/0887/files/ZG-V50_Manual.pdf?v=1655775111) lists 50 Wh and protection against overcharge, overdischarge, overcurrent, overvoltage, overheating and shorts. Keep the pack intact.
- **Charging** — Use the supplied USB-C to USB-C cable and a USB-C PD wall adapter offering 20 V at 2 A or more, for example the [Anker 715 A2663](https://www.anker.com/products/a2663). The pack accepts up to 40 W. The manual estimates 90 minutes. Allow for temperature and source differences. No separate charging IC, USB negotiation or charger firmware on the robot.
- **Robot power** — D-Tap is the battery’s separate DC socket. A [ready-made 18 AWG D-Tap to female XT60 adapter](https://www.ebay.com/itm/175454506657) was listed at $7.25. It is only 2 inches long. Confirm polarity, current rating, exit direction and reach with the fuse and disconnect before selecting a harness. The adapter alone has no documented fuse. Keep a fuse close to pack positive and use factory-terminated wiring. A suitable complete fused lead is still open.
- **Board connection** — [Amass XT60PW-M, JLCPCB C98732](https://jlcpcb.com/partdetail/C98732) mates with a female XT60. JLCPCB listed wave soldering for Standard assembly and 115,833 units on 24 December. Confirm footprint, orientation and assembly quote. No hand soldering.

### How to prevent driving while plugged in

Try a sliding guard linked to the DC master switch. In RUN the guard covers the USB-C socket. Moving to OFF disconnects the robot loads before exposing the socket. An inserted plug must physically prevent switching back to RUN, even if the wall outlet is off. Keep the separate wheel cutoff. This is a mechanical proposal that still needs a fit and function test.

Stop and disarm, shut down the Pi, switch off, then plug in USB-C. Leave D-Tap connected. Do not rely on the pack to disable its outputs during charging. Verify no backfeed through service connections. Unplugging, power restoration and pack fault recovery must all leave drive disarmed until a deliberate arm command.

### Before choosing the tray

The [manual](https://zgcine.com/blogs/download/zg-v50-manual) gives **109 × 75 × 38 mm** and 325 g. The product page also lists 350 g and an inch thickness equivalent to 40.6 mm. Allow **109 × 75 × 41 mm and 350 g** for a first mock-up. The [old 85 × 90 × 25 mm allowance](phase-7-requirements.md#dimensions-to-reconcile-in-fusion) needs revision.

Both compact assembly studies have a 160 × 180 mm deck with 106 mm between the supports and 55 mm below the plate to their tips. A 75 mm wide pack centered laterally leaves 15.5 mm per side. Try the port face 22 mm inside the rear edge for the D-Tap lead and a recessed USB-C opening. The body then overlaps the rear pair of wheel cable slots in plan and clears the front pair. An 8 mm wiring gap, 41 mm body and 3 mm tray floor leave only **3 mm to the support tips**. Ground clearance is unknown.

Check the real plug bodies together, the shared dust cover, switch guard, strain relief, wheel sweep, retention, display and side button access. The meshes establish body clearance only. No tray or board changes have been made.

### Power check before selecting the pack

The [previous stress estimate](battery-and-charging.md#power-margin-and-release-checks) gives about 51 W at the rails. At 85% conversion efficiency that is about 60 W from the pack, or 4.05 A at 14.8 V and 5 A at an illustrative 12 V. This excludes inrush. The manual lists **8 A maximum** for D-Tap, the [product photo](https://zgcine.com/cdn/shop/products/6_62da059d-c0b3-48e4-b5d7-d7941b130cae.jpg?v=1684747010) says 9.6 A, and the retailer's summary mentions 3 A. Use the manufacturer's lower maximum for screening only. Confirm the exact unit's continuous rating and usable voltage range. A 3 A output would be inadequate.

If approved, retain the regulated logic and motor rails. The [TPS56837](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=17) is a candidate for both. Recheck converter parts, input protection, DC switch, fuse, transients and voltage sensing over the actual D-Tap range. The old 20 kΩ / 10 kΩ divider would put 5.6 V on the MCU input at 16.8 V. Verify low-battery warning and Linux shutdown reserve under load. Check actual simultaneous starts, heat and charging with the master off before committing to layout.

</details>
