# AMIR battery inquiry · retired unsent draft

**Do not send.** The [current project scope](controller-scope.md) excludes custom packs and manufacturer outreach.

**To** — service@tenergy.com

**Subject** — Custom 31005-06 for a mobile robot with an 8.20 V onboard charger

Hello Tenergy team,

Could you quote one engineering sample and a quantity of five for a flat 2S2P LG MJ1 Li-ion pack based on your 31005-06? Please include the custom part number, minimum order, lead time, customization fees and a dimensioned drawing. This is a feasibility and pricing inquiry only.

Our robot uses a 7.2 V nominal, 7 Ah pack with a single protected port for charging and discharge. We need at least 10 A continuous through the complete harness. The estimated simultaneous load is about 9.1 A before startup transients. We expect to mount the 73 × 70 × 20 mm body in an 85 × 90 × 25 mm installation space.

**Can you confirm in writing that the pack balances both series groups during repeated charging to 8.20 V?** Our TI BQ25886 regulates at 8.159–8.241 V at the charger, with further voltage drop through the protection circuit and harness. We cannot rely on reaching 4.2 V per group. Please provide balance start voltage, differential threshold, current and evidence of effective balancing at this reduced voltage. If this model is unsuitable, please suggest a compatible factory alternative.

Please also provide the following for the exact assembly.

- Cell model, minimum capacity, internal resistance, continuous and pulse limits by temperature and duration, fault current, per-group protection thresholds, delays and recovery procedure after overdischarge or short circuit.
- Acceptable charger limits and tolerances for the robot switched off. Our targets are 1.024 A nominal constant current (roughly 0.94–1.11 A estimated), about 102 mA precharge and termination, fast-charge transition near 6 V, automatic recharge near 8.0 V and a nominal 12-hour safety timer. Please confirm cell temperature limits and any restrictions on reduced-voltage charging or remaining connected after termination.
- A factory-installed insulated SEMITEC 103AT-2 thermistor bonded to a cell, with placement drawing and resistance curve. Provide an independent floating pair to a JST PHR-2 plug, pin 1 sensor and pin 2 return.
- A shrouded female XT30 cable connector mating with Amass XT30PW-M30.G.Y, flexible 16 AWG copper if suitable, strain relief and a fuse close to positive. Please advise on a 10 A MINI fuse, holder and lead ratings. Show the mating face with molded polarity marks, wire exit, maximum wrapped dimensions, mass and available lead lengths. We will confirm routing before drawing approval.

Please identify any exceptions and provide the pack specification and shipping documentation applicable to this configuration.

Thank you,

AMIR project
