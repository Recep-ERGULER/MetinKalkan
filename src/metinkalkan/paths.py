"""Proje genelinde kullanılan klasör yolları.

Yollar çalışma dizinine değil proje köküne göre hesaplanır; böylece betikler
hangi klasörden çalıştırılırsa çalıştırılsın aynı yerleri kullanır.
"""

from pathlib import Path

# src/metinkalkan/paths.py -> proje kökü üç üst klasör yukarıdadır.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODELS_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGS_DIR = PROJECT_ROOT / "logs"
