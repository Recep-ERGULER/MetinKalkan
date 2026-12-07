"""Değerlendirme betiği: sentetik veri üzerinde P/R/F1 raporu üretir.

Kullanım (proje kökünden):  python scripts/degerlendir.py --help
Asıl kod: src/metinkalkan/evaluation/degerlendir.py
"""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

if __name__ == "__main__":
    runpy.run_module("metinkalkan.evaluation.degerlendir", run_name="__main__", alter_sys=True)
