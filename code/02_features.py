"""02_features.py — processed -> derived aggregates.

Reads data/processed/*.csv and writes per-key means/stds to code/agg/, which the
analysis step and the figures consume. Thin wrapper around 02_aggregate.py: it
only redirects the input directory.
"""
import os
import runpy

ROOT = os.path.dirname(os.path.abspath(__file__))
os.environ["PAKS_INPUT"] = os.path.join(ROOT, "..", "data", "processed")
runpy.run_path(os.path.join(ROOT, "02_aggregate.py"), run_name="__main__")
