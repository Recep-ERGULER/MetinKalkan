# Mimari ve çalışma yöntemi

## Modül haritası

```text
src/metinkalkan/
├── __init__.py            # Sürüm (__version__) burada tutulur
├── __main__.py            # python -m metinkalkan
├── cli.py                 # Komut satırı giriş noktaları (pyproject [project.scripts])
├── config.py              # models/, data/, reports/, logs/ yolları; METINKALKAN_HOME
├── ui/
│   └── streamlit_app.py   # Streamlit arayüzü
├── detection/
│   ├── detector.py        # Kural tabanlı tespit, doğrulama, aralık birleştirme, maskeleme
│   ├── person_guard.py    # Kişi adı bağlam kuralları ve ortak tespit akışı
│   └── ner_model.py       # Yerel Türkçe NER modeli: indirme, yükleme, çıkarım
├── documents/
│   └── importer.py        # TXT/DOCX/PDF metnini bellekte okuma ve sınır kontrolleri
└── evaluation/
    ├── generate.py        # Tekrarlanabilir sentetik veri üretimi
    └── evaluate.py        # Tam konum + etiket eşleşmeli P/R/F1 değerlendirmesi
```

Bağımlılık yönü tek yönlüdür: `ui` ve `evaluation`, `detection` ve `documents` paketlerini kullanır; `detection` arayüzden habersizdir. Böylece tespit motoru Streamlit olmadan test edilebilir ve değerlendirilebilir.

### Çalışma klasörü

Model, veri, rapor ve günlük klasörlerinin kökü `config.py` içinde şu sırayla belirlenir:

1. `METINKALKAN_HOME` ortam değişkeni,
2. paket kaynak klasöründen kuruluysa (`pip install -e .`) proje kökü,
3. aksi hâlde geçerli çalışma dizini.


## Hibrit tespit

Kişi adı tespitinde `savasy/bert-base-turkish-ner-cased` modeli kullanılır. Bu sürümde modele ek eğitim (*fine-tuning*) uygulanmamıştır. Modelin yalnızca `PER`/`PERSON` çıktıları maskeleme kapsamına alınır; kişi tespitleri ayrıca bağlam kuralları ve metin içindeki isim tekrarlarıyla desteklenir.

Uzun metinler, modelin örtüşen token pencereleriyle işlenir. Hibrit analiz sırasında model çalışmazsa eksik bir sonuç sunmak yerine hata gösterilir.

## Seçim ve maskeleme

Tespitler başlangıç ve bitiş karakter konumlarıyla temsil edilir. Kullanıcının bilgi türü seçimi, çakışan aralıklar birleştirilmeden önce uygulanır. Çakışmalarda birleşen aralık maskelenir; etiket önceliği şöyledir:

```text
EMAIL > IBAN > TC > PHONE > PERSON
```

## Eşik ve koruyucu mod

Varsayılan kişi modeli eşik puanı **0,50**, şüpheli kimlik ve IBAN adaylarını maskeleme seçeneği **açıktır**. Eşik yalnızca model tahminlerine uygulanır; bağlam kurallarına uygulanmaz. Daha düşük eşikler yanlış tespitleri artırabilir. Model puanı, kalibre edilmiş bir olasılık veya güvenlik garantisi değildir.

Koruyucu mod, kontrol basamağı geçersiz ya da eksik yazılmış bazı kimlik ve IBAN adaylarının da biçim ve bağlam kuralları kapsamında maskelenmesini sağlar. Kontrol basamağının geçerli olması, gerçek bir kimliği, hesabı veya sahibini doğrulamaz.

## Gizlilik ve yerel çalışma

Uygulama, analiz edilen kullanıcı metnini diske, veritabanına veya uygulama günlüklerine kaydetmez; metin oturum belleğinde işlenir. Çıktı indirme işlemi kullanıcının seçimiyle gerçekleşir. Bu açıklama etkileşimli uygulama içindir; komut satırı değerlendirmesi rapor dosyaları üretir ve `--include-error-text` seçildiğinde değerlendirme metinlerini de rapora ve terminal çıktısına ekler.

Model dosyaları ayrı bir indirme adımıyla alınır; `metinkalkan-download-model`, `metinkalkan/detection/ner_model.py` içindeki `MODEL_REVISION` ile sabitlenmiş depo sürümünü indirir. Çıkarım sırasında `local_files_only` kullanılır ve haricî metin API'si çağrılmaz. Streamlit kullanım telemetrisi kapalıdır; sunucu `127.0.0.1` adresine bağlanacak şekilde yapılandırılmıştır.

Bu yerel çalışma açıklaması, uygulamanın kullanıcının kendi bilgisayarında çalıştırıldığı kurulum için geçerlidir. Paylaşımlı bir sunucuya taşındığında metin o sunucuda işlenir. Temizleme işlemi ilgili oturum verilerini kaldırır; fiziksel belleğin sıfırlanmasını garanti etmez.
