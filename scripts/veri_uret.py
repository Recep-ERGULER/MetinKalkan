"""Sentetik başlangıç verisini üretir (varsayılan: data/sentetik_baslangic.jsonl).

Kullanım (proje kökünden):  python scripts/veri_uret.py --help
Asıl kod: src/metinkalkan/evaluation/veri_uret.py
"""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

if __name__ == "__main__":
    runpy.run_module("metinkalkan.evaluation.veri_uret", run_name="__main__", alter_sys=True)
