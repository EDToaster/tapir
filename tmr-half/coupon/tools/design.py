"""TMR half test coupon: component and net manifest.

This file is the single source for the schematic, the board netlist, the BOM
and the pin map. Pin numbers are PCB pad numbers. Physical placement lives in
place_board.py. Evidence for each part is in ../README.md and ../../design-decisions.md.
"""
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEM = "tmr-coupon"
LIB = "TmrHalf"
REV = "A"


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "tmr-half-coupon/" + name))


# Both rails use 100 nF per key to comfortably clear TI's 10 nF minimum.
KEYS = [dict(n=n, col=(n - 1) % 3, row=(n - 1) // 3, rail="AB"[(n - 1) // 3]) for n in range(1, 7)]

# nice!nano v2 header, viewed from the top with the USB connector at the top
# edge and the module's components facing up. Pads 1-12 run down the left
# column, pads 13-24 run UP the right column (DIP order), so pad 24 is
# top-right. Source: nice!nano v2 pinout drawing (nicekeyboards.com).
CONTROLLER = {
    1: ("P0.06", "LED_DATA"), 2: ("P0.08", "LED_EN_N"), 3: ("GND", "GND"), 4: ("GND", "GND"),
    5: ("P0.17", "S0"), 6: ("P0.20", "S1"), 7: ("P0.22", "S2"), 8: ("P0.24", "S3"),
    9: ("P1.00", "MUX_EN_N"), 10: ("P0.11", "PWR_A_N"), 11: ("P1.04", "PWR_B_N"), 12: ("P1.06", None),
    13: ("P0.09", None), 14: ("P0.10", None), 15: ("P1.11", None), 16: ("P1.13", None),
    17: ("P1.15", None), 18: ("P0.02/AIN0", "AIN_A"), 19: ("P0.29/AIN5", "AIN_B"),
    20: ("P0.31/AIN7", "AIN_SPARE"), 21: ("VCC", "VCC"), 22: ("RST", "RST"), 23: ("GND", "GND"),
    24: ("B+", "BAT_SW"),
}

# Debug header J3, pin 1 first. S0 and the two mux outputs are kept apart by the spare ADC pad.
DEBUG = ["GND", "VCC", "VSW_A", "VS_A", "VSW_B", "VS_B", "S0", "AIN_SPARE", "MUXB", "MUXA"]

# Mux channel use. Keys sit on odd channels and the rail monitor on channel 7, so every analog pin of the
# SSOP-24 (pins 8, 6, 4, 2 and COM on pin 1) has a grounded channel pin beside it, and grounded pin 9 (I0)
# separates them from S0 on pin 10. Every even channel and channels 8-15 read ground.
KEY_CHANNELS = (1, 3, 5)
MON_CHANNEL = 7

# Net groups used by the board rules and by tools/check_analog.py.
ANALOG = tuple(f"OUT{n}" for n in range(1, 7)) + ("MUXA", "MUXB", "AIN_A", "AIN_B")
BATTERY = ("BAT_P", "BAT_F", "BAT_SW")
CONTROL = ("S0", "S1", "S2", "S3", "MUX_EN_N", "PWR_A_N", "PWR_B_N") + BATTERY
LED_ORDER = (3, 2, 1, 4, 5, 6)
LED_FAST = ("LED_DATA",) + tuple(f"LED_{side}{n}" for side in ("IN", "OUT")
                                                    for n in range(1, 7) if (side, n) != ("OUT", 6))
LED_POWER = ("LED_3V3", "LED_SW")

R0603, C0603 = "R_0603_1608Metric", "C_0603_1608Metric"
PARTS = {
    # value: (manufacturer part number, LCSC/JLCPCB code, JLC library class, description)
    "DRV5055A3QDBZR": ("DRV5055A3QDBZR", "C266128", "Extended", "TI linear Hall sensor, SOT-23 (DBZ)"),
    "CD74HC4067SM96": ("CD74HC4067SM96", "C98457", "Extended", "TI 16:1 analog multiplexer, SSOP-24"),
    "AO3401A": ("AO3401A", "C15127", "Basic", "P-channel MOSFET, SOT-23"),
    "100nF": ("CC0603KRX7R9BB104", "C14663", "Basic", "100 nF 50 V X7R 0603"),
    "100pF": ("CL10C101JB8NNNC", "C14858", "Basic", "100 pF 50 V C0G 0603"),
    "1uF": ("CL10A105KB8NNNC", "C15849", "Basic", "1 uF 50 V X5R 0603"),
    "0R": ("0603WAF0000T5E", "C21189", "Basic", "0 ohm 0603"),
    "4R7": ("0603WAF470KT5E", "C23164", "Basic", "4.7 ohm 1% 0603"),
    "100R": ("0603WAF1000T5E", "C22775", "Basic", "100 ohm 1% 0603"),
    "1k": ("0603WAF1001T5E", "C21190", "Basic", "1 kohm 1% 0603"),
    "10k": ("0603WAF1002T5E", "C25804", "Basic", "10 kohm 1% 0603"),
    "100k": ("0603WAF1003T5E", "C25803", "Basic", "100 kohm 1% 0603"),
    "S2B-PH-SM4-TB": ("S2B-PH-SM4-TB(LF)(SN)", "C295747", "Extended", "JST PH 2-pin side-entry battery connector"),
    "PCM12SMTR": ("PCM12SMTR", "C221841", "Extended", "C&K SPDT slide switch, side actuated, 0.3 A 6 V DC"),
    "KT-0603R": ("KT-0603R", "C2286", "Basic", "KENTO red reverse-battery LED, 0603"),
}

# New hand-fitted parts only. Keep the existing LCSC assembly identities separate.
# Each tuple ends with the verified DigiKey Canada product path.
DIGIKEY = {
    "AO3401A": ("Alpha & Omega Semiconductor", "AO3401A", "785-1001-1-ND", "alpha-omega-semiconductor-inc/AO3401A/1855773"),
    "SK6812MINI-E": ("Adafruit Industries", "4960", "1528-4960-ND", "adafruit-industries-llc/4960/14302512"),
    "10k": ("YAGEO", "RC0603FR-0710KL", "311-10.0KHRCT-ND", "yageo/RC0603FR-0710KL/726880"),
    "100k": ("YAGEO", "RC0603FR-07100KL", "311-100KHRCT-ND", "yageo/RC0603FR-07100KL/726889"),
    "1R": ("YAGEO", "RC0805FR-071RL", "311-1.00CRCT-ND", "yageo/RC0805FR-071RL/727443"),
    "470R": ("Panasonic Industry", "ERJ-3EKF4700V", "P470HCT-ND", "panasonic-industry/ERJ-3EKF4700V/1746417"),
    "100nF": ("YAGEO", "CC0603KRX7R8BB104", "311-1341-1-ND", "yageo/CC0603KRX7R8BB104/2103079"),
    "1uF": ("YAGEO", "CC0603KRX7R8BB105", "311-1802-1-ND", "yageo/CC0603KRX7R8BB105/5195210"),
    "10uF": ("Samsung Electro-Mechanics", "CL21A106KACLRNC", "1276-2397-1-ND", "samsung-electro-mechanics/CL21A106KACLRNC/3888055"),
    "47uF": ("Murata Electronics", "GRM31CR61A476KE15L", "490-9673-1-ND", "murata-electronics/GRM31CR61A476KE15L/4359666"),
}


def circuit():
    out = []

    def add(ref, value, fp, pins, *, dnp=False, fit="jlc", note=""):
        mpn, lcsc, klass, desc = PARTS.get(value, ("", "", "", ""))
        vendor = {}
        if fit == "led-hand":
            maker, mpn, dk, product = DIGIKEY[value]
            lcsc = klass = desc = ""
            vendor = dict(manufacturer=maker, digikey=dk, listing=f"https://www.digikey.ca/en/products/detail/{product}")
        out.append(dict(
            ref=ref, value=value, footprint=f"{LIB}:{fp}", uuid=uid(ref), dnp=dnp, fit=fit,
            mpn=mpn, lcsc=lcsc, jlc_class=klass, description=desc or note,
            pins={str(n): dict(name=name, net=net, type=t) for n, (name, net, t) in pins.items()}, **vendor))

    def two(ref, value, a, b, **kw):
        fp = ({"1R": "R_0805_2012Metric", "10uF": "C_0805_2012Metric", "47uF":"C_1206_3216Metric"}.get(value)
              or (R0603 if ref.startswith("R") else C0603))
        add(ref, value, fp, {1: ("1", a, "passive"), 2: ("2", b, "passive")}, **kw)

    # Controller module. Hand-fitted on the top side; nothing here is assembled by the fab.
    # Pin types are the real electrical roles, so ERC can find an undriven input or two outputs tied together.
    types = {"VCC": "power_out", "GND": "power_in", "B+": "power_in", "RST": "input",
             "P0.06": "output", "P0.08": "output"}
    add("A1", "nice!nano v2 (clone)", "ProMicro_nRF52840_THT",
        {n: (name, net, types.get(name, "bidirectional")) for n, (name, net) in CONTROLLER.items()},
        fit="hand", note="nRF52840 Pro Micro-format controller, owner supplied")

    # One sensor cell per key.
    for k in KEYS:
        n, rail = k["n"], "VS_" + k["rail"]
        add(f"U{n}", "DRV5055A3QDBZR", "SOT-23-3_DBZ_Coupon",
            {1: ("VCC", rail, "power_in"), 2: ("OUT", f"OUT{n}", "output"), 3: ("GND", "GND", "power_in")})
        two(f"C{n}", "100nF", rail, "GND")
        # Retain the pads for layout continuity. TI §7.1.3 requires series isolation for a shunt filter.
        two(f"C{10 + n}", "100pF", f"OUT{n}", "GND", dnp=True)

    # One 16:1 multiplexer per rail. Channels 1, 3 and 5 are keys, channel 7 reads the
    # rail through a divider, every other channel is tied to ground.
    order = {1: "COM", **{p: f"I{9 - p}" for p in range(2, 10)}, 10: "S0", 11: "S1", 12: "GND",
             13: "S3", 14: "S2", 15: "E_N", **{p: f"I{31 - p}" for p in range(16, 24)}, 24: "VCC"}
    for ref, rail, keys in (("U7", "A", (1, 2, 3)), ("U8", "B", (4, 5, 6))):
        nets = {"COM": "MUX" + rail, "GND": "GND", "VCC": "VCC", "E_N": "MUX_EN_N",
                **{f"S{i}": f"S{i}" for i in range(4)}, **{f"I{i}": "GND" for i in range(16)},
                **{f"I{i}": f"OUT{key}" for i, key in zip(KEY_CHANNELS, keys)}, f"I{MON_CHANNEL}": "MON_" + rail}
        kinds = {"VCC": "power_in", "GND": "power_in", "E_N": "input", **{f"S{i}": "input" for i in range(4)}}
        add(ref, "CD74HC4067SM96", "SSOP-24_5.3x8.2mm_P0.65mm",
            {p: (name, nets[name], kinds.get(name, "passive")) for p, name in order.items()})

    # Sensor rail switches. The gate pull-down keeps each rail ON until firmware drives the pin high.
    for i, rail in enumerate("AB", 1):
        add(f"Q{i}", "AO3401A", "SOT-23",
            {1: ("G", "GATE_" + rail, "input"), 2: ("S", "VCC", "passive"), 3: ("D", "VSW_" + rail, "passive")})
        two(f"R{i}", "100R", f"PWR_{rail}_N", "GATE_" + rail)
        two(f"R{i + 2}", "100k", "GATE_" + rail, "GND")
        two(f"R{i + 4}", "4R7", "VSW_" + rail, "VS_" + rail)      # current-sense shunt
        two(f"R{i + 6}", "10k", "VS_" + rail, "MON_" + rail)      # rail monitor, upper
        two(f"R{i + 8}", "10k", "MON_" + rail, "GND")             # rail monitor, lower
        two(f"C{i + 16}", "100pF", "MON_" + rail, "GND")              # small, so the monitor follows the rail edge
        two(f"R{i + 10}", "0R", "MUX" + rail, "AIN_" + rail)      # ADC series position
        two(f"C{i + 18}", "1nF", "AIN_" + rail, "GND", dnp=True, note="Optional ADC input capacitor, not fitted")
        two(f"C{i + 6}", "100nF", "VCC", "GND")                    # mux supply bypass
    two("R13", "10k", "MUX_EN_N", "GND")
    two("C9", "1uF", "VCC", "GND")

    # Optional battery path: connector -> reverse-polarity FET -> slide switch -> controller B+.
    # On battery alone Q3's body diode lifts the source for a correctly wired cell, turning the channel on.
    # A reversed cell is blocked only while its source isn't driven high by the USB charger via S1.
    add("J1", "S2B-PH-SM4-TB", "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
        {1: ("BAT+", "BAT_P", "passive"), 2: ("BAT-", "GND", "passive"), "MP": ("MP", "GND", "passive")})
    add("Q3", "AO3401A", "SOT-23",
        {1: ("G", "BAT_G", "input"), 2: ("S", "BAT_F", "passive"), 3: ("D", "BAT_P", "passive")})
    two("R14", "100k", "BAT_G", "GND")
    two("R15", "1k", "BAT_P", "BAT_REV")
    add("D1", "KT-0603R", "LED_KENTO_KT-0603R",
        {1: ("A", "GND", "passive"), 2: ("K", "BAT_REV", "passive")})
    add("S1", "PCM12SMTR", "SW_SPDT_CK_PCM12SMTR",
        {1: ("ON", "BAT_SW", "passive"), 2: ("COM", "BAT_F", "passive"), 3: ("OFF", None, "passive"),
         "MP": ("SHELL", "GND", "passive")})
    add("J2", "RESET pads", "PinHeader_1x02_P2.54mm",
        {1: ("RST", "RST", "passive"), 2: ("GND", "GND", "passive")}, fit="none",
        note="Short these two pads to reset; double-tap for the bootloader")
    add("J3", "Debug header", "PinHeader_1x10_P2.54mm",
        {i: (net, net, "passive") for i, net in enumerate(DEBUG, 1)}, fit="none",
        note="Optional 2.54 mm header or probe points")

    def led(ref, value, fp, pins, note=""):
        add(ref, value, fp, pins, fit="led-hand", note=note)

    led("Q4", "AO3401A", "SOT-23",
        {1: ("G", "LED_GATE", "input"), 2: ("S", "VCC", "passive"),
         3: ("D", "LED_SW", "passive")}, "Normally off high-side switch for lighting only")
    for ref, value, a, b in (
        ("R16", "100k", "LED_GATE", "VCC"), ("R17", "10k", "LED_EN_N", "LED_GATE"),
        ("R18", "1R", "LED_SW", "LED_3V3"), ("R19", "10k", "LED_IN1", "GND"),
        ("R20", "10k", "LED_3V3", "GND"),
        ("C21", "10uF", "LED_GATE", "VCC"), ("C22", "1uF", "LED_GATE", "LED_SW"),
        ("C23", "47uF", "LED_3V3", "GND"), ("C24", "47uF", "LED_3V3", "GND"),
    ):
        two(ref, value, a, b, fit="led-hand")
    for i, key in enumerate(LED_ORDER, 1):
        led(f"D{i+1}", "SK6812MINI-E", "RGB_SK6812MINI_E_Reverse",
            {1: ("VDD", "LED_3V3", "power_in"), 2: ("DOUT", f"LED_OUT{i}" if i < 6 else None, "output"),
             3: ("GND", "GND", "power_in"), 4: ("DIN", f"LED_IN{i}", "input")},
            f"K{key}, chain position {i}; Adafruit 4960 10-pack")
        two(f"R{i+22}", "470R", "LED_DATA" if i == 1 else f"LED_OUT{i-1}", f"LED_IN{i}", fit="led-hand")
        two(f"C{i+24}", "100nF", "LED_3V3", "GND", fit="led-hand")
    return {"title": f"TMR half test coupon, rev {REV}", "components": out}


def mechanical():
    """Board-only items with no schematic symbol."""
    return ([dict(ref=f"SW{k['n']}", value="Gateron KS-33D LP magnetic", footprint="SW_Gateron_LP_Magnetic_KS-33D")
             for k in KEYS]
            + [dict(ref=f"H{i}", value="M2", footprint="MountingHole_M2_NPTH") for i in range(1, 5)]
            + [dict(ref=f"FID{i}", value="Fiducial", footprint="Fiducial_1mm_Mask2mm") for i in range(1, 4)])


if __name__ == "__main__":
    (ROOT / "build").mkdir(exist_ok=True)
    data = circuit()
    (ROOT / "build" / "design.json").write_text(json.dumps(data, indent=2) + "\n")
    nets = sorted({p["net"] for c in data["components"] for p in c["pins"].values() if p["net"]})
    print(len(data["components"]), "components,", len(nets), "nets")
