#!/usr/bin/env python3
"""Verify that the independent schematic fixture rejects coherent LED design faults.

Mutate copies of both the manifest and the exported netlist, so a plain
manifest/EDA parity check would accept each injected fault. Do not edit CAD.
"""
import subprocess
import sys

CASES = (
    ("broken chain", [("D3", "4", "LED_IN2", None)]),
    ("misordered chain", [("D2", "4", "LED_IN1", "LED_IN2"), ("D3", "4", "LED_IN2", "LED_IN1")]),
    ("wrong supply pin", [("D2", "1", "LED_3V3", "VCC")]),
)

DRIVER = '''
import ast
from pathlib import Path
import runpy
import sys
import tempfile
import xml.etree.ElementTree as ET
import design

document = ET.parse(sys.argv[1])
nets = {node.get("name"): node for node in document.findall("./nets/net")}
manifest = design.circuit()
parts = {c["ref"]: c for c in manifest["components"]}
for ref, pin, old, new in ast.literal_eval(sys.argv[2]):
    node, = nets[old].findall(f"node[@ref='{ref}'][@pin='{pin}']")
    nets[old].remove(node)
    if new:
        nets[new].append(node)
    assert parts[ref]["pins"][pin]["net"] == old
    parts[ref]["pins"][pin]["net"] = new
design.circuit = lambda: manifest
with tempfile.TemporaryDirectory() as temp:
    modified = Path(temp) / "fault.xml"
    document.write(modified, encoding="utf-8")
    sys.argv[1:] = [str(modified)]
    runpy.run_path("tools/check_schematic.py", run_name="__main__")
'''


def verify(netlist, cases, group):
    for label, changes in cases:
        result = subprocess.run([sys.executable, "-c", DRIVER, netlist, repr(changes)],
                                env={"PYTHONPATH": "tools"}, text=True, capture_output=True)
        expected = [f"CRITICAL CONNECTION {ref}.{pin}:" for ref, pin, _, _ in changes]
        if (result.returncode != 1 or any(marker not in result.stdout for marker in expected)
                or "MISMATCH (" in result.stdout):
            raise SystemExit(f"{label} was not rejected by the independent fixture:\n{result.stdout}{result.stderr}")
        print(f"{group} fault injection ({label}): rejected by independent fixture: "
              + ", ".join(f"{ref}.{pin}" for ref, pin, _, _ in changes))


if __name__ == "__main__":
    verify(sys.argv[1], CASES, "LED")
