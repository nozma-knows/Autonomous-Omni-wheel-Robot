# AMIR project instructions

Build one robot for fun, learning robotics and autonomous navigation in an
apartment. The custom PCB should simplify wiring and fit the chassis.
Integrate existing solutions. Design for this prototype only.

## Assembly requirement

JLCPCB must fabricate the PCB and place and solder every board component,
including connectors. The user should receive a fully assembled board.
Do not plan on hand soldering or give preference to parts the user owns.

## Order of preference for each PCB function

1. Find a stock IC that JLCPCB can assemble. Prefer a simple manufacturer
   reference circuit with few external parts. Keep all required support
   and safety components.
2. If the IC solution is complex, look for a proven integrated module
   that JLCPCB can place and solder directly onto the board.
3. If neither works, explain the obstacle and the simplest alternatives.
   Ask before changing the requirements or designing a subsystem from scratch.

## How to evaluate a solution

- Give the exact part number, manufacturer reference circuit, required
  external parts and JLCPCB part codes. Verify stock and assembly eligibility
  for the whole circuit. Flag anything unverified before recommending it.
- Judge simplicity across the complete robot. Include wiring, firmware,
  layout and debugging effort. Avoid features for hypothetical future needs.
- Separate user requirements and verified physical limits from suggestions.
  Revisit assumptions when complexity grows. Give independent advice and
  explain what evidence or priority changed when revising a recommendation.
- Rev A.3 is reference material. Keep its safety holds on that hardware.
  Its architecture and 8.2 V charge target are optional for a new design.
- Keep a dedicated USB-C charging port accessible with the robot assembled.
  The battery stays installed and the robot power cable stays connected.
  No cable swapping. Prefer the port and a highly integrated standalone
  charger IC on the controller PCB, using the vendor's reference circuit
  and a retail 2S pack. Look first for built-in cell protection and
  documented balance management. A bare RC LiPo requires separate protection.
  Keep charging disabled until cell limits, balancing and installed charging
  are verified. A pack-mounted charger is a fallback
  requiring approval. No custom battery, manufacturer outreach or charger
  design from scratch.
- Target one shared 5 V main converter, a protected Pi feed, a separately
  interruptible wheel branch and local 3.3 V for logic. Accept lower wheel
  performance. Check delivered voltage, noise and braking before layout.
- Use STM32 firmware for normal stops, command expiry, fault handling and
  scanner spin. Keep a physical wheel cutoff, hardware default-off inhibit,
  independent watchdog, USB drive veto and encoder level shifting. Keep the
  project safety holds on existing schematics.
