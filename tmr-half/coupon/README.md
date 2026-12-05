# TMR half test coupon, rev A

A 2 × 3 key test board for the [TMR half](../README.md) keyboard. It tests the proposed DRV5055A3 Hall sensor, dual 16:1 muxes and switchable sensor rails before choosing the 28-key board configuration in [design-decisions.md](../design-decisions.md).

**D21 is ready for independent design review, not for ordering.** The renders and `fab/` reflect the six-pixel two-layer copper and passed the software gates. Proposed D21 is for nominal 1.2 mm bare boards and hand soldering. Nothing has been measured on hardware, and ordering needs the owner's approval ([AGENTS.md](../AGENTS.md)).

![Top side](docs/board-top.png)

![Bottom side](docs/board-bottom.png)

The schematic is [tmr-coupon.kicad_sch](tmr-coupon.kicad_sch) ([picture](docs/schematic.png)). The board is [tmr-coupon.kicad_pcb](tmr-coupon.kicad_pcb). Both open in KiCad 10.

## What it tests

| Question | How the coupon answers it |
| --- | --- |
| How strong is the field at rest and at bottom-out? | Six Hall cells at the Partial-Gauss position. T1 compares travel swing and A3 clipping margin on 1.2 mm and 1.6 mm boards. |
| Is the cheap 74HC4067 fast enough? | Both muxes are the CD74HC4067SM96 proposed in D7, wired the way the full board would be. |
| How quiet is the baseline build? | Both rails use 100 nF per sensor. Direct output-capacitor positions are empty per TI's stability guidance. T2 measures noise and any benefit from averaging. |
| What does pulsing the sensor power cost? | Each rail has a switch, a 4.7 Ω current shunt and a voltage monitor. T5 measures current; T6 checks when a key reading becomes valid after power-on. |
| Does an RC filter in front of the ADC help? | 0 Ω links and empty capacitor pads sit at both ADC inputs. |
| Does the optional battery path work? | The JST-PH connector feeds the module's B+ pad through Q3 and a slide switch. A warning LED is connected on the battery side of both. |

## How the circuit works

The six underside per-key LEDs use their own default-off switch from the module 3.3 V header supply, not a second USB port, RAW/B+ or a translator. The Hall placement and bank topology do not change. See [lighting](docs/lighting.md) for stock, iron assembly, PWM current, GPIO and separate control from P0.13.

A short tour for someone new to analog circuits.

