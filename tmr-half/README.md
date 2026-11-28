# TMR half

A 28-key analog keyboard for the left hand with magnetic sensors under low-profile MX-style switches. It is half-size to leave more desk room for a mouse. Targets are an adjustable actuation point, rapid trigger, 1 kHz USB polling, and the lowest practical sensor power.

**Status: rev A test coupon rebuilt with the proposed Hall substitution; not ordered.** The 2 × 3 key [test coupon](coupon/README.md) has a checked schematic, routed board and fabrication files. No hardware has been tested. The full 28-key board and the firmware do not exist yet. Decisions and evidence are in [design-decisions.md](design-decisions.md), and the history is in [design-journal.md](design-journal.md).

## Layout

6 columns × 5 rows, 28 keys. The bottom-left and bottom-right positions are empty.

| | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Row 1 | Esc | 1 | 2 | 3 | 4 | 5 |
| Row 2 | Tab | Q | W | E | R | T |
| Row 3 | Shift | A | S | D | F | G |
| Row 4 | Ctrl | Z | X | C | V | B |
| Row 5 | (blank) | Menu | Mod1 | Mod2 | Alt | (blank) |


## Core parts

- Switch: Gateron Low Profile Magnetic Jade Pro
- Sensor: TI DRV5055A3QDBZR on the coupon ([D20](design-decisions.md#hall-substitution), Proposed), placed as in [Partial-Gauss](https://github.com/cr3eperall/partialgauss). The original MDT TMR2617S-AAC-0.500-500 stays documented under [D6](design-decisions.md#original-sensor).
- Controller: nice!nano v2 clone (nRF52840)
- Readout: two CD74HC4067 16:1 analog multiplexers (proposed; see [analog-readout.md](analog-readout.md))
- Firmware: ZMK with [zmk-feature-hall-effect](https://github.com/cr3eperall/zmk-feature-hall-effect) on the test board, then custom Rust firmware with a WebUSB settings page for the final build

Project rules are in [AGENTS.md](AGENTS.md).
