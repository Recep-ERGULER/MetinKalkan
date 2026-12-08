# MetinKalkan

[![CI](https://github.com/Recep-ERGULER/MetinKalkan/actions/workflows/ci.yml/badge.svg)](https://github.com/Recep-ERGULER/MetinKalkan/actions/workflows/ci.yml)

**Türkçe Metinlerde Hibrit Doğal Dil İşleme Yöntemleriyle Kişisel Bilgi Tespiti ve Maskeleme**

<p align="center">
  <img src="docs/screenshots/metinkalkan-sonuc.png" alt="MetinKalkan tespit ve maskeleme sonucu" width="100%">
  <br>
  <sub>Tespit edilen bilgiler metin üzerinde işaretlenir, maskelenmiş çıktı paylaşmadan önce kontrol edilip düzeltilebilir</sub>
</p>

<p align="center">
  <img src="docs/screenshots/metinkalkan-giris.png" alt="MetinKalkan giriş ekranı" width="80%">
  <br>
  <sub>Çalışma modu, aranacak bilgi türleri ve TXT / DOCX / PDF belge yükleme</sub>
</p>

MetinKalkan, Türkçe metinlerdeki kişisel bilgileri tespit etmek, maskelemek ve paylaşmadan önce gözden geçirmek için geliştirilmiş yerel bir Python/Streamlit uygulamasıdır. Hibrit yaklaşımı; Türkçe adlandırılmış varlık tanıma (NER) modelini, bağlam kurallarını ve düzenli ifadeleri bir araya getirir.

Proje, akademik çalışma kapsamında geliştirilen bir başlangıç sürümüdür. Otomatik tespitler kullanıcı incelemesini destekler; eksiksiz tespit veya tam anonimleştirme garantisi sunmaz.

## Temel özellikler

- **Beş bilgi türü:** Kişi adı, Türkiye telefon numarası, e-posta, T.C. kimlik numarası adayı ve TR IBAN tespiti.
- **İki çalışma modu:** Model ve kuralları birleştiren hibrit mod veya yalnızca kural tabanlı analiz.
- **TXT, DOCX ve PDF desteği:** TXT kodlama seçimi, Word paragrafları ve tabloları, metin katmanı bulunan PDF sayfalarından metin aktarımı.
- **Konuma dayalı maskeleme:** Yalnızca tespit edilen karakter aralıklarının değiştirilmesi ve çakışan tespitlerin birleştirilmesi.
- **İncelenebilir sonuçlar:** Metin üzerinde vurgular, tespit ayrıntıları ve kişi modeli tahminlerinin kabul/ret kararları.
- **Düzenlenebilir çıktı:** Maskelenmiş metni elle düzeltme ve son hâlini TXT olarak indirme.
- **Yerel analiz:** Önceden indirilen model dosyalarıyla, haricî metin API'sine ihtiyaç duymadan çalışma.

## Desteklenen bilgi türleri

| Etiket | Bilgi türü | Tespit yaklaşımı |
| --- | --- | --- |
| `PERSON` | Kişi adı ve soyadı | Türkçe NER modeli, açık isim alanları, tanıtım bağlamları ve isim tekrarları |
| `PHONE` | Türkiye telefon numarası | Biçim ve bağlam kuralları |
| `EMAIL` | E-posta adresi | Düzenli ifadeler |
| `TC` | T.C. kimlik numarası adayı | Sayı örüntüleri, kontrol basamağı ve kimlik bağlamı |
| `IBAN` | TR IBAN adayı | Biçim, kontrol basamağı ve IBAN bağlamı |

Kişi adları yalnızca **Hibrit** modda aranır. Kurum ve yer adları (`ORG`, `LOC`), adresler, URL'ler, IP adresleri ve OCR bu sürümün kapsamı dışındadır.

## Hızlı başlangıç

Python 3.11 veya üzeri gerekir (geliştirme ortamı: Python 3.13). Komutları proje kök klasöründe (`pyproject.toml` dosyasının bulunduğu yer) çalıştırın:

```powershell
# 1. Sanal ortamı oluşturun ve paketi kurun.
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .

# 2. Kişi adı modelini indirin ve yüklenebildiğini doğrulayın.
.\.venv\Scripts\metinkalkan-download-model.exe

# 3. Uygulamayı başlatın.
.\.venv\Scripts\metinkalkan.exe
```

Uygulama [127.0.0.1:8501](http://127.0.0.1:8501) adresinde açılır. Sonraki açılışlarda `baslat.bat` dosyasına çift tıklamanız yeterlidir.

Yalnızca kural motorunu denemek için model indirme adımını atlayıp arayüzden **Yalnızca kurallar** modunu seçin. Bu mod kişi adlarını maskelemez.

macOS/Linux komutları ve sorun giderme için [kurulum kılavuzuna](docs/kurulum.md) bakın.

## Belgeler

| Belge | İçerik |
| --- | --- |
| [docs/kurulum.md](docs/kurulum.md) | Ayrıntılı kurulum, ilk kullanım, sorun giderme |
| [docs/kullanim.md](docs/kullanim.md) | Belge sınırları ve arayüzün adım adım kullanımı |
| [docs/mimari.md](docs/mimari.md) | Modül haritası, hibrit tespit, maskeleme, gizlilik |
| [docs/degerlendirme.md](docs/degerlendirme.md) | Sentetik veri, değerlendirme komutları ve metriklerin yorumu |
| [CHANGELOG.md](CHANGELOG.md) | Sürüm notları |

## Proje yapısı

```text
MetinKalkan/
├── src/metinkalkan/        # Uygulama paketi (ayrıntı: docs/mimari.md)
│   ├── ui/                 #   Streamlit arayüzü
│   ├── detection/          #   Kural, kişi adı ve NER tespit motoru
│   ├── documents/          #   TXT/DOCX/PDF metin aktarımı
│   ├── evaluation/         #   Sentetik veri üretimi ve P/R/F1 değerlendirmesi
│   ├── cli.py              #   Komut satırı giriş noktaları
│   └── config.py           #   Klasör yolları
├── tests/
│   ├── unit/               # Alt paketleri yansıtan birim testleri
│   ├── integration/        # Gerçek modelle çalışan isteğe bağlı testler
│   └── factories.py        # Testler için bellek içi DOCX/PDF üreticileri
├── docs/                   # Kurulum, kullanım, mimari, değerlendirme
├── .github/workflows/      # CI: ruff + pytest (Ubuntu ve Windows)
├── .streamlit/config.toml  # Tema ve sunucu ayarları
├── pyproject.toml          # Paket, bağımlılık, komut, pytest ve ruff ayarlarının tek kaynağı
├── .pre-commit-config.yaml # Commit öncesi otomatik kontroller
├── baslat.bat              # Windows için tek tıkla başlatıcı
└── CHANGELOG.md
```

`models/`, `data/`, `reports/` ve `logs/` klasörleri yerelde üretilir ve `.gitignore` ile depo dışında tutulur.

## Komutlar

| Komut | Görev |
| --- | --- |
| `metinkalkan` | Arayüzü başlatır (`python -m metinkalkan` ile aynı) |
| `metinkalkan-download-model` | Sabitlenmiş NER model sürümünü indirir ve doğrular |
| `metinkalkan-generate-data` | Sentetik değerlendirme verisi üretir |
| `metinkalkan-evaluate` | Kural / NER / hibrit P/R/F1 raporu üretir |

Sanal ortam etkin değilse komutları `.\.venv\Scripts\` önekiyle çalıştırın.

## Geliştirme

```powershell
# Geliştirme araçlarıyla kurulum (pytest, ruff, pyright, pre-commit)
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\pre-commit.exe install     # her commit öncesi otomatik kontrol

# Testler ve kod kalitesi
.\.venv\Scripts\pytest.exe                 # tüm testler
.\.venv\Scripts\pytest.exe --cov           # kapsam raporuyla
.\.venv\Scripts\ruff.exe check .           # lint
.\.venv\Scripts\ruff.exe format .          # biçimlendirme
.\.venv\Scripts\pyright.exe                # tür denetimi (VS Code Sorunlar paneliyle aynı)
```

Gerçek model testleri varsayılan olarak atlanır; model indirildikten sonra `METINKALKAN_TEST_NER=1` ortam değişkeniyle etkinleştirilir (ayrıntı: [docs/degerlendirme.md](docs/degerlendirme.md)). Her push ve pull request'te aynı kontroller GitHub Actions üzerinde çalışır.

## Gizlilik

Uygulama, analiz edilen metni diske, veritabanına veya günlüklere kaydetmez. Sunucu yalnızca `127.0.0.1` adresine bağlanır, Streamlit telemetrisi kapalıdır ve model çıkarımı yerel dosyalarla yapılır. Ayrıntılar: [docs/mimari.md](docs/mimari.md#gizlilik-ve-yerel-çalışma).

## Bilinen sınırlamalar

- Model ve bağlam kuralları kişisel bilgileri kaçırabilir veya sıradan ifadeleri yanlış sınıflandırabilir.
- Kontrol basamağı geçerli rastgele bir sayı, T.C. kimlik numarası adayı olarak değerlendirilebilir.
- Serbest yazımlı telefonların, yazıyla yazılan sayıların ve uluslararası e-posta biçimlerinin tamamı desteklenmez.
- Türkçe kişi ekleri ve apostroflu kullanımlar için işleme kuralları bulunur; tüm dilsel durumlar çözümlenmiş değildir.
- Maskelenmiş bir metnin bağlamı kişiyi hâlâ tanınabilir kılabilir. Maskeleme, tam anonimleştirme anlamına gelmez.

Paylaşılacak metin son kontrolden geçirilmelidir. Proje, resmî kimlik doğrulama hizmeti veya kurumsal veri güvenliği sertifikası sunmaz.

## Kaynaklar ve üçüncü taraf bileşenler

- [Türkçe NER modeli — savasy/bert-base-turkish-ner-cased](https://huggingface.co/savasy/bert-base-turkish-ner-cased)
- [BERTurk taban modeli — dbmdz/bert-base-turkish-cased](https://huggingface.co/dbmdz/bert-base-turkish-cased)
- [Hugging Face Transformers — pipeline belgeleri](https://huggingface.co/docs/transformers/main_classes/pipelines)
- [Streamlit belgeleri](https://docs.streamlit.io/)

Modelin kullanım ve atıf koşulları kendi model kartı ve lisansına tabidir. Model ağırlıkları dağıtım paketinde yeniden dağıtılmaz; kurulum sırasında indirilir.
