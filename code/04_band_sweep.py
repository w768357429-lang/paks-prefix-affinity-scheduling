"""Routing-band width sweep for PAKS (Figure 7 and Table 11).

Runs the canonical band blocks through code/01_clean.py (189 runs each: 7 bands
b0..binf including b80 x 9 load points x 3 seeds, policy paks):
  * exp6_band.csv      - one_charge=False (per-request reservation), plotted in Figure 7.
  * exp6_band_mem.csv  - one_charge=True (shared-cache borrowing), tabulated in Table 11.

Both CSVs are written to code/results/ and mirrored to data/processed/.

Usage:
  python code/04_band_sweep.py
  python code/04_band_sweep.py --blocks exp6_band

"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Run the routing band sweeps via the canonical grid driver.")
    parser.add_argument("--blocks", default="exp6_band,exp6_band_mem",
                        help="Comma-separated canonical block names to run (default: %(default)s).")
    args = parser.parse_args()
    cmd = [sys.executable, os.path.join(HERE, "01_clean.py"), "--blocks", args.blocks]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
