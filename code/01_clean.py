"""01_clean.py — raw -> processed.

"Raw" for this study is the workload specification (family parameters, Zipf
exponent, prefix scale, arrival rates, seeds) in code/paks/workload.py; there is
no external raw file for the synthetic families. This step runs the full grid and
writes one CSV per experiment block, then mirrors them into data/processed/ so the
rest of the pipeline reads from the standard layout.

Trace families are the exception: they need the public traces described in
data/raw/README.md and are produced by 04_trace_replay.py.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
PROC = os.path.join(ROOT, "..", "data", "processed")

def main():
    subprocess.check_call([sys.executable, os.path.join(ROOT, "01_run_grid.py")])
    os.makedirs(PROC, exist_ok=True)
    n = 0
    for name in sorted(os.listdir(RES)):
        if name.endswith((".csv", ".json")):
            shutil.copy2(os.path.join(RES, name), os.path.join(PROC, name))
            n += 1
    print("data/processed updated: %d files" % n)

if __name__ == "__main__":
    main()
