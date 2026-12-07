"""Test paketi.

Testler proje kökünden şu komutla çalıştırılır:
    python -m unittest discover -s tests -t .
Bu dosya, paket kurulmadan da `metinkalkan` içe aktarılabilsin diye src/ klasörünü ekler.
"""

import sys
from pathlib import Path

_SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)
