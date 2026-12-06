# Analog readout

How 28 sensor outputs get into the nRF52840's ADC, and why. This backs decision D7 and the readout parts of D9 and D10 in [design-decisions.md](design-decisions.md). Values are tagged **drawing**, **measured** or **allowance** as in the rest of the project. Calculations are nominal unless stated.

## The problem in one paragraph

Each DRV5055A3 on the D20 coupon puts out a voltage that tracks how far its key is pressed. The ADC converts a voltage into a number, but only on its analog input pins. The nice!nano v2 has three free ones: P0.02 (AIN0), P0.29 (AIN5) and P0.31 (AIN7). An analog multiplexer is a chip of electronic switches. Four digital "select" pins choose which one of its 16 inputs is connected to its single output. Step the select pins through 0–15, read the ADC at each step, and one ADC pin reads 16 keys. Two multiplexers on two ADC pins cover 32 keys. If the muxes share the select pins, their outputs change together. The nRF52840 SAADC samples the two channels in sequence within each address step ([Nordic SAADC, Scan mode](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/saadc.html?contentId=bm_q_Ag2gilDS1VvOSYtDA), **drawing**).

## Architectures considered

| Option | Fits nice!nano? | Verdict |
| --- | --- | --- |
| Two 16:1 muxes, shared select lines, two ADC pins | Yes: 4 select GPIOs, 2 analog pins, 4 spare channels | **Decided (D7).** Matches the [zmk-feature-hall-effect](https://github.com/cr3eperall/zmk-feature-hall-effect) driver. It requests one multichannel ADC read at each shared mux address. |
| Parallel 8:1 muxes, one ADC pin each | No: 28 keys need 4 muxes and 4 analog pins, and only 3 are free | This is the libhmk layout. [GRIDDLE LX](https://erfi.dev/reference/griddle-lx-hall-effect-keyboard/) notes that all four boards in libhmk's tree use it, but it suits MCUs with more ADC pins. |
| External multi-channel SPI or I2C ADC | Yes | Adds cost, power and a driver neither ZMK module has. The internal 12-bit SAADC is expected to provide about 700–1130 counts of nominal Hall travel; measure before adding hardware. |
| Precision low-resistance mux (for example ADI [ADG706](https://www.analog.com/en/products/adg706.html), 2.5 Ω, specified from 1.8 V) | Yes | Specified at 3.3 V, but several times the price. Low on-resistance buys nothing here (see below). Keep it as the fallback if the HC part misbehaves at 3.3 V. |

## Why the cheap 74HC4067 is enough

The mux adds switch resistance (RON). The nRF52840 ADC draws little steady current but briefly charges a sampling capacitor; Nordic lists 3 µs acquisition for sources up to 10 kΩ ([SAADC](https://infocenter.nordicsemi.com/topic/ps_nrf52840/saadc.html), **drawing**). The DRV5055 has a driven analog output rated to source or sink 1 mA continuously ([TI Rev. C §5.3](https://www.ti.com/lit/ds/symlink/drv5055.pdf), **drawing**), and the mux adds a few hundred ohms. The 5 kΩ Thevenin resistance of MON plus the mux is also within Nordic's 10 kΩ acquisition guideline. Keep the initial 10 µs acquisition and confirm the loaded sensor transient with T3; the static output-current rating alone cannot bound its recovery.

Settling estimate (**nominal**):

| Quantity | Value | Evidence |
| --- | --- | --- |
| RON | ≤ 300 Ω | **Allowance.** The datasheets give 160–180 Ω max at 4.5 V and none at 3.3 V; [TI](https://www.ti.com/lit/ds/symlink/cd74hc4067.pdf), [Nexperia](https://assets.nexperia.com/documents/data-sheet/74HC_HCT4067.pdf) |
| Common-pin capacitance | 45–50 pF | **Drawing** (Nexperia 45 pF, TI 50 pF), plus ~10 pF for the track and ADC as an **allowance** |
| Time constant | ~300 Ω × 60 pF ≈ 18 ns | |
| Settle to 12 bits (~9 time constants) | ~0.2 µs | |
| Select-to-output switching | 60 ns at 4.5 V, 300 ns at 2 V | **Drawing**, TI. 3.3 V falls between. |

The switch RC estimate is well under 1 µs. The DRV5055 output stage still has to charge the mux common node from the previous key's voltage. Its 20 kHz magnetic bandwidth and 10 µs typical field-to-output propagation ([TI Rev. C §5.5](https://www.ti.com/lit/ds/symlink/drv5055.pdf), **drawing**) are for magnetic response. Use T3 to measure mux-load recovery with both directions and the largest steps. Start at 20 µs of address settling and compare against a longer reference. GRIDDLE LX found no settling trend between 20 µs and 2 µs on a different Hall sensor and 8:1 mux ([GRIDDLE LX](https://erfi.dev/reference/griddle-lx-hall-effect-keyboard/), **measured** by that project).

For 16 addresses and two sequential samples per address, allow 3 µs acquisition and about 2 µs conversion per sample. Nordic lists 3 µs acquisition for source resistance up to 10 kΩ ([SAADC, Acquisition time and Scan mode](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/saadc.html?contentId=bm_q_Ag2gilDS1VvOSYtDA), **drawing**). A 2 µs address wait gives 16 × (2 + 2 × 5) = 192 µs. A 20 µs wait gives 16 × (20 + 2 × 5) = 480 µs. Both figures are estimated hardware lower bounds for complete scans. They exclude GPIO, driver and scheduling overhead, transport, processing, repeat reads and averaging. Using 10 µs acquisition, as in the coupon's starting ZMK sketch, makes the second estimate 704 µs for the same 16-address scan. Do not infer a measured 1 kHz rate from these figures.

The ZMK driver uses `k_usleep` for `address-to-read-delay`. The elapsed delay depends on kernel timing and can be longer than requested. Use the bare-metal build's busy-wait or hardware timer for T3. Measure the delay from the last address change to ADC acquisition and record the full scan time with the intended averaging.

| Noise budget item | Value | What it means |
| --- | --- | --- |
| DRV5055A3 output noise | 3 mV peak-to-peak typical ([TI Rev. C §5.5](https://www.ti.com/lit/ds/symlink/drv5055.pdf), **drawing**) | About four counts at 12 bits over a nominal 3.3 V ADC span (**allowance** for sensor noise alone). Measure the combined sensor, mux, ADC and MON noise. |

If the smallest trigger step is near the observed noise, try averaging and use T2 to find the smallest useful window. Averaging reduces random noise when samples are sufficiently independent. It cannot be sized from the peak-to-peak datasheet value alone. Taking extra samples costs ADC time, and averaging across scans adds response delay. Record peak-to-peak noise, RMS noise and scan time with the proposed filter. Check rapid-trigger thresholds against measured counts per millimetre in the part of travel they use.

## Chosen part

**TI CD74HC4067SM96**, 16:1, SSOP-24, 2–6 V supply, signals from GND to VCC (**drawing**, [TI datasheet](https://www.ti.com/lit/ds/symlink/cd74hc4067.pdf)). LCSC C98457 listed 1,257 in stock from $0.3039 on 2026-11-27 ([LCSC](https://www.lcsc.com/product-detail/C98457.html)). Others have built Gateron LP magnetic Jade boards on it ([r/AskElectronics](https://www.reddit.com/r/AskElectronics/comments/1rwy1st/ortholinear_hall_effect_keyboard/)).

Second sources with the same function but **different footprints**, so pick one footprint before layout:

- Nexperia 74HC4067PW,118, TSSOP-24 ([JLCPCB C179326](https://jlcpcb.com/partdetail/74HC4067PW,118/C179326), Extended part)
- TI CD74HC4067M96, SOIC-24, larger and easier to hand-solder ([JLCPCB C496123](https://jlcpcb.com/partdetail/TexasInstruments-CD74HC4067M96/C496123), Extended part)

Neither datasheet specifies RON at 3.3 V. Nexperia warns that on-resistance becomes very nonlinear near 2 V; 3.3 V is well clear of that. This is the main reason the ADG706 stays as a fallback.

## Circuit rules for the schematic

- Keep the muxes on the module's 3.3 V supply while pulsing a sensor rail. Use a 100 nF bypass capacitor at each mux supply pin (**drawing**, coupon schematic).
- Before switching any sensor rail or the module's 3.3 V supply off, stop ADC sampling and drive S0–S3 low. Keep sampling stopped while the relevant supply is off. Restore power before driving an address and use the measured wake delay before reading a key. Keep any other driven signals to an unpowered mux low or inactive. The [TI mux datasheet](https://www.ti.com/lit/ds/symlink/cd74hc4067.pdf) includes input and output clamp-current limits; normal operation should avoid forward-biasing those clamps.
- Tie unused inputs to GND after reserving the rail-monitor channel. The coupon puts grounded inputs between live channels. Use the final channel map for T3. For the full board, choose channel order and ground placement to fit routing and the measured settling budget.
- Connect the mux to the ADC through R11/R12 (0 Ω) and leave C19/C20 empty. If T2 warrants a hardware low-pass, replace the link with a real isolation resistor before fitting the shunt cap at the ADC side, then retest T2/T3. The TI document gives no usable blanket direct-capacitance allowance; [§7.1.3](https://www.ti.com/lit/ds/symlink/drv5055.pdf) warns of output instability with an added direct shunt capacitor. Leave C11–C16 unpopulated. The 100 pF C17/C18 sit on the resistor-divider MON nodes and do not directly load sensor OUT.

## Hall swing and calibration

TI [Rev. C §5.6 and §§6.3.1–6.3.4](https://www.ti.com/lit/ds/symlink/drv5055.pdf) give a 1.65 V typical zero-field output and 15 mV/mT typical gain (14.3–15.8 at 25 °C) at 3.3 V, a ±88 mT minimum range at 25 °C at 3.3 V, and a linear output window from 0.2 V to VCC − 0.2 V (**drawing**). Both polarities have range; the output slope changes sign. The table uses nominal 3.3 V at both sensor and ADC, 4096 codes over 3.3 V, and 7.5 mT nominal rest field. Only 1.2 mm is in D12/D21 and T1; the 1.6 mm estimate is retained as a historical comparison using the same assumed rest field (**allowance**).

| PCB | Field at rest → bottom | Nominal bottom OUT, either polarity | Nominal travel | Raw 12-bit counts |
| --- | --- | --- | --- | --- |
| 1.2 mm | 7.5 → 68 mT (**drawing**, [Gateron p. 7](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf); rest ±1 mT, bottom ±7 mT) | 0.630 or 2.670 V | 0.908 V | ~1126 |
| 1.6 mm | 7.5 → 45–48 mT (**allowance**); Partial-Gauss separately reports ~40 mT at its 1.6 mm stack | 0.930–0.975 or 2.325–2.370 V | 0.563–0.608 V | ~698–754 |

At 75 mT the nominal 1.2 mm extreme is 0.525 or 2.775 V, 0.325 V from the nearer linear limit. Combining the 25 °C VQ and sensitivity bounds gives about 0.205 V from that limit and 13 mT to the specified ±88 mT range at 3.3 V. At the estimated 48 mT 1.6 mm endpoint there is about 0.73 V nominal voltage margin and 40 mT magnetic margin. These are **allowances**; verify both rails, temperature and actual field on the 1.2 mm coupon in T1/T7. The loaded sensor voltage lowers the raw swing roughly in proportion to its own supply; also verify the clone's ADC VDD exceeds the maximum measured key voltage.

For a field estimate, let `q = Vout / Vsensor` from the ground-subtracted same-rail MON ratio below. At 25 °C, `B_mT ≈ (q − 0.5) / (0.015 / 3.3)`; gauss is ten times that value. The typical gain and zero offset make this an estimate, especially at rest. Calibrate every key from measured rest and bottom endpoints on the assembled board, preserve its direction, and compare the minimum observed travel between keys. The ZMK sketch uses one direction per mux and needs matching measured directions within a group; a mixed group needs an explicit per-key inversion strategy.

## Supply and reference

### Added per-key lighting

D21 branches from the same module VCC at Q4, with a switched, 1 Ω-damped reservoir for D2–D7. The Hall/mux supplies, their gate controls, and SAADC nets remain electrically independent of Q4. Leave the module's global VCC (P0.13 on genuine v2) enabled for Hall sampling, even when lighting is off. There is only one possible USB ground, so no loop between separate USB supplies. A grounded scope or another instrument can add a ground path; use short ground springs at the local rail and probe ground offset differentially rather than using a distant clip or bridging multiple ground points. USB and LiPo still share board ground when charging.

Keep the reference planes joined and the switched LED branch away from long parallel sensor routes. Local 100 nF bypass and the reservoir supply the fast current, while their returns use nearby copper to the module ground instead of a separate wire through the sensor pads. This is not isolation: connector and plane common impedance still couple PWM and fast data into the sensor reference. As a sensitivity example, 40 mA through 25 mΩ shared path is 1 mV (about 1.24 counts at an ideal 3.3 V/12-bit ADC); 118 mA through that same impedance is about 3 mV. Those are **allowances** for test planning, not measured plane impedance. Cold-start slew, asynchronous PWM/ADC beating, mux settling and T2/T4/T9 sampling must be verified; analog CAD geometry alone does not clear them.

The LED die centres are 9.35 mm north of their own Hall centres. As an unpaired straight-wire upper-bound example for a single conductor at that distance, \(B=\mu_0 I/(2\pi r)\) with \(I=0.24\) A gives about 0.0051 mT, about 0.077 mV at the nominal Hall sensitivity of 15 mV/mT, or 0.095 nominal ADC counts (**allowance**). A closer unpaired segment at 2 mm gives 0.024 mT / 0.36 mV / 0.45 counts at that same current. Local supply/return cancellation should help but is not assumed, and the bound is not the sum of all conductors or a claim about a ferromagnetic leadframe. The frame/plating composition is not confirmed by the OPSCO drawing. Compare LED absent, fitted dark, and powered (one-key and six-key PWM) with key travel clamped under T9. Treat a repeatable fitted-dark Hall shift or neighbour effect as a mechanical/magnetic finding, not merely an ADC correction.

With gain 1/4 and reference VDD/4, the ADC full scale follows the nRF52840's own VDD ([Nordic SAADC, Reference](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/saadc.html?contentId=bm_q_Ag2gilDS1VvOSYtDA), **drawing**). The sensor output scales with its own supply. The module regulator, rail FET and shunt can leave those two voltages different. Setting VDD/4 alone leaves that difference in the reading.

For the coupon, read a key and its own rail's MON channel through the same ADC channel with the rail stable. Use readings close together in time. Subtract that mux's ground reading from both. Then compute `Vout / Vsensor ≈ (key − ground) / (2 × (MON − ground))`. The factor of two is for the coupon's equal 10 kΩ divider resistors (**drawing**). Check for MON near zero before dividing. For a different divider, use its actual division ratio. T7 compares raw and corrected readings on USB and battery. Divider tolerance, quantization and changes between samples can leave a residual error.

- The genuine nice!nano v2 enables external VCC with P0.13 high. Driving it low disables that output ([ZMK v2 board overlay](https://github.com/zmkfirmware/zmk/blob/main/app/boards/nicekeyboards/nice_nano/nice_nano_nrf52840_zmk_2_0_0.overlay), **drawing**).
- The [documented SuperMini version](https://wiki.icbbuy.com/doku.php?id=developmentboard:nrf52840) also disables its VCC output when P0.13 is low. Clone regulators and wiring vary. Verify P0.13 and VCC on the actual module before soldering. If probing the two rails to compare them, identify VDD from the module's schematic first.
- Leave external VCC enabled in normal coupon tests. Use Q1 and Q2 for sensor rail control. Coupon rail B is on P1.04, which Nordic labels standard drive, low-frequency I/O only ([Pin assignments](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html), **drawing**). Keep switching slow; use unrestricted P0 pins for the proposed full-board rail controls.
