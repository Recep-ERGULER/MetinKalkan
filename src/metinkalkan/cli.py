"""Komut satırı giriş noktaları.

``pyproject.toml`` içindeki ``[project.scripts]`` bu fonksiyonları komut olarak
kurar; örneğin ``metinkalkan`` arayüzü başlatır,
``metinkalkan-download-model`` NER modelini indirir.
"""

import sys
from pathlib import Path


def run_app() -> None:
    """Streamlit arayüzünü başlatır (``python -m metinkalkan`` ile aynı)."""
    from streamlit.web import cli as streamlit_cli

    app_path = Path(__file__).resolve().parent / 'ui' / 'streamlit_app.py'
    sys.argv = ['streamlit', 'run', str(app_path), *sys.argv[1:]]
    sys.exit(streamlit_cli.main())


def download_model() -> None:
    """NER modelini indirir ve yüklenebildiğini doğrular."""
    from .detection.ner_model import download_model as _download

    _download()


def generate_data() -> None:
    """Sentetik değerlendirme verisi üretir."""
    from .evaluation.generate import main

    main()


def evaluate() -> None:
    """Sentetik veri üzerinde P/R/F1 raporu üretir."""
    from .evaluation.evaluate import main

    main()
