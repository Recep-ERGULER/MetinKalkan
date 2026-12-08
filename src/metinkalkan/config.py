"""Proje genelinde kullanılan klasör yolları.

Yollar çalışma dizinine göre değil, şu sırayla belirlenen çalışma köküne göre
hesaplanır:

1. ``METINKALKAN_HOME`` ortam değişkeni (tanımlıysa),
2. paket kaynak klasöründen çalışıyorsa (``pip install -e .``) proje kökü,
3. aksi hâlde (normal ``pip install .`` kurulumu) geçerli çalışma dizini.

Böylece paket site-packages içine kurulduğunda modeller ve raporlar
site-packages klasörüne yazılmaya çalışılmaz.
"""

import os
from pathlib import Path


def _resolve_home() -> Path:
    env_home = os.environ.get('METINKALKAN_HOME')
    if env_home:
        return Path(env_home).expanduser().resolve()
    # src/metinkalkan/config.py -> proje kökü iki üst klasör yukarıdadır.
    source_root = Path(__file__).resolve().parents[2]
    if (source_root / 'pyproject.toml').is_file():
        return source_root
    return Path.cwd()


PROJECT_ROOT = _resolve_home()

MODELS_DIR = PROJECT_ROOT / 'models'
DATA_DIR = PROJECT_ROOT / 'data'
REPORTS_DIR = PROJECT_ROOT / 'reports'
LOGS_DIR = PROJECT_ROOT / 'logs'