- **Sensor cell.** Each key has a DRV5055A3QDBZR on the bottom of the board, 4.40 mm south of the switch centre (**drawing**). Pin 1 is VCC, pin 2 OUT, and pin 3 GND. Both magnet polarities are readable; T1 determines whether a press increases or decreases the reading.
- **Multiplexer.** The controller only has three free analog inputs, so a 16:1 analog switch (U7, U8) picks one sensor at a time and connects it to one ADC pin. Four select lines S0–S3 carry a binary address from 0 to 15. Both muxes share the select lines, so both muxes present their selected inputs at once. The SAADC samples the two inputs sequentially.
- **Channel map.** Key inputs on each mux are separated by grounded inputs. Key and ground addresses: Addresses 1, 3 and 5 carry K1/K2/K3 on A and K4/K5/K6 on B. Addresses 0, 2, 4, 6 and 8–15 read ground. Rail-monitor addresses: Both monitors use address 7. Grounded addresses give a zero reading for offset and settling tests.
- **Rail switch.** Q1 and Q2 are P-channel MOSFETs between the module's 3.3 V pin and the two sensor rails. Each 100 kΩ gate pull-down keeps its rail on by default. A high on PWR_A_N or PWR_B_N turns that rail off.
- **Shunt.** R5/R6 are 4.7 Ω; 1 mV across either corresponds to about 0.213 mA. See the loaded-voltage and current checks below.
- **Rail monitor.** Each pair of 10 kΩ resistors halves the sensor rail into MON. Its 100 pF capacitor filters the divider node. MON measures voltage; measure the drop across R5/R6 for current. For calibration use the same-rail ground-subtracted ratio and reject samples outside the verified rail window. See [Supply and reference](../analog-readout.md#supply-and-reference).
- **ADC filter pads.** R11 and R12 are 0 Ω links and C19 and C20 are empty. To try a filter, replace a link with a series resistor before fitting its corresponding ADC-side cap. Keep the six direct OUT cap positions empty.

### Sensor rail budget

The [TI Rev. C §§5.3 and 5.5](https://www.ti.com/lit/ds/symlink/drv5055.pdf) operating range is 3.0–3.63 V, with 2 mA typical and 4 mA maximum per sensor at 3.3 V and zero field (**drawing**). Three sensors plus the 20 kΩ MON divider draw roughly 6.16 mA typical or 12.17 mA at that specified maximum. At nominal 3.3 V, even 10 Ω would leave approximately 3.18 V at 12.17 mA. The older [TI Rev. B §6.5](https://www.mouser.com/datasheet/2/405/1/drv5055-2402798.pdf) table lists 6/10 mA typical/max without a voltage-specific test condition. With an unknown vendor lot, 30.18 mA and a 10 Ω shunt would drop about 0.302 V even before the FET and trace losses.

Keep the new 4.7 Ω ±1% shunts. The [AO3401A datasheet, p. 2](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf) gives 85 mΩ maximum at −2.5 V gate drive under its room-temperature test condition (**drawing**). Allow 0.15 Ω for the on FET and 0.10 Ω for the remaining path (**allowances**). At 30.19 mA and +1% shunt tolerance, the path drop is about 0.151 V; a loaded 3.30 V source then leaves about 3.15 V. For the Rev. C case the corresponding drop is about 0.061 V. Require at least 3.16 V on the loaded module output and verify 3.0–3.63 V at the sensors whenever readings are accepted, on USB and over the intended battery range. Measure both rails and the worst key positions. Capture turn-on droop at J3 and check directly at the farthest sensor if the margin is small. This is a calculated design budget; clone output tolerance, FET temperature, actual lot current and inrush need bench verification.

The narrower Hall supply window can end battery scanning before the cell is exhausted. In T5, measure loaded module VCC against cell voltage and record the lowest cell voltage that keeps every sensor at or above 3.0 V during scanning. Firmware must suspend scanning below that floor; include measurement and operating margin when setting the threshold and verify it in T7. A cell floor around 3.3–3.4 V is an unverified **allowance** because the clone LDO and its dropout are unknown.

For T6, a stiff 3.3 V source, discharged 300 nF of bypass per bank, instantaneous switch-on and a 4.7 Ω shunt plus 0.15 Ω FET give about 0.68 A initial peak and a time constant of about 1.5 µs per rail (**allowance**). Real switch rise time, regulator response and wiring change that pulse. Start with one rail at a time and scope droop.

The nominal shunt drop is about 29 mV typical or 57 mV at 12.17 mA, and about 142 mV at the older current limit (**allowances**). Subtract the divider current using the local sensor rail divided by 20 kΩ. A drop above the Rev. C expectation is a reason to check part marking, lot and rail behavior before treating it as an assembly fault. Stop if the measured sensor rail is below 3.0 V after settling or the corrected current exceeds the older bound plus measurement uncertainty.

## Pin map

Controller pads as seen from the top with USB at the top edge. Pin names follow the [nice!nano v2 pinout](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/).

| Signal | nRF pin | Pro Micro name | Notes |
| --- | --- | --- | --- |
| LED_DATA | P0.06 | D0 | 4 MHz SPI MOSI with encoded pixels; low or high-Z before gating |
| LED_EN_N | P0.08 | D1 | Active-low open-drain lighting gate, not module ext-power |
| S0, S1, S2, S3 | P0.17, P0.20, P0.22, P0.24 | D2, D3, D4, D5 | Mux address, S0 is the low bit |
| MUX_EN_N | P1.00 | D6 | Low enables both muxes. Pulled low by R13, so it can be left alone. |
| PWR_A_N | P0.11 | D7 | High turns rail A off. Leave floating or low for always on. |
| PWR_B_N | P1.04 | D8 | High turns rail B off. Use standard drive and low-frequency switching per the [Nordic pin table](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html) (**drawing**). |
| AIN_A | P0.02 / AIN0 | | Mux A output (K1–K3) |
| AIN_B | P0.29 / AIN5 | | Mux B output (K4–K6) |
| AIN_SPARE | P0.31 / AIN7 | | Only goes to J3 pin 8. Configure as an output driven low when unused. |
| VCC | 3.3 V pin | | Supplies the muxes and both rail switches |
| B+ | battery pin | RAW position | From J1 through Q3 and S1. Verify B+ on your actual clone. |

Debug header J3 is vertical, pad 1 nearest the top edge. In pad order: GND, 3V3, SWA (before A shunt), VSA (after A shunt), SWB, VSB, S0, A7, MXB, MXA. The labels are on the bottom.

J3 is an exposed bench header, without added ESD protection or a fuse. Clip ground first and attach insulated probes with power off. Do not bridge 3V3 or either rail to a mux output; never drive J3 pin 8 while P0.31 is driving it low. Rev A has no S0–S3 pulls. While those GPIOs are high-impedance (reset, bootloader, or sleep modes that release them), the mux channel is undefined and floating input levels can increase supply current. Drive the selects to a known level before sampling and park them before sleep if the GPIO state is retained. Full-board pull-downs are Proposed in D19.

## Layout

| Item | Value |
| --- | --- |
| Board | 92 × 50 mm, 2 layers, 2 mm corner radius (**drawing**), nominal 1.2 mm for D21. |
| Keys | 19.05 mm pitch, 3 columns × 2 rows |
| Assembled parts | Bare PCB order only; all circuitry on the bottom is intended for iron assembly. |
| Hand-fitted | Controller on the top, six switches pressed in from the top, six reverse-mounted pixels from underneath. |
| Mounting | Four M2 holes at 3 mm from each corner |
| Antenna | No copper on either layer under the controller's antenna end |
| Battery | J1 opens toward the bottom edge. S1's lever extends 1.00 mm past the edge and its body stops 0.50 mm short (nominal drawing geometry). |
| Decoration | Quadtree Truchet pattern on both silkscreen layers, see [Decorative silkscreen](#decorative-silkscreen) |

Run T1 initially at the chosen 1.2 mm only; the original A/B comparison is optional follow-up and outside D21. Gateron shows the sensor under a 1.20 mm PCB beside a 1.20 ± 0.05 mm mechanical dimension ([KS-33D drawing, p. 7](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf), **drawing**). JLCPCB's [rigid PCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) list ±10% thickness tolerance at 1.0 mm and above, so measure the bare edge of each finished board. Dry-fit everything. Check that the switch bodies sit flat, header pins protrude far enough to solder, locator pegs do not foul the mounts and M2 screws engage without bottoming out. Retention without a plate is still untested.

Design rules used, against [JLCPCB's published limits](https://jlcpcb.com/capabilities/pcb-capabilities) for 2-layer 1 oz boards:

| Rule | This board | JLCPCB minimum |
| --- | --- | --- |
| Track width | 0.20 signal class, 0.40 Hall power class, 0.45 LED power class, 0.15 absolute minimum | 0.10 |
| Clearance | 0.20 | 0.10 |
| Via | 0.60 pad, 0.30 hole | 0.25 pad, 0.15 hole |
| Copper to board edge or optical window | 0.30 DRC, 0.40 pour (generated Gerber to routed centreline) | 0.20 fabrication; >0.30 for Economic assembly traces |
| Copper to unplated hole | 0.30 | 0.20 |
| Silkscreen text height | 1.0 | 1.0 |
| Silkscreen line width | 0.15 text strokes; 0.30 thinnest pattern feature | 0.15 |
| Silkscreen to pad | 0.30 for the pattern | 0.15 |

The [analog layout gate](tools/check_analog.py) measures track and via proximity from address/control, reset, battery, rails, gates, MON and LED nets, including MON and AIN_SPARE as victims. A sensor's own supply near its VCC pad is reported separately within a 1.5 mm escape radius (**allowance**). Historical exceptions are specific to their net pairs; D21 does not waive them or the original ground-reference floors. Do not sample during reset or VCC transitions. T2–T4 and T9 still have to measure actual signal effects.

The table gives the pre-Hall geometry, Hall-only D20 copper, and the proposed D21 route. These are CAD measurements, not bench results. The regression floors are unchanged.

| Net | Original coverage (%) | D20 coverage (%) | D21 coverage (%) | Regression floor (%) |
| --- | ---: | ---: | ---: | ---: |
| OUT1 | 74.0 | 67.7 | 89.2 | 64 |
| OUT2 | 52.9 | 60.8 | 100.0 | 57 |
| OUT3 | 45.2 | 85.0 | 84.8 | 82 |
| OUT4 | 42.4 | 78.9 | 90.1 | 75 |
| OUT5 | 31.5 | 100.0 | 100.0 | 97 |
| OUT6 | 48.0 | 80.8 | 95.1 | 77 |
| MUXA | 55.3 | 47.2 | 74.8 | 44 |
| MUXB | 54.5 | 65.9 | 66.7 | 62 |
| AIN_A | 0.0 | 58.9 | 77.4 | 55 |
| AIN_B | 0.0 | 59.1 | 77.4 | 56 |

The [mechanical report](reports/mechanical.json) checks land-to-hole clearance, the battery trace widths, the pixel orientation and switch-to-pixel offsets. Bypass pad centre distances do not measure the electrical loop length.

## Parts

The full list with part numbers is [bom.csv](bom.csv). The files JLCPCB needs are in [fab/](fab).

| Refs | Part | LCSC | JLC class |
| --- | --- | --- | --- |
| U1–U6 | TI DRV5055A3QDBZR, DBZ SOT-23 | [C266128](https://jlcpcb.com/partdetail/TexasInstruments-DRV5055A3QDBZR/C266128) | Extended |
| U7, U8 | TI CD74HC4067SM96, SSOP-24 | [C98457](https://www.lcsc.com/product-detail/C98457.html) | Extended |
| Q1–Q3 | AO3401A P-MOSFET, SOT-23 | C15127 | Basic |
| J1 | JST S2B-PH-SM4-TB(LF)(SN) | C295747 | Extended |
| S1 | C&K PCM12SMTR, 300 mA at 6 V DC | [C221841](https://jlcpcb.com/partdetail/CK-PCM12SMTR/C221841) | Extended |
| D1 | KENTO KT-0603R red warning LED | [C2286](https://jlcpcb.com/partdetail/C2286) | Basic |
| R15 | 1 kΩ 0603WAF1001T5E | [C21190](https://jlcpcb.com/partdetail/C21190) | Basic |
| C1–C8 | 100 nF 0603 | C14663 | Basic |
| C17, C18 | 100 pF C0G 0603, MON | C14858 | Basic |
| C9 | 1 µF 0603 | C15849 | Basic |
| R1, R2 / R3, R4 / R5, R6 | 100 Ω / 100 kΩ / 4.7 Ω 0603 | C22775 / C25803 / [C23164](https://jlcpcb.com/partdetail/C23164) | Basic |
| R7–R10, R13 / R11, R12 | 10 kΩ / 0 Ω 0603 | C25804 / C21189 | Basic |

Leave C11–C16 (direct OUT capacitor positions) and C19/C20 (optional ADC filters) unfitted. The stencil omits their paste apertures; copper and solder mask remain for hand fitting if needed. TI [Rev. C §7.1.3](https://www.ti.com/lit/ds/symlink/drv5055.pdf) warns that a capacitor directly on OUT can destabilize it. [§7.4](https://www.ti.com/lit/ds/symlink/drv5055.pdf) recommends at least 10 nF close to VCC. The original nominal 10 nF on rail B leaves no tolerance or derating margin, so both rails now use 100 nF per sensor. The 100 pF MON caps see the 10 kΩ/10 kΩ dividers rather than OUT.

You supply and fit by hand:

- The nice!nano v2 clone.
- Six Gateron Low Profile Magnetic Jade Pro switches. [NuPhy](https://nuphy.com/products/gateron-low-profile-magnetic-jade-pro-switches) sells them in packs of 70 or 90.
- Four brass or nylon M2 standoffs and screws. Start with 8 mm or taller (**allowance**). Avoid steel near the magnets. From board coordinates, the nearest mounting hole is H1, 15.207 mm centre-to-centre from K1. The closest S1/J1 metal mounting-land centre is 18.742 mm from K6. This is a PCB measurement, not a magnetic field measurement.
- Optional: a 1-cell LiPo with a JST-PH plug such as [Adafruit 1578](https://www.adafruit.com/product/1578), keycaps, and a 10-pin header for J3.

### Sensor stock

The owner reported 6,027 pieces at about $0.52 each at the last [JLCPCB C266128](https://jlcpcb.com/partdetail/TexasInstruments-DRV5055A3QDBZR/C266128) check. That snapshot does not reserve stock or include Extended fees. Each assembled coupon needs six plus any assembly allowance. Verify the live part choice and quote before release. If hand fitting instead, deselect U1–U6 in the assembly order and use the exact [LCSC C266128](https://www.lcsc.com/product-detail/Magnetic-Sensors_Texas-Instruments-DRV5055A3QDBZR_C266128.html) or the same TI MPN from another distributor. Source risk remains: one silicon supplier and one qualified gain/package. Check the exact marking and orientation before soldering.

[MDT TMR2617S-AAC-0.500-500 / C55130211](https://jlcpcb.com/partdetail/58850683-TMR2617S_AAC_0_500500/C55130211) was the original D6 choice. It showed zero stock at JLCPCB and LCSC on 2026-11-27, and JLCPCB denied the owner's preorder. Keep it as a documented alternate if sourcing recovers. It needs its own assembly and calibration review before use; do not substitute it in this Hall build. See [D6 and D20](../design-decisions.md#hall-substitution) for the package and transfer-function evidence.

### Decorative silkscreen

Both sides carry a crop of the [quadtree Truchet pattern](../../silkscreen-patterns/) (pattern 03), enlarged so the lines print thicker. It is cosmetic and connects to nothing.

| Item | Value |
| --- | --- |
| Source | `silkscreen-patterns/svg/03_quadtree_truchet.svg`, 400 × 250 mm |
| Zoom | 2×, so the board shows a 46 × 25 mm window of the source |
| Window, top side | Top-left corner at (90, 95) mm in the source |
| Window, bottom side | Top-left corner at (300, 150) mm in the source |
| Stroke widths | 0.78, 1.56 and 2.80 mm (source strokes 0.39, 0.78 and 1.40 mm, **drawing**) |
| Ink | 247.5 mm² in 20 areas on top, 392.2 mm² in 24 areas on the bottom (generated-board measurement) |

Every functional mark takes priority over the pattern. [tools/silk_pattern.py](tools/silk_pattern.py) turns the strokes into filled areas and cuts away anything closer than these distances:

| Kept clear of | Distance (**allowance**) |
| --- | --- |
| Pads, holes, part courtyards and silkscreen lines | 0.30 mm |
| Text labels | 0.45 mm around the label's box |
| Board edge | 0.60 mm |
| M2 mounting holes | The 5.1 mm screw-head courtyard plus 0.30 mm, on both sides |

Gaps between keepouts narrower than 1.0 mm stay empty. Leftover pieces thinner than 0.30 mm, smaller than 4 mm² or shorter than 4.5 mm are dropped. [tools/check_silk.py](tools/check_silk.py) measures the decorative ink on the routed board: 0.299 mm from the closest pad, hole or mark (the 0.30 mm target less polygon rounding) and 0.625 mm from the board edge ([decoration report](reports/silk-clearance.json)). The plotted legend as a whole comes within 0.345 mm on top and 0.425 mm on the bottom ([Gerber read-back](reports/gerber-silk.json)).

Two things to know:

- The six front 14 × 14 mm seating squares exclude all legend ink. The LED cues are outside them.
- Vias are tented. The [silk read-back report](reports/gerber-silk.json) measures 10 via holes under plotted ink on the top and 18 on the bottom.

To change the look, edit `ZOOM` or `CROP` in `silk_pattern.py` and run `tools/build.sh`. Copper is untouched, so no reroute is needed.

## Ordering at JLCPCB

For D21, stop before upload or order and obtain owner release. The intended configuration is one nominal 1.2 mm bare board design, no stencil or assembly service required. The existing JLC BOM/CPL stay as historical assembly data and exclude hand-fit RGB components. The earlier assembled 1.2/1.6 mm comparison steps below are historical, not instructions for this ARGB coupon. Orderable DigiKey Canada IDs for D21 are in [bom.csv](bom.csv); migration of the existing assembly BOM and warning LED is separate.

Wait for the owner's approval before buying anything. The proposed comparison is one assembled batch at nominal 1.2 mm and one at 1.6 mm. A cheaper option is one assembled thickness plus bare boards at the other thickness. Populate at least one bare board with the same parts and capacitor options before comparing. Choose at order time.

1. Upload `fab/tmr-coupon-revA-gerbers.zip` for each thickness. Confirm the detected 92 × 50 mm outline and two layers (**drawing**).
2. Set the chosen thickness. [JLCPCB Economic PCB Assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) list both thicknesses for a single board of this size. Choose green solder mask and explicitly select lead-free HASL if available for both thicknesses (Proposed); use the same finish and mask for the comparison. Choose “Order Number (Specify Position)” if using the bottom-side placeholder.
3. Turn on Economic PCB Assembly and select **Bottom Side** for the assembled batch or batches. Two or five boards per assembled batch fit the published two-layer green/HASL options.
4. Upload `fab/tmr-coupon-revA-bom-jlc.csv` and `fab/tmr-coupon-revA-cpl-jlc.csv`. Check the fitted lines match the export: 15 BOM lines, 40 placements. U1–U6 must be C266128. C11–C16 must be absent, while C17/C18 must be fitted.
5. For a complete assembly, stop unless the sensors are available in the JLCPCB parts library for your order. See [Sensor stock](#sensor-stock).
6. Inspect the placement preview before paying. Check mux pin 1 at the triangles, each sensor's pin 1 on the PCB VCC pad, MOSFET pads, the warning LED polarity, and the J1 opening and S1 lever toward the edge. Confirm S1's two pegs centre over the two Ø0.90 mm holes and each sensor body centre is 4.40 mm south of its switch centre (**drawing**). The offline gate uses the exact C266128 library model and emits 90° for each sensor, but the assembler preview and production file must still agree with the numbered board pads.
7. Account for the edge conflict. S1's body is 0.50 mm inside the nominal routed edge, but its lever overhangs by 1.00 mm; J1 mates toward the same edge. The [Economic FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2) asks for more than 0.30 mm clearance for traces and components and quotes about 0.20 mm routing tolerance; the [assembly terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) call for at least 2.5 mm for component bodies. A copper-rule pass does not clear the assembly envelope. Plan for one of three outcomes: an engineering query/hold for Economic assembly, Standard assembly with removable rails and actuator clearance, or deselect S1 in the assembly order and hand-fit it after depaneling.
8. Review the tooling and final production file. The [after-sales FAQ](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq) says Economic assembly typically adds two or three Ø1.152 mm NPTH tooling holes near the corners. Use blank corner locations where possible; corner copper is ground only, not a licence to cut a stitch, interfere with an M2 hole, or cut live copper elsewhere. Confirm the tooling holes, rails, fitted part list and placement/polarity in the live production file under Order History before release. Do not assume it matches the preview.

### Before you pay

- **Sensor supply:** Verify the exact DRV5055A3QDBZR, C266128, enough stock for six per board plus allowance, and the all-in Extended fee. Check whether lot/date-code data are available; budget for the older current limit until T5. If unavailable, use the exact same MPN for the documented hand-solder route.
- **Thickness:** Choose the D12 plan for the 1.2 mm and 1.6 mm comparison, with matching parts, mask and finish.
- **Edge assembly:** Accept the S1 overhang risk and choose an assembly fallback. Check the new tooling holes and how any rails clear the actuator and J1.
- **Battery:** Accept that reverse pack + USB + S1 on remains unprotected. Use the first-connection procedure each time and accept the Proposed D18 LED limitation separately. Plan for the narrower Hall supply window to shorten usable battery range: measure loaded module VCC versus cell voltage, record the lowest cell voltage that keeps every sensor at or above 3.0 V, and require firmware to suspend scanning below it. The 3.3–3.4 V cell estimate is an unverified **allowance** because the clone LDO is unknown.
- **Test firmware:** Plan the bare-metal T3/T6 timing test; it is not implemented, and the ZMK sketch does not replace it.
- **Clone checks:** Verify B+, VCC and P0.13 on the actual controller before soldering. If possible load-test VCC first at the two-rail legacy allowance of about 61 mA plus mux load. It must stay at or above 3.16 V on USB and the intended battery range; otherwise change the power path or module before relying on the Hall build.
- **Placement:** Complete step 6, including both S1 pegs and pin 1 and body centring for all six DBZ parts. Confirm the final production file and that C11–C16 and C19/C20 are unfitted and have no paste openings.
- **Ground reference:** Accept 47.2% under MUXA and 65.9% under MUXB as coupon limits, not full-board targets.
- **Extended fees:** Check the live quote for all four Extended lines (sensors, S1, muxes and J1). No fee amount has been verified.

## Assembly and bring-up

### Check your clone before soldering

1. Find the clone's B+ from its pinout or schematic. Compare the physical pad against the coupon footprint with USB pointing toward the same edge. Use continuity with all power removed if you need to confirm a connection. The RAW position alone does not identify a battery input.
2. Power the loose module from USB, with no battery. Measure its 3.3 V/VCC pin against GND and record the voltage. Keep the probes from bridging adjacent pads.
3. With test firmware on the loose module, drive P0.13 high and low and measure VCC in each state. ZMK's [genuine nice!nano v2 board file](https://github.com/zmkfirmware/zmk/blob/main/app/boards/nicekeyboards/nice_nano/nice_nano_nrf52840_zmk_2_0_0.overlay) enables VCC with P0.13 high (**drawing**). Verify your clone's behavior before using the pin. Leave external power enabled for the coupon. If B+ or VCC does not match the footprint, stop before soldering.

### Assembly

1. Inspect the bottom side. U7 and U8 pin 1 at the triangle. No solder bridges on the mux pins.
2. With nothing else attached, measure resistance between J3 pin 1 (GND) and pin 2 (3V3). It should not read as a short.
3. Solder the controller on the top side with its chips facing up and USB at the board edge. Pad 1 (square) is P0.06. Sockets or pin headers are fine.
4. Press the switches in from the top with the LED windows toward the LED marks. With no plate, the locating posts can let a switch lift or tilt. Keep each housing flat against the board, press straight down, and check that it returns to its seat. If needed, hold the housing down from its sides or tack it with removable tape away from the seating surface. Use the same method for both thicknesses.
5. Fit standoffs.
6. Plug in USB. Measure 3.3 V between GND and 3V3 on J3, and about 3.3 V on VSA and VSB.
7. Measure across each shunt from its switch side to its sensor side. The Rev. C nominal drop is about 29 mV typical and about 57 mV at its specified current maximum; see T5 for the older limit. On J3, measure SWA (3) minus VSA (4), or SWB (5) minus VSB (6). Verify VSA/VSB before reading keys.

### Optional battery

Use a compatible single-cell LiPo. Leave the module's charge-boost jumper open. The genuine nice!nano normally charges at about 100 mA and its boost setting is about 500 mA ([nice!nano FAQ](https://nicekeyboards.com/docs/nice-nano/faq/) and [battery guidance](https://nicekeyboards.com/docs/nice-nano/)). The [documented SuperMini version](https://wiki.icbbuy.com/doku.php?id=developmentboard:nrf52840) lists 100 mA normally and 300 mA with boost. Check both the module and the battery manufacturer's allowed charge current before using battery power. The switch is C&K PCM12SMTR, rated 300 mA at 6 V DC ([manufacturer datasheet, pp. 1–2](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-pcm-series-datasheet?assetguid=d2f6a96c-7a9a-4c4e-a5aa-4fe3075dffe5), **drawing**); 300 mA would use its entire current rating and 500 mA exceeds it. [JLCPCB C221841](https://jlcpcb.com/partdetail/CK-PCM12SMTR/C221841) showed 7,232 in stock, Extended, minimum one on 2026-11-27.

1. Unplug USB. Set S1 to OFF. Verify the lever positions at the switch terminals with continuity while the board is unpowered. Compare the loose pack contacts with the connector's `+` marking using a meter. JST-PH plugs come wired in both polarities ([SparkFun JST-PH guide](https://learn.sparkfun.com/tutorials/single-cell-lipo-battery-care/jst-ph-connectors)).
2. With USB still unplugged and S1 still OFF, plug in the pack. The reverse-polarity warning LED must stay dark. If it lights, unplug the pack and stop.
3. Confirm with a meter that J1 pin 1 is positive relative to board GND, using accessible pads or test points. A dark LED alone does not prove correct polarity. If the reading is missing, negative or unclear, unplug the pack and investigate. Switch on only after a positive meter reading.

To check that the `POLARITY` LED works, use no battery, unplug USB and set S1 OFF. Use a floating bench supply set to 3.0 V with a 3 mA current limit (**test allowance**). With its output off, connect supply positive to board GND (J1.2) and negative to J1.1. Briefly enable the output and verify that D1 lights; disable it and disconnect both leads before attaching a pack or USB. If it does not light, stop and inspect D1, R15 and the connections. Never intentionally reverse a real pack. A dark LED does not prove correct polarity: use the meter check above.

The D1 indicator (KT-0603R) anode goes to GND and its cathode goes through R15 (1 kΩ) to raw J1 pin 1. That lets it light with a reversed pack even while S1 is off. With a reversed 3.0–4.2 V pack the current is roughly 1–2.5 mA (estimate). A correctly connected fully charged 4.2 V pack reverse-biases D1 continuously, even with S1 OFF: 0.8 V below its 5 V absolute maximum, not a lifetime guarantee. [KENTO, pp. 2–3](https://www.lcsc.com/datasheet/lcsc_datasheet_1810231112_Hubei-KENTO-Elec-KT-0603R_C2286.pdf) specifies up to 5 µA reverse leakage at 5 V and 25 °C (**datasheet test condition**, not a measured 4.2 V drain or a hot limit). No extra diode in rev A. Continuous reverse bias, off-state drain and silent indicator failure are limits proposed for owner acceptance in D18.

| Pack and power state | Expected behavior |
| --- | --- |
| Correct pack, S1 on, USB absent | The pack starts powering the module through Q3's body diode. Q3 then turns on and carries the battery current with less voltage drop. |
| Correct pack, S1 on, USB present | The module can charge the pack through the turned-on Q3. Leave boost open and check the pack's allowed charging current. |
| Reversed pack, USB absent | Q3 normally blocks the negative pack voltage from B+. Its body diode is reverse-biased. The warning LED can light with S1 in either position. |
| Reversed pack, USB present, S1 off | S1's open throw isolates the charger B+ path. The raw-pack warning LED can still light. Do not intentionally test a reversed pack with USB attached. |
| Reversed pack, USB present, S1 on | The charger can raise B+ and turn Q3 on. Current can then flow from the charger through Q3 toward the reversed pack. The charger and the impedances of the module, pack and wiring affect that current. No safe current or Q3 dissipation can be claimed for this fault. |
| No pack, USB present | The module should run from USB. Keep S1 off before fitting a pack. With S1 on, some chargers may put voltage on the empty battery connector through Q3. |

Q3 is an AO3401A. Pin 1 is gate, pin 2 source and pin 3 drain; its body diode points from the raw-pack drain toward the switch-side source ([AOS datasheet, pp. 1–2](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf), **drawing**). Once on, a 3.0 V cell gives roughly −3.0 V gate-to-source drive. The datasheet specifies up to 85 mΩ at −2.5 V under its room-temperature test condition, equivalent to about 8.5 mV at 100 mA as a nominal design estimate. A 4.2 V cell gives about −4.2 V drive, inside the ±12 V absolute limit. The gate pull-down sets the DC voltage; its exact value mainly affects switching and susceptibility to leakage because a MOSFET gate draws little steady current.

## Test plan

These measurements are still to be made. Record the operator, instrument or firmware revision, supply, ADC settings, fitted capacitors, board thickness and raw data in [design-decisions.md](../design-decisions.md). Treat the numerical test thresholds below as **allowances**. Change them only with a recorded reason. Use settled readings as baselines and record raw counts as well as any corrected readings.

The proposed ZMK build in calibration mode can capture raw counts for T1, T2, T4 and T7. T5 needs a meter and T8 needs a meter and a running USB or ZMK build. A small bare-metal test build is needed for T3 and T6. It should use a timer or busy-wait for short delays, control the rail pins, and save samples in memory before printing. ZMK's mux driver sleeps between selecting and reading and has no rail-control output. USB-only serial logging cannot test battery-only operation; for T7 use battery-safe logging or meter readings of the settled mux outputs and their own rail voltages with USB removed.

| # | Test | Method | Pass or decision |
| --- | --- | --- | --- |
| T1 | Field, direction and board thickness | Measure finished thickness at a bare edge. With switch housings flat and the rail on, record each key at rest, through travel and bottomed. Estimate signed field in mT as `(q − 0.500) / (0.015 / 3.3)` where `q = Vout / Vsensor` from the same-rail MON reading. Multiply by ten for gauss. With the magnet's N pole down and the underside sensor's marked face down, [TI Fig. 6-3](https://www.ti.com/lit/ds/symlink/drv5055.pdf) predicts output rising on press. Verify this expectation in T1; it is unmeasured. See [Hall swing and calibration](../analog-readout.md#hall-swing-and-calibration). | Readings change consistently through travel and keep margin from 0.2 V and Vsensor − 0.2 V ([TI §5.6](https://www.ti.com/lit/ds/symlink/drv5055.pdf), **drawing**) and from ADC full scale. Compare the worst endpoint and smallest travel swing by thickness. Set `switch-pressed-is-higher` only after confirming a common direction in each group. |
| T2 | Noise | Log 1,000 settled samples per key at rest on the shipped baseline, 100 nF bypass and no direct output capacitors. Report peak-to-peak and RMS counts, with and without MON correction and averaging. | Choose the smallest averaging window that keeps observed peak-to-peak noise below half the smallest intended trigger step in counts. Measure scan time with that window. If the trigger step is still unknown, report the minimum defensible step and leave this pass open. |
| T3 | Mux settling and stability | On each mux alternate between a bottomed and unpressed key at different readings, and separately between a key and ground and between a key and MON. Test both directions. Busy-wait after the last address GPIO changes, then trigger the ADC. Sweep from 20 µs down to 1 µs, with a longer stable reference delay. Keep ADC acquisition and key positions fixed. On both rails use a low-capacitance scope probe to check AIN_A/AIN_B (J3 MXA/MXB with the fitted 0 Ω links) and one sensor OUT pad per rail. Check that sensor with its channel selected and deselected, at rest and bottomed. | Fail on sustained oscillation and see the T3 remedies below. For settling, use the shortest delay whose repeated mean is within 2 ADC counts of each settled destination in both directions with no repeatable dependence on the previous channel, provided the scan fits the budget with T2 averaging. If noise or uncertainty hides a 2-count shift, the result is inconclusive. |
| T4 | Neighbour crosstalk | Press one key fully while logging each nearest neighbour with its housing held flat. Repeat using a long settle delay to minimise mux history. Compare with T2's idle data. | Repeatable neighbour shifts stay below half the smallest intended trigger step, with noise accounted for. Otherwise estimate the required compensation or revise spacing, retention or layout. |
| T5 | Rail current and voltage | Measure loaded module VCC, both sensor rails and the drop across both shunts, at rest and bottomed. Convert drop using 0.213 mA/mV and subtract the measured local rail / 20 kΩ. Repeat on USB and across the intended battery range, logging loaded module VCC against cell voltage. Check VCC at every sensor and record the lowest cell voltage that keeps them all at or above 3.0 V during scanning. | At 3.3 V expect roughly 6 mA typical and up to 12 mA per bank by Rev. C at zero field. Investigate higher current; 30 mA is the legacy bank allowance. Each sensor must stay within 3.0–3.63 V whenever sampled. Allow for uncertainty and droop. Firmware must suspend scanning below the measured cell floor, with margin; the 3.3–3.4 V estimate is an unverified allowance because the clone LDO is unknown. |
| T6 | Pulsed rail and sensor readiness | On each rail, hold one key at rest, then repeat bottomed. Record a long-on baseline; start each trial from a repeatable off interval and check discharge. Start with one rail at a time; use the estimated 0.68 A initial peak and 1.5 µs time constant per rail at turn-on (allowance) to set up the inrush and droop capture. With sampling stopped and S0–S3 low, switch on the rail, select the key and trigger its first acquisition at a known delay from enable. Sweep 100–600 µs in 50 µs steps, then extend or refine. Scope the local VCC crossing 3.0 V and compare MON separately. | Find the earliest delay whose samples meet T2/T3 limits at that and all later tested delays, then allow measured margin over conditions. Require valid sensor voltage throughout the sampling window. Record lot, supply, bypass, off interval, inrush and repeatability; pulse for battery only after the measured wake, scan and duty cycle fit the chosen targets. |
| T7 | Supply sensitivity and scan cutoff | Keep a key fixed and compare stable USB-only and battery-only operation. Compare raw key and MON readings and the corrected ratio above the T5 floor. Vary cell voltage across the floor, log loaded module VCC versus cell voltage, and reconfirm the lowest cell voltage that keeps every sensor at or above 3.0 V throughout sampling under the intended scan mode. | Keep corrected position within the T2 step budget above cutoff and report how much correction helps. Verify firmware suspends scanning below the measured floor with margin. The narrower Hall supply window can cut off scanning before the cell is exhausted; a 3.3–3.4 V floor is an unverified allowance because the clone LDO is unknown. |
| T8 | Battery path | Follow the first-connection procedure. With correctly wired pack and USB unplugged, check that S1 enables pack operation and OFF stops it. Confirm USB-only operation with the pack disconnected. Then check for charging with the correctly wired, partly discharged pack and S1 on. Verify charge indication or measured charge current without shorting the pack; leave boost open. | Each power mode works as expected; observed charge current is within both the module/switch rating and the pack's charge limit. The warning LED is dark with the correctly wired pack. Never test a reversed pack with USB attached. |

### T9: Per-key lighting (Proposed)

1. Photograph and identify the clone's LDO marking and record its verified rating, dropout and operating conditions if identifiable; otherwise label it unknown. Do not infer the regulator from the genuine module. Inspect fit, chamfer, all windows, minimum web, PCB thickness and switch seating. Capture fixed-position Hall readings with the LEDs absent, installed but unpowered, and powered, to separate metal leadframe effects from current effects.
2. Verify dark at POR, hard reset, suspend and battery cutoff; observe DATA, Q4 gate and LED rail, including the off rail after discharge. Check cold-start inrush from below 0.1 V and record peak R18 current, LED rail bulk discharge, and clone VCC at Q4 during LED power up. Scope the first and final DIN for latch/data margin and drive-low shutdown. Do not intentionally drive DIN high while the installed string is unpowered.
3. Use the one-key cap (each channel ≤10/255). Check all six positions and single-colour channels before changing keys under firmware. Compare blue and white at rest, held travel and bottomed, and at high/low supply. Find and record the dimmest visually usable byte, colour imbalance and visible flicker. Require no lost or misaddressed pixel, resets or flicker. If blue/white is unusable, keep lighting disabled.
4. On USB first, compare LEDs off, capped one-key, and then a separately armed capped six-key white test if earlier tests pass. Scope VCC, both sensor rails and the farthest Hall supply with short ground probing. Capture switching and PWM using both synchronous and asynchronous samples; log 1,000 fixed-position raw and MON-corrected ADC readings per key per mode (same estimator as T2). Stop on regulator overload, sensor rail excursions, lost chain, or repeatable electrical interference. Repeat only passing modes over the intended battery envelope.
5. Pass means module VCC stays ≥3.16 V, actual sensor supplies stay within 3.0–3.63 V during every accepted sample, and the identified regulator stays within rating. Keep total corrected peak-to-peak noise below half the smallest intended trigger step (T2); as initial allowances, limit the additional peak-to-peak noise and fixed-position mean shift relative to LEDs-off each to two 12-bit counts (about 1.6 mV at 3.3 V). Report RMS and raw shifts as well. If the trigger step, regulator or measurement uncertainty prevents a verdict, six-key mode remains validation-only. Scope colour changes and rail minima at the cap; no permission to raise the cap is implied.

### T3 remedies

Base the remedy on where the scope shows the problem:

- **Ringing only at mux common/AIN with a channel selected:** Replace the affected 0 Ω link, R11 or R12, with a series resistor to isolate the ADC-side load. Leave C19/C20 unfitted and repeat T3, probing both J3 (mux side) and the ADC-side AIN.
- **Oscillation at sensor OUT, selected or deselected:** Record the failure. R11/R12 sit after the mux common pin and cannot isolate OUT from its mux input. Rev A has no series footprint at OUT. Record a rev B change to add a series resistor at each sensor OUT before the mux. For a bench diagnostic, consider lifting the affected OUT lead and bridging it to its pad through a resistor if practical, then repeat T3 and record the rework separately.

For T6, three 100 nF bypass caps and the shunt plus FET give a simple rail RC estimate of about 1.5 µs, and 5 kΩ into 100 pF gives MON about 0.5 µs (**allowances**). Neither measures the actual rail edge or sensor settling. [TI Rev. C §6.3.7](https://www.ti.com/lit/ds/symlink/drv5055.pdf) defines startup from local VCC crossing 3.0 V to OUT within 5% of the quiescent output at zero field with no load, but §5.5 no longer lists a time. [TI Rev. B §6.5](https://www.mouser.com/datasheet/2/405/1/drv5055-2402798.pdf) listed 175 µs typical and 330 µs maximum under those unloaded conditions (**historical drawing**). Begin with at least 400 µs from enable as a bench **allowance**, with a long-on reference. This does not guarantee final ADC accuracy at a nonzero field or qualify current production. Use measured T6 readiness plus margin before enabling pulsed sampling, and compare against the [28-key budget](../design-decisions.md#power).

Before switching a sensor rail or the module's 3.3 V supply off, stop ADC sampling and drive S0–S3 low. Keep sampling stopped while the relevant supply is off. Re-enable power before selecting a key and resume readings after the measured wake delay. Leave the mux on its 3.3 V supply when pulsing a sensor rail. If the overall 3.3 V supply is off, keep other signals that reach the mux low or otherwise inactive as well. This avoids feeding unpowered circuitry through a signal pin. See [Circuit rules](../analog-readout.md#circuit-rules-for-the-schematic).

## ZMK starting point

A sketch for [zmk-feature-hall-effect](https://github.com/cr3eperall/zmk-feature-hall-effect) written from its `he,kscan-multiplexer` binding at commit 5ecb125. A stubbed devicetree syntax check is not a Zephyr binding or firmware build; the sketch has not been run.

```dts
/* NRF_SAADC_AIN* comes from <dt-bindings/adc/nrf-adc.h> or nrf-saadc-v3.h, depending on the Zephyr version ZMK pins. */
/* In firmware initialization, drive unused P0.31 (AIN_SPARE/J3.8) low as a GPIO output; do not bind it as an ADC input. */

&adc {
    status = "okay";
    #address-cells = <1>;
    #size-cells = <0>;
    channel@0 {                               /* AIN_A, mux A */
        reg = <0>;
        zephyr,gain = "ADC_GAIN_1_4";
        zephyr,reference = "ADC_REF_VDD_1_4"; /* Full scale follows MCU VDD. Correct with the same-rail MON reading. */
        zephyr,acquisition-time = <ADC_ACQ_TIME(ADC_ACQ_TIME_MICROSECONDS, 10)>;
        zephyr,input-positive = <NRF_SAADC_AIN0>;
        zephyr,resolution = <12>;
    };
    channel@5 {                               /* AIN_B, mux B */
        reg = <5>;
        zephyr,gain = "ADC_GAIN_1_4";
        zephyr,reference = "ADC_REF_VDD_1_4";
        zephyr,acquisition-time = <ADC_ACQ_TIME(ADC_ACQ_TIME_MICROSECONDS, 10)>;
        zephyr,input-positive = <NRF_SAADC_AIN5>;
        zephyr,resolution = <12>;
    };
};

/ {
    kscan0: kscan {
        compatible = "he,kscan-multiplexer";
        address-gpios = <&pro_micro 2 GPIO_ACTIVE_HIGH>, <&pro_micro 3 GPIO_ACTIVE_HIGH>,
                        <&pro_micro 4 GPIO_ACTIVE_HIGH>, <&pro_micro 5 GPIO_ACTIVE_HIGH>;
        address-to-read-delay = <20>;         /* Requested delay in µs; the driver sleeps. */
        calibrate;                            /* prints raw counts per address over the USB console */

        mux_a {
            io-channels = <&adc 0>;
            address-range-min = <0>;
            address-range-max = <7>;
            gnd_a0 {}; k1 {}; gnd_a2 {}; k2 {}; gnd_a4 {}; k3 {}; gnd_a6 {}; rail_a {};
        };
        mux_b {
            io-channels = <&adc 5>;
            address-range-min = <0>;
            address-range-max = <7>;
            gnd_b0 {}; k4 {}; gnd_b2 {}; k5 {}; gnd_b4 {}; k6 {}; gnd_b6 {}; rail_b {};
        };
    };
};
```

D6, D7 and D8 can stay unconfigured: the board's resistors enable the muxes and keep both rails on. Configure P0.31 as an output driven low early in firmware if J3.8 is unused; the sketch only records this requirement. Use `calibrate` to log the raw ADC counts. For normal keyboard operation, remove it, add measured calibration values and map only live key addresses to keys. Keep placeholder entries in address order for any gaps in each group's scanned range. Check polarity per mux with T1; the driver takes `switch-pressed-is-higher` at group level. Build and test this sketch before relying on it.

## Rebuilding

Everything is generated from [tools/design.py](tools/design.py) (parts and nets) and [tools/place_board.py](tools/place_board.py) (positions).

```sh
CAM_PYTHON=/path/to/venv/bin/python tools/build.sh  # uses the checked-in routing
```

| Step | Tool | Gate |
| --- | --- | --- |
| Schematic | `check_schematic.py`, `check_led_faults.py`, KiCad ERC | Manifest pins, independent manufacturer pin tables and critical circuit intent must match KiCad; fault injection checks broken/misordered chain and wrong supply even when schematic and manifest agree on the fault. This cannot verify the actual clone or circuit behaviour. |
| Board | KiCad DRC, `check_mechanical.py` | 0 violations, 0 unconnected and 0 parity errors. Separately checks courtyard coverage/overlap, centre-hole clearance and battery trace width. These do not check physical switch fit or fabrication tolerances. |
| Analog and thermal | `check_analog.py`, KiCad DRC | Measures coupling, reference coverage, ground ties and a filled-zone neck-width screen. DRC checks for two resolved thermal spokes, with the single solid A1.3 through-hole exception. The analog report lists copper area within 1 mm of each pad for two-pad SMD parts; D1 measures 1.31 vs 0.13 mm². This is not a reflow model. |
| Assembly | `export_fab.py`, `check_assembly_bom.py`, `check_cpl.py` | 15 JLC BOM lines, 40 placements. An independent fixture checks every fitted ref's LCSC, MPN and schematic value against the manifest and JLC BOM identities. Maximum datum and peg errors are each under 0.001 mm (0.025 mm each allowed). Worst raw pad mismatch 0.2125 mm, worst residual 0.0750 mm after subtracting measured coupon-pad-minus-EasyEDA-pad deltas (0.100 mm allowed). Still confirm the placement preview and production file. |
| Decoration and legend | `check_silk.py`, `check_gerber_silk.py` | Measures decoration clearance and reads all plotted strokes, board edge, switch seats and via ink. Text height is checked against KiCad graphic geometry; Gerber text is plotted as strokes and has no text-height metadata. |
| CAM read-back | `check_cam.py` | Reads copper/mask/paste, drills and the closed, rounded Edge.Cuts Gerber; measures copper-to-edge by feature type. Checks stencil flashes by reference, including no flashes for DNP pads (140 bottom, zero top). Enforces a 3.85 mm fiducial centre-to-routed-edge minimum (**allowance**: [JLCPCB guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) plus the 0.50 mm copper-pad radius). CAM read-back measures all three at 4.00 mm. Cannot validate the physical board. |

Pinned tools: KiCad 10.0.8 (`kicad/kicad:10.0.8` container) and the Python packages in [CAM requirements](tools/cam-requirements.txt). Reports are in [reports/](reports). The build places footprints from source, replays [the exact tracks and through vias](routing/tmr-coupon.copper.json), and refills both ground layers. FreeRouting 2.5.0 (checksum in `freerouting.sh`) can produce a starting point, but is not part of the checked-in release build. To replace the route after reviewing a new board, run `tools/kicad.sh python3 tools/frozen_copper.py capture path/to/reviewed.kicad_pcb`, then run every gate again. The build reads artwork from `silkscreen-patterns/` at the repo root, so use a full checkout.

Ten footprints are drawn for this project in `footprints.py`, including the reverse-mounted RGB land pattern. The sensor position follows [Partial-Gauss](https://github.com/cr3eperall/partialgauss) (credit: cr3eperall); no files were copied from that project. The other eight use KiCad 10.0.8 standard footprints with legend adjustments.

## Assumptions and unverified items

- Sensor output direction, rest voltage and field strength are estimates until T1.
- CPL rotations are checked against the assembler's library in the build and still need the placement preview. Confirm the pack's actual polarity during bring-up.
- The switch footprint follows the [Gateron KS-33D drawing](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf): Ø5.20 centre hole and two Ø1.70 posts at ±5.08 mm (**drawing**). The posts are symmetric, so the board marks which side the LED window faces.
- Copper to unplated holes is gated at 0.30 mm. Dry-fit the switches and check they sit flat.
- Confirm the clone's B+, VCC and P0.13 operation before soldering. The actual module and its charge current remain unverified.
- No 3D model check was done. Heights were read from datasheets only.
