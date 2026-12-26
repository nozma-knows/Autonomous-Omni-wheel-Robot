# AMIR E1 · BQ76907 battery evaluation

**Decision — keep this study separate.** It adds 22 placements and a firmware target, and still cannot demonstrate safe loss of the center tap or host. Keep [P0.9](../../AMIR-Prototype/README.md) inhibited. Neither circuit is ready for a pack, USB, layout or manufacture.

Open [the KiCad 10 project](AMIR-BQ76907.kicad_pro) or [the two-page schematic](AMIR-BQ76907.pdf). Sheet 1 adapts [TI BQ76907 §§6, 7 and 8, Figs. 8-1 and 8-2](https://www.ti.com/lit/ds/symlink/bq76907.pdf#page=42) to two cells. [Sheet 2](host.kicad_sch) contains the battery MCU and two optical signal paths. The controller and dedicated USB-C charger stay in P0.9. This comparison assumes a substitution for sheet 11 only. Reference numbers are local to each project.

## What would change?

| Factory placements | P0.9 | E1 substitution |
|---|---:|---:|
| Controller except battery and charging | 168 | 168 |
| USB-C and BQ25886 charger | 34 | 34 |
| Battery connectors and two MOSFETs | 4 | 4 |
| Battery ICs including the MCU | 2 | 2 |
| Battery resistors and capacitors | 15 | 32 |
| Supply diodes, optocouplers and wake switch | 0 | 5 |
| **Total drawn** | **223** | **245** |
| Distinct JLCPCB codes | 72 | 76 |

E1 replaces the HY2120-CB and BQ29200 with U101 and U201. Its 43 placements consist of 26 on the monitor sheet, eight for the host and bus, three for wake and six for the optical interface. The two optocouplers have U references. Counting only ICs missed them and the support parts. Bare probe pads are excluded. The 22 E1 pads are local to this study.

**The designs have different capabilities.** P0.9 omits the shared check. E1 includes the monitor and a proposed interface, with no running firmware. Both leave USB and temperature qualification, master-off enforcement, reverse-polarity protection, drive veto and final charger wiring unresolved. The counts cover everything drawn. Completing these functions could change both totals. Both use the same two permanent pack leads. A premade fused harness, pack-contact temperature probe and retail pack are off-board.

[Comparison by manufacturer part number](comparison.csv) lists every placement, both quantities and the 25 December 2026 JLCPCB snapshot. Shared and Charger references belong to P0.9. E1_study references belong only to this folder. The 83 distinct codes across both alternatives had enough listed stock for one of either variant with Standard assembly, including wave soldering for the XT60 and XH. Only five DRV8411APWPR were listed. No reservation, DFM approval or order is implied. Several footprints are intentionally blank. Confirm all lands, exposed pads, polarity, cable exits and assembly minimums before any order.

## Startup with the Pi off

1. **Wake.** SW201 is a momentary wake input, independent of drive arming. The unloaded 3.83 kΩ / 1 kΩ divider gives 1.211–1.784 V for 6.0–8.4 V and opposing ±1.6% variation. The lower corner is only 11 mV above TI's 1.2 V wake level. Verify loading, release, cold start, switch access and TS bias. TS is reserved for wake. Disable thermistor interpretation of this divider. The charger thermistor stays on the protected side. A dead monitor cannot detect USB by itself.
2. **Power.** D101 and D102 separate BAT hold-up from REGSRC loading. [BQ76907RGRR](https://jlcpcb.com/partdetail/C22458649) lists REGOUT enabled at 3.3 V in datasheet §4. The [technical manual](https://www.ti.com/lit/ug/sluucj0a/sluucj0a.pdf) §12.2.1.2 shows a generic 0x08 default corresponding to 1.8 V. Verify the actual ordered part cold, including REGOUT ramp into the fitted capacitors. At 1.8 V nominal the 1.62 V minimum touches the MCU minimum and optical drive is unqualified. Never rely on a host to fix its own missing supply.
3. **Host.** [MSPM0C1103SDYYR](https://jlcpcb.com/partdetail/C29976667) uses the [DYY pinout and Table 6-6](https://www.ti.com/lit/ds/symlink/mspm0c1103.pdf#page=7). Hardware SCL shares NRST on pin 4. Keep reset, SWD and the [TI reset network](https://www.ti.com/lit/an/slaaeg4c/slaaeg4c.pdf#page=3). Use software I²C on PA0 and PA2 with low or high-impedance outputs only. C201 is 22 µF nominal to allow for bias loss against the 10 µF requirement. Verify ramp, bus levels, standby drain and the 20 mA REGOUT budget. R210 biases the grant low on reset. Use isolated SWD without backfeeding VREG.
4. **Initialization contract.** Start with both FETs off, no grant and balancing cancelled. Read back the part settings after every reset. Select Vcell Mode 2. Tie VC1 through VC6, yielding measured pairs VC1–VC0 and VC7–VC6. Use the active cell numbering in manual Table 11-17 for balance masks, 0x02 lower, 0x04 upper, 0x00 stop. Confirm the command map and polarity independently with unequal simulated cells. The manual's §5.1.2 address example differs from its direct-command table. Never use physical input 7 as a substitute for the second active cell number.
5. **Before release.** Verify fresh cell data, plug continuity, protection thresholds, fault masks and actual FET state. Configure autonomous protection, inhibit manual force-on, qualify both watchdog masks, and check CUV, COV, current and wire detection explicitly. FET_ENABLE toggles state. Blind retries can reverse a prior command. No permission on reset, configuration error, stale data or unverified pack limits. A host-only reset may leave the monitor running. No automatic rearm.

## Fault findings

| Event | What the study establishes |
|---|---|
| Center lead opens | Both filtered voltages can initially remain unchanged. The periodic current in manual §6.16 is disabled by default in NORMAL mode. With stiff rails and 440 nF at MID, 200 mV drift takes 44 ms at 2 µA net or 44 s at 2 nA. These illustrative currents give no maximum detection time. Leakage, resistive contacts, pulsed sampling, SLEEP and balancing change the result. VC6 below 2 V invalidates upper-cell accuracy. |
| One cell goes low | CUV can disable discharge while charge remains possible through the series switch path. COV acts in the other direction. A disconnected tap can produce UV first. A separate decision must inhibit both paths. Check reverse current and body diode behavior in manual §6. |
| Host stops communicating | With autonomous control, HWD enabled and both masks set, the shortest nominal timeout is 1 s. Regaining valid communication clears HWD. A stuck grant can outlast the timeout. A stalled policy still polling every 500 ms can avoid timeout entirely. Verify a latched stop and independent physical drive veto. |
| Host dies during a bleed | Manual §10 allows up to 20 s from the last command. CUV or COV alerts can end it sooner. No immediate balance stop is credited to HWD. Opening the output FETs cannot isolate internal bleed paths. |
| Low gate supply | At 6.6 V, assuming 0.4 V diode loss, 10 mA through R105 and a return near cell negative, the §6.18 CHG low corner gives about 4.33 V after gate division. [CSD17576Q5B](https://www.ti.com/lit/ds/symlink/csd17576q5b.pdf#page=3) specifies on-resistance at 4.5 V and 10 V. Low-voltage losses and heating remain unbounded by that specification. |
| Request or grant lost | U202 and U203 cross the switched return boundary optically. REQ_5V represents a fixture input qualified for USB, master OFF and temperature. GRANT_N ends at TP201. Never jumper it to charge enable. [LTV-357T-C](https://datasheet.lcsc.com/datasheet/pdf/19537dc919c84021962b2f5e5f031337.pdf?productCode=C119091#page=6) ranks transfer at 5 mA and 5 V. The output LED runs at roughly 3 mA nominal. Verify saturation, leakage, power sequencing and stuck-high grant removal. |

**Current and balancing.** With a [5 mΩ, 3 W Kelvin-sensed shunt](https://jlcpcb.com/partdetail/C5375461), 8 A gives 40 mV and 0.32 W nominal. Example charge and discharge trip settings of 10 mV and −60 mV screen at 1.74–2.30 A and 11.33–12.60 A, using TI §6.19 and ±1.375% shunt variation. The 20 µs nominal differential filter adds delay. These are sensitivity cases. Verify overload timing, short-circuit pulse ratings, gate transients, fuse coordination and actual peaks separately. Two 100 Ω filter resistors bound single-cell steady bleed below 21.35 mA at 4.2 V with the assumed tolerance. Actual current is lower due to internal resistance and measurement pauses. This cannot regulate a roughly 1 A charge. The [pack and charging holds](../../../battery-options.md#shared-cell-safety-check) still apply.

## Reproduce and decide

Run `python3 -B hardware/kicad/reviews/bq76907/check.py` from the repository root with KiCad 10. It runs ERC on both projects, checks the E1 pins and component comparison against exported netlists, and reproduces the fault examples. A successful run means the stated concerns are reproducible. No MCU firmware, time-domain device simulation or physical tests are included.

**Next decision.** Before more layout or firmware, evaluate the monitor on a two-cell source/sink fixture with the charger disconnected. Capture both lead orders, each contact removed, a resistive tap, both imbalance directions, host reset, stuck grant, interrupted polling and recovery. Measure actual current cessation and pin excursions. Require confirmed installed-charging instructions, pack limits, isolation and no automatic restart. Keep the current design unchanged until those checks justify the extra hardware.
