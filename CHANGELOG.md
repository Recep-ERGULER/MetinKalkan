# Değişiklik günlüğü

Bu dosyadaki biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) önerisine,
sürüm numaraları [Anlamsal Sürümleme](https://semver.org/lang/tr/) kurallarına uyar.

## [Yayımlanmadı]

### Değişti
- Kaynak kod `src/metinkalkan` paketine taşındı; alt paketler: `ui`, `detection`, `documents`, `evaluation`.
- Modül adları İngilizceye çekildi (`app.py` → `ui/streamlit_app.py`, `paths.py` → `config.py`,
  `document_import.py` → `importer.py`, `degerlendir.py` → `evaluate.py`, `veri_uret.py` → `generate.py`).
- `scripts/*.py` yerine kurulabilir komutlar geldi: `metinkalkan`, `metinkalkan-download-model`,
  `metinkalkan-generate-data`, `metinkalkan-evaluate`.
- Bağımlılıkların tek kaynağı `pyproject.toml`; `requirements.txt` kaldırıldı. Kurulum: `pip install -e .`
- Testler `tests/unit/` ve `tests/integration/` altına ayrıldı; çalıştırıcı pytest.
- README kısaltıldı; ayrıntılar `docs/` altındaki kurulum, kullanım, mimari ve değerlendirme belgelerine taşındı.

### Eklendi
- Değerlendirmeye mahremiyet metrikleri: karakter düzeyinde sızıntı ve aşırı maskeleme oranı,
  kısmi eşleşme, olgu/metin türü bazında özet ve bootstrap güven aralığı (`--bootstrap`).
- `data/zorluk_v1.jsonl` zorluk seti (309 örnek, 19 olgu) ve `docs/etiketleme.md` etiketleme kılavuzu.
- `METINKALKAN_HOME` ortam değişkeniyle model/veri/rapor klasörlerinin konumunu değiştirme.
- `metinkalkan` komutu gizlilik ayarlarını (127.0.0.1, telemetri kapalı, 10 MB sınır) çalışma dizininden
  bağımsız olarak uygular.
- ruff (lint + biçimlendirme), pre-commit kancaları ve GitHub Actions CI (Ubuntu + Windows, Python 3.11 ve 3.13).
- `.gitattributes` ile satır sonları sabitlendi.
- pyright tür denetimi (`[tool.pyright]`); VS Code Pylance artık `.venv` ve `src/` klasörünü doğru bulur.

### Düzeltildi
- Parantezli alan kodlarında açılış parantezi de maskeleniyor.

## [0.2.0]

- MetinKalkan ikinci sürüm: DOCX/PDF aktarımı, elle maskeleme, kişi numaralandırma, geri alma,
  sürümlü sentetik veri ve P/R/F1 değerlendirmesi.

## [0.1.0]

- İlk sürüm.
