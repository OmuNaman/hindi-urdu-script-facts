"""Rebuild every paper table, number and figure from the frozen result files.

Runs the display builders in dependency order. Needs only the CPU analysis
environment (requirements-analysis.txt); no GPU, network or private data.

    python rebuild_paper_displays.py
    git diff --ignore-cr-at-eol --stat submission/latex

The second command should list only the figure PDFs, whose embedded
creation timestamps change on every build.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILDERS = [
    "build_numbers",               # numeric macros used in the text
    "build_tables",                # Tables 5, 7, 14-17
    "build_figures",               # Figures 3, 5, 6
    "build_patch_diagram",         # Figure 1 schematic
    "build_readability_displays",  # Tables 1-3, Figure 2
    "build_ending_displays",       # Tables 9-11
    "build_paper3_displays",       # Tables 4, 6, 12, 13, Figure 4
]

for name in BUILDERS:
    script = ROOT / "submission" / "scripts" / f"{name}.py"
    print(f"--> {name}", flush=True)
    result = subprocess.run([sys.executable, str(script)], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"{name} failed with exit code {result.returncode}")
print("All displays rebuilt under submission/latex/.")
