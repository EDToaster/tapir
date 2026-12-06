# Rev A coupon: switched per-key RGB (Proposed D21)

This is a proposed 1.20 mm bare-board, iron-assembled experiment. The only possible USB input is the module's own USB-C. The LiPo still uses J1. The LEDs default dark on either source; only enable them for the documented bench test. The two-layer design passed the PCB and Hall-reference geometry gates, but no result here is a physical measurement and owner approval is required before ordering.

## What goes on the board

- **D2–D7:** Adafruit 4960, OPSCO SK6812MINI-E, DigiKey Canada [1528-4960-ND](https://www.digikey.ca/en/products/detail/adafruit-industries-llc/4960/14302512), only 11 ten-packs at CAD $4.69 per pack in the design snapshot. Low stock depth and effectively single-source: recheck availability before release and consider a spare pack only after owner approval. Confirm the reel version and chamfer against the [OPSCO drawing](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf). No in-stock DigiKey Canada part was verified both reverse-mount and specified at 3.3 V. Side- or top-emitting parts aren't drop-in alternatives.
- **Q4:** AO3401A by Alpha & Omega, [785-1001-1-ND](https://www.digikey.ca/en/products/detail/alpha-omega-semiconductor-inc/AO3401A/1855773), 433,381 at CAD $0.82. Source to module VCC, drain to R18, gate pulled up to the source with 100 kΩ. P0.08 sinks via 10 kΩ, giving about −3.0 V at VCC = 3.30 V (**allowance**). The [AOS drawing](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf) specifies 85 mΩ max at −2.5 V at the stated test conditions. Its body diode faces drain to source and blocks forward feed while off. LED power cut does not actuate module P0.13 or the per-bank Hall FETs. ZMK's [nice!nano v2 overlay](https://raw.githubusercontent.com/zmkfirmware/zmk/main/app/boards/nicekeyboards/nice_nano/nice_nano_nrf52840_zmk_2_0_0.overlay) declares P0.13 active high for header VCC; the opposite polarity is documented for v1. Confirm this on the actual clone. Header VCC supplies the muxes, Hall sensors and lighting; keep it enabled while scanning.
- **R18 and C23/C24:** [1 Ω 0805, RC0805FR-071RL / 311-1.00CRCT-ND](https://www.digikey.ca/en/products/detail/yageo/RC0805FR-071RL/727443), 285,526 at CAD $0.21, and two [47 µF, GRM31CR61A476KE15L / 490-9673-1-ND](https://www.digikey.ca/en/products/detail/murata-electronics/GRM31CR61A476KE15L/4359666), 37,263 at CAD $0.66 each. Keep R18 as the default damping population, not a jumper, until scope tests pass. Each pixel also has a 100 nF bypass. C21 (gate-source) couples the gate up with a fast VCC rise, C22 (gate-drain) provides Miller feedback, R17 limits drive, and R20 bleeds the LED rail once off. Confirm cold-start, hard reset and powered-off rail behavior with the scope; this is a discrete slew estimate, not guaranteed controlled rise or a current limiter.
- **Data:** P0.06 drives DIN through R23, 470 Ω. R24–R28 similarly damp each link at its receiver. Chain is K3, K2, K1, K4, K5, K6, colour order GRB. R19 holds the first DIN low with the MCU pin high-Z. Do not drive high into an unpowered pixel: at VDD near zero the input clamp could feed approximately (3.3−0.5)/470 = 6 mA (**allowance**), enough to ghost or partly power it. The series resistor limits that current but isn't isolation. Drive low before power down; a deliberate transition to high-Z is only allowed with the peripheral detached and R19 intact. No external LED power remains to feed the MCU after VCC is removed; scope shutdown and brownout with the bulk capacitors fitted because residual charge can briefly return via Q4's diode. Work grounded, assemble with the board unpowered, and use an ESD-safe iron and wrist strap; this interface is internal, not an exposed ESD port ([OPSCO handling instructions](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf)).

### Fit and assembly

- **Drawing:** OPSCO p. 4 shows a 3.20 × 2.80 mm nominal body, ±0.10 mm unless noted, 5.88 mm lead span, and the GND chamfer. The face projects approximately 0.8–0.9 mm into the board from its lead seat (drawing interpretation; check a sample). Compare with the [KS-33D bottom/section views, p. 7](https://www.gateron.com/u_file/2603/10/file/GATERONLowProfileMagneticJadeProSwitch-KS-33DD10B060NW-D276.pdf): the light pipe is north, opposite the Hall magnet and logo; the hatched PCB feature is the Hall location, not the LED.
- **Allowance:** Scaling the bottom view by 10.15 mm between posts places the light pipe near 4.9–5.0 mm north and shows a roughly 4.7 × 1.8 mm projected opening; it is not dimensioned as a PCB aperture. The coupon centres the Ø1 mm routed-corner opening 4.95 mm north, 3.80 × 3.25 mm overall. The closest nominal web to the Ø5.20 centre hole is 0.725 mm. Route and drill tolerance, the leads' minimum overlap, and whether the switch snaps flush all need first-article checks; inspect the six windows in the fabricator preview before any purchase. The PCB artwork does not change the Hall die centres (4.40 mm south). U7/U8 and their local parts move between keys to clear the windows and keep analog gates applicable. For both muxes, bypass pad-centre separation for VCC changes from 1.750 to 2.481 mm and GND from 12.578 to 9.475 mm (CAD measurements); these dimensions do not give loop inductance. Leave that routing intact and check mux rail transients and settling in T3/T9.
- **Hand fit:** With the PCB bottom up, look for the GND-side bar and match the actual pin 3 chamfer to it. Drop the dome into the opening, pre-tin one outer toe, align all four flats and tack; verify seating before soldering the other three. Avoid solder blobs that push the lens up and verify no pin bridges before fitting the switch. Mount with the Gateron logo toward the Hall sensor; don't trim the light pipe. Do not order or upload until the owner releases the board.
- **First article:** The pads span 2.25–3.35 mm from centre along the lead axis; they overlap about 0.69 mm of a nominal 1.34 mm lead to retain 0.35 mm of copper-to-window clearance (CAD and drawing, not measured assembly). A centred maximum body of 3.30 × 2.90 mm clears an R0.50 rounded window corner by only about 0.09 mm on paper. Routing tolerance on the order of 0.1–0.2 mm could consume it. Inspect the first board with samples: require unobstructed seating and enough lead contact to hand solder reliably. If either fails, bring the pad/aperture change to the owner rather than trimming or forcing parts.

## Power and timing envelope

The [OPSCO drawing](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf) lists 3.7 V minimum supply and characterizes digital thresholds and timing at 4.5–5.5 V. Even nominal 3.3 V is out of spec: VIH = 0.7 VDD is an in-range relationship only, and blue or white can dim, shift colour or stop working. The coupon is not a production endorsement. RAW/B+ is the LiPo node (approximately 4.2 V only when fully charged, not a 5 V source). Dedicated 5 V was discarded for the single-port constraint; a boost would add power-path cost, switching noise and another high-current design problem to the analog coupon.

- **Current assumptions:** 13 mA per active channel and 1 mA logic per pixel (**allowances**, not guaranteed above or below the rated supply). Six channels groups can align: 18 × 13 + 6 × 1 = **240 mA instantaneous** prior to reservoir smoothing. One RGB pixel lit with the other five logic cores idle is 45 mA instantaneous. Allow 60.4 mA for the two Hall banks including MON, 2 mA for the muxes and 30 mA for the module/radio (**allowances**). With a provisional 150 mA clone LDO, one-key peak totals 137.4 mA even if the reservoir does nothing. This is not a rating for any specific clone.
- **Cap:** After gamma and effects, clamp each emitted channel byte to 10/255 (3.92%). Logic + capped PWM is about 7.5 mA average in one-key mode and 15.2 mA average in six-key mode, plus about 0.33 mA from R20. The cap only bounds average, not instantaneous current. At the specified 1.2 kHz typical PWM rate (**drawing**, no minimum specified), aligned pulses at byte 10 last approximately 32.7 µs. At 1 Ω and an assumed 50 µF effective biased bulk, the crest is 234 mA × 1 Ω × (1 − exp(−32.7/50)) ≈ 112 mV at the LED rail, in addition to the 6 mV idle drop and wiring/ESR. The reservoir supplies about 122 mA at that instant; the 118 mA remainder plus board load could exceed 150 mA. One lit RGB pixel's modeled crest is about 19 mV and roughly 25 mA from VCC including logic, plus wiring. Mean drop across R18 is about 8 mV bench or 16 mV six-key. At 16 µs/65 µs pulse widths the six-key dynamic droop would be about 64/170 mV; actual PWM, DC bias, resistor, temperature, path impedance and regulator recovery must be measured.
- **Inrush:** Hard switching 94 µF nominal into 1 Ω could initially demand about 3 A before source/path impedance; do not omit gate shaping. With C22 ≥0.70 µF effective (**allowance**) and R17 ≥9.9 kΩ, an upper first-order Miller estimate using 3.30 V/R17 gives ≤0.48 V/ms, or about 50 mA into 105 µF (**allowance** for high-side bulk). Real MOSFET threshold spread and nonlinear caps make this a scope target, not a guarantee. With EN high-Z and LED_SW held near zero for a fast 3.3 V step, nominal C21/C22 (10/1 µF) gives VGS ≈ −3.3 × 1/11 ≈ −0.30 V. The [AO3401A drawing](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf) gives a minimum threshold magnitude of 0.50 V under its test conditions, so this is about 0.20 V of nominal margin (**allowance**, not a tolerance bound). Scope VGS and LED_3V3 across USB insertion and reset with EN high-Z; verify no flash or brownout. Allow 500 ms after assertion for test firmware and confirm LED_3V3 has settled before sending data. Before releasing EN, send all black, wait for latch, and drive DATA low. Gate release has a nominal 100 kΩ × (10 + 1) µF ≈ 1.1 s time constant; Q4 turn-off is on the order of one second (roughly 1–2 s to threshold in the nominal model). The bleed's nominal time constant is 10 kΩ × 94 µF ≈ 0.94 s after cutoff; both figures are **allowances**. Scope gate release and verify LED_3V3 falls below 0.3 V within 5 s (proposed T9 criterion). Restart cold-inrush tests only after the rail falls below 0.1 V, not based on a fixed wait.

### Firmware contract for ZMK and Rust

Lighting defaults **off**, never auto-enables on reset or from a saved RGB setting, and is re-armed only explicitly on the bench. Gate control is active-low open-drain (or GPIO low / input-disconnected; no internal pull-down) at P0.08 (D0/RX), independent of the Hall GPIOs. Strip data takes P0.06 (D1/TX); do not enable a UART on these pins. [Nordic pin assignments](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html) and the [module pinout](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/) are the references; verify there is no clone peripheral or bootloader conflict. ZMK's stock underglow effect/restore path isn't the bench release: bind a dedicated application path to the strip driver and own Q4 independently. Rust follows the same contract with its SPIM/EasyDMA peripheral.

```dts
/* Sketch for a nice!nano board overlay and Zephyr ws2812_spi driver. */
#include <zephyr/dt-bindings/led/led.h>
#include <zephyr/dt-bindings/pinctrl/nrf-pinctrl.h>
&pinctrl {
    rgb_spi_default: rgb_spi_default {
        group1 { psels = <NRF_PSEL(SPIM_MOSI, 0, 6)>; };
    };
    rgb_spi_sleep: rgb_spi_sleep {
        group1 {
            psels = <NRF_PSEL(SPIM_MOSI, 0, 6)>;
            low-power-enable;
        };
    };
};
&spi3 {
    compatible = "nordic,nrf-spim";
    status = "okay";
    pinctrl-0 = <&rgb_spi_default>;
    pinctrl-1 = <&rgb_spi_sleep>;
    pinctrl-names = "default", "sleep";
    rgb_strip: ws2812@0 {
        compatible = "worldsemi,ws2812-spi";
        reg = <0>;
        spi-max-frequency = <4000000>;
        spi-one-frame = <0x70>;
        spi-zero-frame = <0x40>;
        reset-delay = <100>;
        chain-length = <6>;
        color-mapping = <LED_COLOR_ID_GREEN LED_COLOR_ID_RED LED_COLOR_ID_BLUE>;
    };
};
```

This overlay targets [ZMK's Zephyr v4.1.0+zmk-fixes pin](https://raw.githubusercontent.com/zmkfirmware/zmk/main/app/west.yml). Set `CONFIG_SPI=y`, `CONFIG_LED_STRIP=y` and `CONFIG_WS2812_STRIP_SPI=y`; keep stock `CONFIG_ZMK_RGB_UNDERGLOW` disabled. Specify the dedicated active-low open-drain gate as `<&gpio0 8 (GPIO_ACTIVE_LOW | GPIO_OPEN_DRAIN)>` in an application binding, not `ext-power`. The [pinned SPI binding](https://raw.githubusercontent.com/zmkfirmware/zephyr/v4.1.0%2Bzmk-fixes/dts/bindings/led_strip/worldsemi,ws2812-spi.yaml) and [driver](https://raw.githubusercontent.com/zmkfirmware/zephyr/v4.1.0%2Bzmk-fixes/drivers/led_strip/ws2812_spi.c) use one 8-bit MSB-first SPI byte per LED bit. At 4 MHz each symbol lasts 2.0 µs: `0x40` gives 0.25 µs high and 1.75 µs low, `0x70` gives 0.75 µs high and 1.25 µs low (inter-symbol low includes the next leading zero). These meet the drawing's listed limits at its test voltage; scope the first and final DIN, including the ≥100 µs low latch and idle state, because 3.3 V is out of spec. The coupon application and gate sequencing are not implemented or flashed. I2S/PWM is also possible if the chosen driver emits the same tested waveform and detaches the pin on shutdown, but SPI is the proposed baseline.

```text
state = OFF; release Q4 gate; disconnect SPIM MOSI; DATA = 0
arm only on explicit request and valid source/rail checks:
    DATA = 0; pull gate low; wait for stable LED rail (initial bench delay 500 ms)
    attach SPIM; send six black pixels; latch
on key change:                        // both ZMK and Rust
    send six black pixels and latch before selecting a different key
    frame = [black; 6]
    frame[chain_index(selected_key)] = min_per_channel(post_gamma_color, 10)
    send frame; latch; leave MOSI low
off/brownout/suspend:
    if safe, finish transmission; send black; latch
    disconnect SPIM; drive DATA low; release Q4 gate; state = OFF
```

The overlay above compiled on RemoteBox in `zmkfirmware/zmk-build-arm:4.1-branch`, against ZMK `08a86e6` and Zephyr `10ba6d0cb` (`v4.1.0+zmk-fixes`). The `nice_nano//zmk` build with the stock `tester_pro_micro` shield and `CONFIG_PM_DEVICE=y` generated both pinctrl states and linked the SPI strip driver. That is a compile test, not a coupon image to flash: the tester uses those pins for its own inputs and does not implement the Q4 gate or the Hall application.

The black inter-frame prevents overlap on a key handoff; characterize whether the internal PWM duty takes effect within a PWM cycle and lengthen the gap if needed. Six-pixel mode is a separate, bench-only opt-in after the baseline and one-key tests pass; it must not be selectable from the default ZMK or Rust configuration. If clone markings, rail droop, optics or Hall criteria fail, leave RGB off. Full keyboard power for 28 keys remains Open: simultaneous alignment alone would be approximately 1.12 A at this allowance, before MCU or sensors.
