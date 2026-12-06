# TMR half design decisions

Status values: **Decided** means the owner chose it and other work should build on it. **Proposed** is the current working assumption and can change without a formal reversal. **Open** still needs a measurement or a choice.

Evidence tags follow the repo convention. **Drawing** values come from a manufacturer document or the referenced design file. **Measured** values say who measured what. **Allowance** values are assumptions that still need checking.

Last updated 2026-12-05.

## Decision log

| # | Decision | Status | Rationale and alternatives |
| --- | --- | --- | --- |
| D1 | 6 columns × 5 rows, 28 keys; bottom row is blank, Menu, Mod1, Mod2, Alt, blank | Decided | Half-size board leaves room for a mouse. See the [layout](README.md#layout). |
| D2 | Wired USB first; Bluetooth is a bonus, not a requirement | Decided | Always-powered analog sensors make long battery life hard (see D9). The board should still keep the battery path possible. |
| D3 | Controller: nice!nano v2 clone (nRF52840), same pinout as the original | Decided | The owner already has one. Pin budget in D7. |
| D4 | Switch: Gateron Low Profile Magnetic Jade Pro (Jade is the alternate) | Decided | It has an MX-style cross stem and a low profile. It is the switch Partial-Gauss built around, so D5's placement and field measurement apply directly. It needs low-profile MX-stem caps (for example NuPhy nSA), not standard MX caps. |
| D5 | Follow Partial-Gauss sensor placement: centre the sensor 4.40 mm south of the switch centre on the PCB underside | Decided | The offset comes from the [Partial-Gauss footprint, commit 22332cc](https://github.com/cr3eperall/partialgauss/tree/22332cc41146e4ef1578647862eb83c12e0bae82) (**drawing**). Partial-Gauss reports about 400 G at its Hall sensor with a 1.6 mm PCB. [Gateron KS-33D, p. 7](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf) shows a 1.20 mm PCB and specifies 75 ± 10 Gs at rest and 680 ± 70 Gs at bottom-out (**drawing**). Thickness is separate: see D12 and T1. |
| D6 | Sensor: MDT TMR2617S-AAC, factory-calibrated stock build TMR2617S-AAC-0.500-500 | Decided | Original project choice and retained alternate. JLCPCB denied the owner's preorder. D20 substitutes a Hall sensor on the coupon; formal supersession of D6 is pending owner approval. See [Original sensor](#original-sensor). |
| D7 | Readout: two TI CD74HC4067SM96 16:1 analog multiplexers (SSOP-24) with shared select lines, one ADC input each | Decided | The nice!nano only has three free analog inputs, so 28 keys need muxes; 32 channels leave 4 spare. The ADC draws almost no current, so the mux's 70–200 Ω switch resistance only affects settling, which works out well under 1 µs. Sensor recovery is the unknown and D10 measures it. Parallel 8:1 muxes need 4 ADC pins, and an external ADC adds parts and needs a driver. Full reasoning in [analog-readout.md](analog-readout.md); pin plan in [Readout](#readout). |
| D8 | Firmware in two stages. The test board runs ZMK with [zmk-feature-hall-effect](https://github.com/cr3eperall/zmk-feature-hall-effect) (MIT). Then custom Rust firmware (embassy-nrf, embassy-usb) with a WebUSB web page for changing thresholds. The final build runs the Rust firmware. | Decided | ZMK's `he,kscan-multiplexer` driver already handles shared select lines across several muxes, so it gets the test board scanning without new code. Its thresholds live in devicetree and need a reflash, which is what the Rust stage fixes. embassy-usb has a [WebUSB class](https://docs.rs/embassy-usb/latest/embassy_usb/class/web_usb/index.html). [RMK](https://github.com/rmk-rs/rmk/discussions/525) has no analog matrix yet. See [Firmware](#firmware). |
| D9 | Put a switch on the sensor power rail. Firmware must support pulsing for a practical battery target with the Hall build and suspend scanning below the measured cell-voltage floor. | Decided | The narrower Hall supply window can cut off scanning before the cell is exhausted. Measure loaded module VCC versus cell voltage and record the lowest cell voltage that keeps every sensor at or above 3.0 V. The 3.3–3.4 V cell estimate is an unverified allowance; the clone LDO is unknown. Measure wake time and duty-cycle savings too; see [Power](#power). |
| D10 | Build a 2 × 3 key test coupon before the full board. Design is in [coupon/](coupon/README.md); not ordered. | Decided | Measures field, direction, headroom, mux settling, noise and pulsed-power behaviour with the D20 Hall parts on the single nominal 1.2 mm D21 coupon. |
| D11 | Build a small bare-metal coupon test program as the first slice of the Rust firmware in D8 | Decided | T3 needs a controlled delay from address change to sampling. T6 needs control of the rail pins and a timed read of a key. Keep ZMK for bring-up and the steady-state tests. No test firmware is implemented yet. |
| D12 | Build only the nominal 1.2 mm bare D21 coupon | Decided | Supersedes the original two-thickness comparison. The [Gateron KS-33D drawing, p. 7](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf) shows the sensor under a 1.20 mm PCB; D21's optical fit and mechanical gate use 1.2 mm. T1 measures actual thickness, field, swing and headroom. The full-board thickness is not decided. |
| D13 | Put an AO3401A series reverse-polarity FET and a reverse-polarity indicator ahead of the battery switch | Decided | Q3 blocks the usual battery-only reverse connection. The LED checks the raw battery polarity with the switch off. With USB connected and the switch on, the charger can turn Q3 on even with a reversed pack. Follow the [battery first-connection procedure](coupon/README.md#optional-battery). |
| D14 | Use unrestricted P0 pins for sensor-rail control on the 28-key board | Decided | Coupon rail B uses P1.04, which the [Nordic pin table](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html) lists as standard drive, low-frequency I/O only (**drawing**). Verify the exact full-board pins against Nordic's restrictions and the actual module. |
| D15 | Use C&K PCM12SMTR on the coupon and leave charge boost open | Decided | The [C&K drawing](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-pcm-series-datasheet?assetguid=d2f6a96c-7a9a-4c4e-a5aa-4fe3075dffe5) rates it for 300 mA at 6 V DC. Standard module charging is about 100 mA; boost can use the entire rating or exceed it. Verify the actual module. |
| D16 | Interleave grounded mux addresses between live keys, with MON on 7 | Decided | Live keys use 1/3/5 on each mux. Addresses 0/2/4/6 and 8–15 are grounded. This gives T3 adjacent grounded channels and allows a route with no measured close same-layer analog/control parallel runs. |
| D17 | Revise the original two-layer Hall route to accommodate D21 | Decided | The Hall-only D17/D20 baseline is retained in `5374409`. D21 re-laid OUT, mux, ADC and ground returns and changed 12 reference CPL placements without moving the Hall sensors. The [layout notes](coupon/README.md#d21-routing-and-reference-placement-changes) retain the placement delta, and the [D21 layout report](coupon/reports/analog-layout.json) clears the unchanged regression floors. The owner re-approved this revision on 2026-12-05. Bench T2–T4 and T9 are still needed. |
| D18 | Accept the rev A warning LED's continuous reverse bias for the bench coupon without a series protection diode | Decided | At a 4.2 V pack maximum, D1 is 0.8 V below its 5 V absolute reverse maximum. The [KT-0603R datasheet](https://www.lcsc.com/datasheet/lcsc_datasheet_1810231112_Hubei-KENTO-Elec-KT-0603R_C2286.pdf) specifies ≤5 µA at 5 V and 25 °C, not life or actual off-state drain. Use the current-limited indicator check and verify pack polarity with a meter. Run the [T9 loaded-rail check](coupon/README.md#t9-per-key-lighting) for battery operation; T9 does not qualify D1's reverse-bias lifetime. Revisit added protection for a full board. |
| D19 | Add S0–S3 pull-downs on the full board, starting at 100 kΩ each | Decided | Rev A leaves the lines without pulls; an undriven address has undefined selection and can raise mux input supply current. Check leakage, credible logic margins and sleep current on the full board before choosing the final values. |
| D20 | Fit TI DRV5055A3QDBZR (DBZ SOT-23) at U1–U6; hand-fit for D21 | Decided | [DigiKey Canada 296-50467-1-ND](https://www.digikey.ca/en/products/detail/texas-instruments/DRV5055A3QDBZR/8567409) is the exact cut-tape listing. C266128 is a retained legacy JLCPCB/LCSC identifier, not the D21 assembly path. The pinout and placement are preserved; the 3.0–3.63 V window requires D9's measured cutoff. See [Hall substitution](#hall-substitution). |
| D21 | Add six hand-fit, switched per-key pixels to the 1.2 mm bare coupon | Decided | Use the module's 3.3 V through a default-off Q4 and the LED reservoir. Use P0.06 for data and P0.08 for the independent gate. The available reverse-mount 4960 is a single-source 10-pack and off-spec at 3.3 V; default dark, then capped one-key testing only. See [lighting evidence](coupon/docs/lighting.md) and T9. |
| D22 | Keep functional-only coupon exports in git and require CI to reproduce them; publish optional decorative variants as build artifacts | Decided | The pinned build compares regenerated CAD, fab files, reports and renders byte-for-byte against the commit. Each variant is plotted independently and its copper, mask, paste, drill and outline bytes must match the base. See [Coupon CI](coupon/CI.md). GitHub artifacts only; no fabrication action. |
| D22a | Pick the ordering-default silk | Open | The functional base, `truchet-offset` and `truchet-cross` are validation outputs. The owner chooses the ordering default after inspecting the renders; CI makes no selection. |
| D22b | Keep the battery and switch cues on the assembly side only | Decided | The owner decided to remove the duplicate top-side polarity and switch positions and the `BATTERY` locator. The bottom-side marks next to J1/S1/D1 remain available for assembly and the [first-connection checks](coupon/README.md#optional-battery). |
| D23 | Generate DigiKey Canada BOMs for two hand builds in CI | Proposed | Read KiCad's BOM and cross-check its fitted MPNs against the netlist. The [part map](coupon/tools/digikey-parts.csv) records manufacturer and supplier numbers plus pack sizes and order increments. Add at least one spare piece per line (**allowance**). Check both outputs for reproducibility; no price or stock queries in CI. Keep schematic and LCSC/JLC identities unchanged. |
| D23a | Treat J1, S1, Q3, D1, R14 and R15 as one optional battery group | Proposed | The schematic (**drawing**) connects these refs only to BAT_P, BAT_G, BAT_REV, BAT_F, BAT_SW and GND; A1.24 also touches BAT_SW, but the controller is common to both builds. A [single ref list](coupon/tools/bom-options.json) keeps this a hand-population option without adding a CAD variant or changing DNP in the base schematic. |
| D23b | Source C9 as Yageo CC0603KRX7R8BB105 for the DigiKey build | Proposed | The [Samsung CL10A105KB8NNNC cut-tape listing](https://www.digikey.ca/en/products/detail/samsung-electro-mechanics/CL10A105KB8NNNC/3887518) showed zero stock at review. [Yageo 311-1802-1-ND](https://www.digikey.ca/en/products/detail/yageo/CC0603KRX7R8BB105/5195210) is 1 µF, 25 V, X7R, 0603 (**drawing**), already used for C22. C9 is across the nominal 3.3 V rail (**drawing**); the 25 V rating exceeds that voltage. |
| D23c | Consolidate all fitted 100 nF capacitors into Yageo CC0603KRX7R9BB104 for the DigiKey build | Proposed | [311-1344-1-ND](https://www.digikey.ca/en/products/detail/yageo/CC0603KRX7R9BB104/2103082) is 100 nF, 50 V, X7R, 0603 (**drawing**), already specified for C1–C8. Use it for C25–C30 in place of the 25 V ARGB bypass at the same capacitance, dielectric and case size. Verify loaded-rail behavior with the [T9 bench check](coupon/README.md#t9-per-key-lighting). |
| D23d | Source D1 as Lite-On LTST-C191KRKT for the DigiKey battery build | Proposed | [160-1447-1-ND](https://www.digikey.ca/en/products/detail/liteon/LTST-C191KRKT/386837) is a red 0603 LED. The [Lite-On datasheet](https://www.mouser.com/datasheet/3/281/1/LTST_C191KRKT.pdf) specifies a 5 V absolute reverse rating at 25 °C (**drawing**), not continuous reverse-bias life. Verify footprint fit, anode/cathode orientation and the current-limited indicator test before battery use; D18's warning still applies. |

## Sensor placement

Source: Partial-Gauss footprint `gauss_lib.pretty/HE_KB_switch.kicad_mod` at commit [22332cc](https://github.com/cr3eperall/partialgauss/tree/22332cc41146e4ef1578647862eb83c12e0bae82). Coordinates are KiCad footprint coordinates in mm from the switch center, with +Y toward the bottom of the board (south). All values are **drawing** values from that file.

| Feature | Position (x, y) | Size | Notes |
| --- | --- | --- | --- |
| Center hole (NPTH) | (0, 0) | Ø5.1 | Switch housing post |
| Side holes (NPTH) | (±5.08, 0) | Ø1.7 | Switch alignment posts. The switch has no electrical pins, so the plate or case must hold it. |
| Sensor pad 1 (VIN) | (+0.95, 3.35) on F.Cu; (−0.95, 3.35) on B.Cu | 1.1 × 0.6 | Partial-Gauss is reversible, so the pads are mirrored per side |
| Sensor pad 2 (OUT) | (−0.95, 3.35) on F.Cu; (+0.95, 3.35) on B.Cu | 1.1 × 0.6 | |
| Sensor pad 3 (GND) | (0, 5.45) | 1.1 × 0.6 | |
| Sensor body center | (0, 4.40) | SOT-23-3 | Midpoint between the pad rows |
| Bypass capacitor (0805) | (+2.93, 3.6) and (+2.93, 5.65) on F.Cu; mirrored to x = −2.93 on B.Cu | 1.15 × 1.4 | Between VIN and GND |

Choices for this project:

- Use a single-sided sensor placement. Put the sensor on B.Cu under the switch at the 4.40 mm offset shown above (**drawing**). Partial-Gauss reports about 400 G through its [1.6 mm PCB](https://github.com/cr3eperall/partialgauss/blob/22332cc41146e4ef1578647862eb83c12e0bae82/gauss.kicad_pcb) (**measured** by Partial-Gauss with its DRV5053 layout; measurement method and rest value unstated, see its [Notes](https://github.com/cr3eperall/partialgauss/blob/22332cc41146e4ef1578647862eb83c12e0bae82/README.md#notes)).
- The [Gateron KS-33D drawing, p. 7](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf) shows its Hall sensor under a 1.20 mm PCB. The adjacent mechanical view specifies 1.20 ± 0.05 mm. The drawing shows the magnet's north pole facing down and specifies 75 ± 10 G at rest and 680 ± 70 G bottomed (**drawing**). The Gateron and Partial-Gauss fields come from different stacks. T1 uses the 1.2 mm D21 coupon only; the Partial-Gauss report is historical context, not a second test build.
- Redraw the footprint in this project rather than copying the file. Partial-Gauss has no LICENSE file at the commit above. The dimensions here are recorded so the footprint can be rebuilt independently, with attribution.

## Hall substitution

D20 followed the coupon's third review pass. Its separate independent review of `504b57d` returned "ready with conditions" with no blockers or major findings, four minor findings and seven nits. The independent recheck confirmed that fix round 1 (`a383325`) closed m1–m4, n1, n2 and n4–n6 and kept the "ready with conditions" verdict. N3 (first-article pad 3 inspection) and n7 (TMR and sensor-power wording) remain owner items.

For D21 hand assembly, use the exact TI A3 DBZ MPN [DRV5055A3QDBZR](https://www.ti.com/product/DRV5055/part-details/DRV5055A3QDBZR), [DigiKey Canada 296-50467-1-ND](https://www.digikey.ca/en/products/detail/texas-instruments/DRV5055A3QDBZR/8567409) in cut tape. [JLCPCB C266128](https://jlcpcb.com/partdetail/TexasInstruments-DRV5055A3QDBZR/C266128) is a legacy assembly reference retained in the existing BOM and rotation fixtures. This is single-source silicon despite multiple distributor listings. Confirm stock and allowance at release; do not substitute another gain, temperature-compensation variant or TO-92 part.

- **Pinout and land pattern:** TI [Rev. C Table 4-1 and DBZ0003A drawing 4214838/F](https://www.ti.com/lit/ds/symlink/drv5055.pdf) give 1 VCC, 2 OUT, 3 GND; 1.90 mm pitch and 0.30–0.50 mm lead width. The TI example uses 1.30 × 0.60 mm lands on 2.10 mm row centres (0.40–1.70 mm inboard/outboard from origin). The coupon keeps the original copper: 1.10 × 0.60 mm at 1/2 and 1.45 × 0.60 mm at 3, spanning 0.50–1.60 and 0.50–1.95 mm respectively (**drawing**). For a centred body at TI's maximum 2.64 mm lead span, the lands extend 0.28 and 0.63 mm past the tips (**allowance**, ignores lead and placement asymmetry). The shorter heel keeps overlap under the leads; extending pins 1/2 to the TI example would cut into the present 0.3058 mm CAD clearance to the switch hole. Use this custom DBZ land pattern and inspect wetting and centring on the first article, especially the larger pad 3.
- **Sensing element:** TI [Rev. C Fig. 6-5](https://www.ti.com/lit/ds/symlink/drv5055.pdf) places the active Hall point at body centre ±0.05 mm in plan and 0.650 ± 0.080 mm from the DBZ seating plane (**drawing**). [MDT Fig. 7, p. 6](https://www.dowaytech.com/en/res/202408/21/dd53d68876041b0f.pdf) places the TMR area 1.48 ± 0.10 by 0.80 ± 0.10 mm from the molded edges of a 2.95 × 1.65 mm nominal body (near centre) and shows 0.65–0.85 mm from its marked package face to its sensing surface (**drawing**, different datum from TI). Keep the 4.40 mm south position borrowed from the DBZ DRV5053 [Partial-Gauss design](https://github.com/cr3eperall/partialgauss/tree/22332cc41146e4ef1578647862eb83c12e0bae82). The similar plan position and same sensed axis justify keeping the layout; measure the effective field in T1 because the sensing depth, switch seating and board stack differ.
- **Rotation:** C266128 and the already checked AO3401A C15127 use the same [JLCEDA/EasyEDA Official Library model for C266128](https://easyeda.com/api/products/C266128/components?version=6.4.19.5) (UUID `2a819e02584e46aea9f04b619de61270`; [JLCEDA](https://lceda.cn/), [EasyEDA](https://easyeda.com)). In the unrotated vendor view with Y up, pins 1/2 are at (+1.15, −0.95)/(+1.15, +0.95) mm, and pin 3 is at (−1.15, 0). The +180° library offset in the existing bottom-side conversion aligns these numbered pads; the CPL uses the package centre with zero translation. Preview and production-file confirmation are still required.
- **Electrical:** TI [Rev. C §§5.3–5.6](https://www.ti.com/lit/ds/symlink/drv5055.pdf) gives 3.0–3.63 V supply, 2 mA typical / 4 mA max at 3.3 V and zero field, 15 mV/mT typical (14.3–15.8), ±88 mT at 25 °C, 1.65 V typical zero-field output at 3.3 V, 3 mVpp typical output noise and 20 kHz sensing bandwidth (**drawing**). Keep both 10 kΩ/10 kΩ MON dividers and their 100 pF caps. Fit 100 nF at each supply for the minimum 10 nF decoupling guidance in §7.4. Leave C11–C16 empty because §7.1.3 warns of instability from a capacitor directly on OUT. The [coupon shunt calculation](coupon/README.md#sensor-rail-budget) explains 4.7 Ω and the loaded-rail checks; see [ADC scaling](analog-readout.md#hall-swing-and-calibration).

## Original sensor

D6 records the original low-current choice and alternate. It is not the population in the released coupon files. The 0.500-500 build nominally reaches the output limit at about 900 G, leaving about 150 G at the Gateron upper estimate of 750 G; a 0.75 build would reach it at about 600 G (**allowances** using nominal gain and offset).

MDT [TMR2617S-AAC](https://www.dowaytech.com/en/TMR2617S-AAC-TMR-Linear-Sensors.html) facts used here, all **drawing** from the [datasheet](https://www.dowaytech.com/en/res/202408/21/dd53d68876041b0f.pdf):

- SOT-23-3, Z-axis (perpendicular to the board) sensing, linear range ±1000 Gs.
- 1.71–5 V supply, static current under 300 µA, power-on time 100 µs max.
- Output 5–95% of VCC and ratiometric to VCC. Load capacitance 10 nF max.
- Part number TMR2617S-AAC-[sensitivity]-[offset]. Sensitivity is 0.100–2.000 mV/V/Gs; offset is in mV/V, so 500 means 50% of VCC at zero field. The "A" code means sensitivity and offset are calibrated at the factory.

The output saturates at 45% of VCC either side of the 50% offset, so the usable field is 450 / sensitivity in Gs:

| Build | Signal at 3.3 V | Saturates at | Swing at 400 G | Orderable listing |
| --- | --- | --- | --- | --- |
| 0.500-500 (D6 original) | 1.65 mV/Gs | ~900 G | 20% VCC, 0.66 V, ~820 counts at 12 bits | [LCSC C55130211](https://www.lcsc.com/product-detail/C55130211.html), [JLCPCB C55130211](https://jlcpcb.com/partdetail/58850683-TMR2617S_AAC_0_500500/C55130211), [JLCPCB Assembly C9900288929](https://jlcpcb.com/partdetail/58837036-TMR2617S_AAC_0_500500/C9900288929) |
| 0.75 (alternate) | ~2.5 mV/Gs | ~600 G | 30% VCC, ~0.99 V | [JLCPCB Assembly C9900176377](https://jlcpcb.com/partdetail/JLCPCBAssembly-TMR2617S_AAC_075/C9900176377); the listing does not state sensitivity or offset |
| Custom | Any 0.100–2.000 | — | — | Programmed to order through [Calero](https://tmr-sensors.com/products/tmr2617) |

The counts column is a **nominal calculation** assuming a 12-bit SAADC with a VDD/4 reference at gain 1/4, so full scale equals VDD.

Why 0.500-500:

- It is the only build with an exact, published part-number suffix and a catalog listing.
- It leaves more than 2× headroom over the ~400 G Partial-Gauss reading. That covers a TMR sensing element that may sit at a different depth or offset than the DRV5053's.
- Its signal per gauss is about the same as typical Hall sensors ([GRIDDLE LX](https://erfi.dev/reference/griddle-lx-hall-effect-keyboard/)). The gain over Hall is the roughly 20× lower current, not resolution.

If sourcing resumes, requalify the exact 0.500-500 build before assembling it and run T1 with the MDT calibration. The 0.75 option is undocumented at its catalog listing and has too little nominal margin for the 1.2 mm Gateron field.

Stock flag: on 2026-11-27, C55130211 showed zero stock at both JLCPCB and LCSC; the owner reported that JLCPCB denied the preorder. See [Sensor stock](coupon/README.md#sensor-stock) for the current coupon path.

## Readout

Free analog inputs on the nice!nano v2 are P0.02 (AIN0), P0.29 (AIN5) and P0.31 (AIN7). P0.04 (AIN2) is wired to battery sensing.

| Signal | Pin | Notes |
| --- | --- | --- |
| Mux A output | P0.02 / AIN0 | Keys 1–16 |
| Mux B output | P0.29 / AIN5 | Keys 17–28, 4 spare channels |
| S0–S3 select lines | 4 digital GPIOs, shared by both muxes | Both muxes present their selected channels together. The nRF52840 SAADC samples the two pins in sequence. |
| Mux enable (active low) | Tie low, or 1 shared GPIO | |
| Mux B spare channels | 4 | Reserve a rail-monitor channel and distribute grounded inputs where the pin and routing budget allow. See [Supply and reference](analog-readout.md#supply-and-reference). |
| Sensor power enable | 1 GPIO driving the D9 load switch or P-MOSFET | Not P0.13, which controls the controller's own VCC output |
| Spare analog | P0.31 / AIN7 | Free for a debug channel or a future battery divider |

These pins are an **allowance**: check them against the clone's actual board before routing. Keep each sensor output on its own mux input. Keep the muxes powered from the 3.3 V supply during sensor pulsing. Before turning off either sensor rail or the module's 3.3 V supply, stop sampling and drive the address lines low. See [Circuit rules](analog-readout.md#circuit-rules-for-the-schematic).

## Power

At 3.3 V the 28 Hall sensors alone draw about 56 mA typical or 112 mA at the [TI Rev. C §5.5](https://www.ti.com/lit/ds/symlink/drv5055.pdf) 4 mA zero-field maximum (**drawing** and multiplication). The older [TI Rev. B §6.5 table](https://www.mouser.com/datasheet/2/405/1/drv5055-2402798.pdf) listed 6 mA typical and 10 mA max without a voltage-specific test condition (168/280 mA for 28). The differences make lot identification and measured current important. For scale, 500 mAh divided by 56 mA is about nine hours in a simple current-equivalent budget (**allowance**); this excludes everything else and is not a pack runtime prediction. The original TMR estimate was up to 8.4 mA. Verify the full-board regulator, inrush and rail partitioning even for USB; the coupon's 4.7 Ω shunt is sized for three sensors, not a full bank.

For a battery Hall build, plan pulsed idle and active scanning with a measured power budget. As an **allowance**, assume 600 µs on-time (400 µs wake allowance plus the optimistic 192 µs hardware scan, rounded), 100 nF per key, full discharge between pulses and 2 mA while on. Each scan uses `28 × (0.33 µC refill + 1.20 µC operating) ≈ 42.8 µC`: about 43 mA at 1 kHz, 4.3 mA at 100 Hz, and 0.86 mA at 20 Hz. These estimates exclude the controller, muxes, dividers, FETs, actual inrush, wake/driver overhead and averaging. Real rails may retain charge. A 704 µs scan from the less optimistic acquisition/settling budget plus 400 µs exceeds 1 ms. Start with USB always-on, verify T6, then choose lower idle rate, active rate and duty cycle from measured latency and current. Pulsing at 1 kHz alone buys limited battery life.

The full board has 2.8 µF of bypass before parasitics (**allowance**). Size the regulator and load switch for inrush and steady load; use suitably partitioned rails and controlled turn-on if needed. The coupon ZMK mux driver has no rail control. Keep it always-on for initial tests and use the bare-metal build for T6. Check nRF52840 [anomaly 212](https://docs.nordicsemi.com/bundle/errata_nRF52840_Rev2/page/ERR/nRF52840/Rev2/latest/err_840.html) if combining ZMK's direct-pulsed and mux drivers.

## Test coupon

The owner asked for a 2 × 2 or 2 × 3 coupon with an optional battery connection and on-off switch, and left the remaining choices to the designer. The owner confirmed them as **Decided** on 2026-12-05. Details, files and the test plan are in [coupon/README.md](coupon/README.md).

| Choice | Value | Why |
| --- | --- | --- |
| Size | 2 × 3 keys at 19.05 mm, 92 × 50 mm, 2 layers (**drawing**) | T1 measures the nominal 1.2 mm coupon only. Three keys per rail let the centre key be tested with two same-rail neighbours. |
| Mux | Two CD74HC4067SM96, shared select lines, one ADC pin each | Same architecture as D7. The coupon puts grounded inputs between live channels. The full board will have more populated channels, so recheck settling on it. |
| Sensor rails | Two, each with an AO3401A, 4.7 Ω shunt and 10 kΩ / 10 kΩ monitor divider | Keys use addresses 1, 3 and 5 on each rail; MON is address 7. All others read ground. |
| Bypass | 100 nF per sensor on both rails | Margin over TI's 10 nF recommendation; fitted for the single nominal 1.2 mm build |
| Output capacitor | C11–C16 unpopulated; C17/C18 are fitted MON capacitors | TI warns against a capacitor directly on OUT |
| Battery | JST S2B-PH-SM4-TB(LF)(SN), AO3401A Q3, S1 and a reverse-polarity LED on the raw battery side | Uses the module's own charger through C&K PCM12SMTR. D1 and R15 are the warning indicator and its 1 kΩ series resistor. |
| Assembly | Bottom-side SMT; controller and switches fitted by hand | 40 fitted SMT placements. |
| Routing | Analog-to-control spacing and ground-return checks | See [coupon layout measurements](coupon/README.md#layout). Recheck noise and crosstalk on the nominal 1.2 mm D21 board. |
| Decorative silkscreen | Optional build-time Quadtree Truchet overlays, per D22 | The base keeps functional marks only. CI checks the artwork independently and proves non-silk layer identity. The ordering default is open. |

Pins on the coupon: S0–S3 on P0.17, P0.20, P0.22, P0.24; mux enable on P1.00; rail switches on P0.11 and P1.04; ADC on P0.02 and P0.29; P0.31 spare. Pin positions come from the [nice!nano v2 pinout](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/) (**drawing**); the clone has not been checked against it.

P1.04 is marked standard drive, low-frequency I/O only ([Nordic pin assignments](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html), **drawing**). Keep coupon rail B switching slow. D14 uses unrestricted P0 pins for the 28-key board.

Verification so far is design-level only: KiCad ERC and DRC with schematic parity report no violations, and the Gerber and drill files were read back and compared with the board. Nothing is **measured**.

## Polling and rapid trigger

- USB on the nRF52840 is full-speed only, so the report rate tops out at 1 kHz ([Nordic USBD](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/usbd.html)). BLE connection intervals are 7.5 ms or longer.
- A full scan uses 16 shared mux addresses and two sequential SAADC conversions per address. The hardware-only time budget is about 192 µs at a 2 µs settle and 480 µs at a 20 µs settle, assuming 3 µs acquisition and roughly 2 µs conversion per sample. These are estimated lower bounds for complete scans. Driver overhead, longer acquisition, averaging and processing add time. See [Analog readout](analog-readout.md#why-the-cheap-74hc4067-is-enough).
- ZMK requests a kernel sleep for the mux delay. Measure the achieved sample and report rates on hardware. Use the bare-metal build for the controlled T3 timing sweep.

## Firmware

Stage 1, coupon bring-up: use ZMK with zmk-feature-hall-effect. Its raw calibration log can support T1, T2, T4 and T7 while the sensor rails stay on. T5 and T8 also use a meter. See the [coupon test plan](coupon/README.md#test-plan).

Stage 2, Rust firmware (embassy-nrf and embassy-usb): the proposed first slice is a small bare-metal coupon build for T3 and T6. It will use a short busy-wait or a hardware timer, switch the sensor rails and buffer samples before logging. The final board will run the Rust keyboard firmware described below.

- USB HID keyboard at 1 kHz plus a vendor WebUSB interface. embassy-usb ships a `web_usb` class behind its `class-web-usb` feature ([docs.rs](https://docs.rs/embassy-usb/latest/embassy_usb/class/web_usb/index.html)).
- A static web page talks to the board over WebUSB to read live key travel and set per-key actuation point, release point and rapid-trigger sensitivity. WebUSB works in Chromium-based browsers (Chrome, Edge) and not in Firefox or Safari.
- Settings persist in internal flash, so they survive unplugging.
- Per-key rest and bottom-out calibration and signed travel along the measured direction. Use raw and MON-normalized readings in T1/T7; reject low or invalid rail samples before normalizing.
- Busy-wait settle timing, so the mux delay is exact.

## Open questions

- **Per-key RGB power for 28 keys:** The provisional 3.3 V coupon path may not scale; 28 × 40 mA aligned is a 1.12 A allowance before Hall/MCU load. The final architecture and whether simultaneous lighting can ship are Open; no boost, second connector or RAW/B+ LED supply is in the coupon.

- Package fit: check all six DBZ pin-1 orientations in the placement preview and inspect land wetting and switch clearance on the first article.
- Field and thickness: measure actual board thickness and compare rest, travel, bottomed readings and clipping margin in T1. This informs the final thickness and sensor choice after D20.
- Mux settling: use T3 to alternate two live keys at different levels and then a key and ground on each mux. Sweep a busy-wait delay. Leave the direct OUT capacitors empty.
- Clone power rail: check the actual module's B+, VCC voltage and P0.13 behavior. The [genuine nice!nano v2 ZMK overlay](https://github.com/zmkfirmware/zmk/blob/main/app/boards/nicekeyboards/nice_nano/nice_nano_nrf52840_zmk_2_0_0.overlay) enables external power with a high on P0.13 (**drawing**). Use T7 to compare raw and rail-normalized readings across power sources.
- Pulsed-power settling: T6 reads a key at stepped delays after power-on. Use the rail monitor or a scope to check rail voltage separately. Leave both rails on for the initial ZMK tests.
- Sensor power switch part: the coupon uses an AO3401A P-MOSFET. Keep it or move to a load switch IC after the coupon shows the inrush and rise time.
- Mux footprint: SSOP-24 (CD74HC4067SM96) is the plan and is on the coupon; TSSOP-24 and SOIC-24 second sources need different footprints.
- Coupon ordering: sensor stock, placement rotations and battery plug polarity need checking at order and bring-up time ([coupon/README.md](coupon/README.md)).
- Retention: the switch has no electrical pins. Choose a plate or case approach (Partial-Gauss uses a 3D-printed plate).
- Keycaps and case: low-profile MX-stem caps; enclosure TBD.
