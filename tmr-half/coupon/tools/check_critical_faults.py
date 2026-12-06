#!/usr/bin/env python3
"""Verify that the independent critical fixture rejects coherent non-LED faults."""
import sys

from check_led_faults import verify

CASES = (
    ("wrong Hall rail", [("U1", "1", "VS_A", "VS_B")]),
    ("swapped ADC inputs", [("A1", "18", "AIN_A", "AIN_B"), ("A1", "19", "AIN_B", "AIN_A")]),
)

if __name__ == "__main__":
    verify(sys.argv[1], CASES, "critical connection")
