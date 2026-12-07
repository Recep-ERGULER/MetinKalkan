# MetinKalkan 

**Türkçe Metinlerde Hibrit Doğal Dil İşleme Yöntemleriyle Kişisel Bilgi Tespiti ve Maskeleme**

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

Mevcut Windows geliştirme ortamı **Python 3.13.15 (64 bit)** kullanır. Aşağıdaki kurulum komutları Python 3.13 içindir.

Aşağıdaki komutları `requirements.txt` dosyasının bulunduğu `MetinKalkan` proje kök klasöründe çalıştırın:

```powershell
# Sanal ortamı oluşturun ve bağımlılıkları kurun.
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Kişi adı modelini indirin ve yüklenebildiğini doğrulayın.
.\.venv\Scripts\python.exe scripts\model_indir.py

# Uygulamayı başlatın.
.\.venv\Scripts\python.exe -m streamlit run src/metinkalkan/app.py
```

Uygulamaya varsayılan olarak [localhost:8501](http://localhost:8501) adresinden erişebilirsiniz. Sonraki açılışlarda `baslat.bat` dosyasını kullanabilirsiniz. Sanal ortamı ayrıca etkinleştirmeniz gerekmez.

Yalnızca kural motorunu denemek için model indirme adımını atlayıp arayüzden **Yalnızca kurallar** modunu seçin. Bu mod kişi adlarını maskelemez.

Ayrıntılı kurulum, macOS/Linux komutları ve sorun giderme adımları için [kurulum kılavuzuna](docs/KURULUM.md) bakın.

## Belge desteği ve aktarım sınırları

| Girdi | Boyut sınırı | Aktarılan içerik |
| --- | --- | --- |
| Doğrudan metin | 20.000 karakter | Giriş alanına yazılan veya yapıştırılan metin |
| TXT | 2 MB | Seçilen kodlamayla okunan düz metin: UTF-8, Windows Türkçe veya UTF-16 |
| DOCX | 10 MB | Paragraflar, tablolar ve ana metnin sonuna eklenen üst/alt bilgiler |
| PDF | 10 MB, en fazla 100 sayfa | Sayfaların mevcut metin katmanı |

10 MB'tan büyük dosyalar yükleme ekranında reddedilir. Tüm dosya türlerinde aktarılan metin **20.000 karakteri aşamaz**. Sınırı aşan belgeler kesilmeden reddedilir. Yalnızca metin aktarılır; kaynak belgenin biçimi korunmaz ve sonuç **TXT** olarak indirilir.

- Görsellerdeki yazılar okunmaz; OCR desteği yoktur.
- Şifreli PDF'ler ve okunabilir metin içermeyen sayfası bulunan PDF'ler reddedilir.
- DOCX içinde metin kutusu veya dipnot saptandığında aktarım durdurulur. İçerik denetimlerinin (form alanları, otomatik içindekiler tablosu, kapak sayfası) görünen metni aktarılır.
- Word yorumları ve PDF açıklamaları aktarılmaz.

## Kullanım

### 1. Metni hazırlayın ve analiz edin

1. Metni giriş alanına yapıştırın, TXT/DOCX/PDF dosyasından aktarın veya **Kurmaca örneği yükle** düğmesini kullanın.
2. Çalışma modunu ve aranacak bilgi türlerini seçin.
3. Gerekirse kişi adı modeli eşik puanını ve **Şüpheli kimlik ve IBAN adaylarını da maskele** seçeneğini ayarlayın.
4. **Bilgileri tespit et ve maskele** düğmesiyle analizi başlatın.

Her yeni analiz, bulunan bütün alanları maskeleme için seçili başlatır. Metin veya analiz ayarları değiştiğinde önceki sonuç kaldırılır.

### 2. Maskelenecek alanları seçin

**Hangi alanlar maskelensin?** bölümünde tespitleri tek tek inceleyin. Bir satırdaki **Maskele** işaretini kaldırdığınızda yalnızca o konumdaki bilgi açık bırakılır; çıktı ve soldaki vurgular birlikte güncellenir.

**Tüm seçimleri kaldır**, otomatik ve elle eklenen bütün alanların maskelerini kaldırır. Alanlar listede kalır ve yeniden seçilebilir. Önceki seçimlere dönmek için **Son işlemi geri al** düğmesini kullanabilirsiniz.

### 3. Kaçırılan bilgileri elle ekleyin

Soldaki **Seçili tespitler** alanının altında bulunan **Kaçırılan bilgiyi elle maskele** bölümünü açın:

1. Orijinal metindeki ifadeyi aynen yazın veya kopyalayın.
2. Bilgi türünü ve maskelenecek eşleşmeleri seçin.
3. **Seçilen alanları maskele** düğmesine basın.

Arama büyük/küçük harfe duyarlıdır ve birden fazla eşleşme seçilebilir. Fareyle metin sürükleyerek alan seçimi desteklenmez. Mevcut alanlarla çakışan eşleşmeler yeniden eklenmez; bu alanların **Maskele** seçeneği kullanılmalıdır.

Adres, takip kodu veya başka bir ifade için **ÖZEL BİLGİ** türünü seçebilirsiniz. Bu alanlar çıktıda `[ÖZEL BİLGİ]` olarak gösterilir. Tür yalnızca elle ekleme için kullanılır; otomatik tespit ve değerlendirme sınıflarına dahil değildir.

Yanlış eklenen bir alanı silmek için **Elle eklenen alanlar** listesindeki **Kaldır** düğmesini kullanın. Satır ve konum bilgileri, aynı ifadenin tekrarlarını ayırt etmenize yardımcı olur. Diğer seçimler korunur; kaldırılan ifade yeniden eklenebilir. Alanı silmeden geçici olarak görünür yapmak için **Maskele** işaretini kaldırın.

### 4. Kişileri numaralandırın ve işlemleri geri alın

**Kişileri numaralandır** seçeneği, `[AD SOYAD]` yerine `[KİŞİ_1]`, `[KİŞİ_2]` gibi etiketler üretir. Türkçe büyük/küçük harf ve boşluk farkları dışında aynı olan adlar aynı etiketi alır. `Ahmet` ile `Ahmet Yılmaz` gibi kısa ve tam adlar otomatik olarak birleştirilmez.

Bu eşleştirme kimlik doğrulaması değildir; aynı adı taşıyan farklı kişiler ayırt edilemez. Numaralar mevcut analiz içinde korunur, yeni analizde yeniden oluşturulur.

**Son işlemi geri al**, mevcut analizdeki son **20 maskeleme işlemini** sırayla geri alır. Geçmiş; elle alan ekleme/kaldırmayı, maskeleme seçimlerini ve kişi numaralandırma değişikliklerini kapsar. Birlikte eklenen birden fazla konum tek işlem sayılır. Çıktı, vurgular ve indirme içeriği birlikte güncellenir.

### 5. Son kontrolü yapın ve indirin

Sağdaki **Son kontrol ve düzeltme** alanında paylaşılacak metni gözden geçirin ve gerekirse düzenleyin. Sonucu kopyalayın veya TXT olarak indirin. **İndirilen dosya, elle yaptığınız son düzeltmeleri içerir.**

Çıktıyı doğrudan düzenlediğinizde bu metni korumak için alan seçimleri, elle alan ekleme/kaldırma, kişi numaralandırma ve geri alma kontrolleri kilitlenir. **Elle düzeltmeleri sıfırla ve seçimlere dön**, doğrudan yazdığınız düzeltmeleri siler ve mevcut maskeleme seçimlerinden üretilen çıktıyı geri getirir.

Doğrudan metin düzenlemeleri soldaki vurguları değiştirmez ve 20 işlemlik geri alma geçmişine dahil değildir. Yeni analiz, elle eklenen alanları ve işlem geçmişini sıfırlar. **Metni ve sonucu temizle** düğmesi giriş metnini, sonucu ve yüklenen dosya seçimini temizler.

## Çalışma yöntemi

### Hibrit tespit

Kişi adı tespitinde `savasy/bert-base-turkish-ner-cased` modeli kullanılır. Bu sürümde modele ek eğitim (*fine-tuning*) uygulanmamıştır. Modelin yalnızca `PER`/`PERSON` çıktıları maskeleme kapsamına alınır; kişi tespitleri ayrıca bağlam kuralları ve metin içindeki isim tekrarlarıyla desteklenir.

Uzun metinler, modelin örtüşen token pencereleriyle işlenir. Hibrit analiz sırasında model çalışmazsa eksik bir sonuç sunmak yerine hata gösterilir.

### Seçim ve maskeleme

Tespitler başlangıç ve bitiş karakter konumlarıyla temsil edilir. Kullanıcının bilgi türü seçimi, çakışan aralıklar birleştirilmeden önce uygulanır. Çakışmalarda birleşen aralık maskelenir; etiket önceliği şöyledir:

```text
EMAIL > IBAN > TC > PHONE > PERSON
```

### Eşik ve koruyucu mod

Varsayılan kişi modeli eşik puanı **0,50**, şüpheli kimlik ve IBAN adaylarını maskeleme seçeneği **açıktır**. Eşik yalnızca model tahminlerine uygulanır; bağlam kurallarına uygulanmaz. Daha düşük eşikler yanlış tespitleri artırabilir. Model puanı, kalibre edilmiş bir olasılık veya güvenlik garantisi değildir.

Koruyucu mod, kontrol basamağı geçersiz ya da eksik yazılmış bazı kimlik ve IBAN adaylarının da biçim ve bağlam kuralları kapsamında maskelenmesini sağlar. Kontrol basamağının geçerli olması, gerçek bir kimliği, hesabı veya sahibini doğrulamaz.

## Proje yapısı

```text
MetinKalkan/
├── src/metinkalkan/            # Uygulama paketi (tüm kaynak kod burada)
│   ├── app.py                  # Streamlit arayüzü
│   ├── paths.py                # Proje köküne göre klasör yolları (models/, data/, reports/, logs/)
│   ├── detection/              # Tespit motoru
│   │   ├── detector.py         #   Kural tabanlı tespit, doğrulama, aralık birleştirme, maskeleme
│   │   ├── person_guard.py     #   Kişi adı bağlam kuralları ve ortak tespit akışı
│   │   └── ner_model.py        #   Yerel Türkçe NER modelini yükleme ve çıkarım
│   ├── documents/
│   │   └── document_import.py  # TXT/DOCX/PDF metnini bellekte okuma ve sınır kontrolleri
│   └── evaluation/
│       ├── veri_uret.py        # Tekrarlanabilir sentetik veri üretimi
│       └── degerlendir.py      # Tam konum + etiket eşleşmeli P/R/F1 değerlendirmesi
├── scripts/                    # Komut satırı giriş noktaları
│   ├── model_indir.py          # Model dosyalarını indirme ve yükleme kontrolü
│   ├── veri_uret.py            # -> metinkalkan.evaluation.veri_uret
│   └── degerlendir.py          # -> metinkalkan.evaluation.degerlendir
├── tests/                      # Birim, değerlendirme ve arayüz regresyon testleri
├── docs/KURULUM.md             # Ayrıntılı kurulum ve sorun giderme kılavuzu
├── data/                       # Sentetik veri (yerelde üretilir; depoda yoktur)
├── models/                     # İndirilen yerel model dosyaları (depoda yoktur)
├── reports/                    # Değerlendirme raporları (yerelde üretilir; depoda yoktur)
├── logs/                       # Sunucu günlükleri (depoda yoktur)
├── .streamlit/config.toml      # Yerel sunucu, 10 MB yükleme sınırı, telemetri ve tema ayarları
├── pyproject.toml              # Paket tanımı (isteğe bağlı: pip install -e .)
├── requirements.txt            # Python bağımlılıkları
└── baslat.bat                  # Windows için uygulama başlatıcısı
```

`data/`, `reports/`, `logs/` ve `models/` klasörleri `.gitignore` ile depo dışında tutulur. Temiz bir kopyada değerlendirmeden önce veri setini `scripts/veri_uret.py` ile üretin.

Betikler paketi kurmadan çalışır (`src/` klasörünü kendileri arama yoluna ekler). İsterseniz paketi geliştirme modunda kurabilirsiniz: `.\.venv\Scripts\python.exe -m pip install -e .`

## Veri ve değerlendirme

Başlangıç veri seti **sentetiktir**: 3.000 örneğin 2.100'ü eğitim (`train`), 450'si doğrulama (`dev`), 450'si test (`test`) bölümündedir. Şablon aileleri ve ad havuzları bölümler arasında ayrılmıştır.

Üreticinin 2. sürümü toplam 30 pozitif şablon, 24 tam ad ve 15 negatif şablon içerir. Telefon ve e-posta biçimleri çeşitlendirilir; TC/IBAN adayları rastgele üretilir ve kontrol basamakları doğru veya bozuk olabilir. İsim tekrarları, apostroflu ekler, numaralardan sonra gelen yıl/tutarlar ve sıradan kayıt numaraları da kapsanır. Her beş örnekten biri negatiftir. Mevcut veri dosyaları kendiliğinden güncellenmez.

Şablon tabanlı üretimde 3.000 satır, 3.000 bağımsız dilsel senaryo anlamına gelmez; yüksek sentetik veri skorları gerçek dünya başarısını göstermez. Veri hâlâ şablon tabanlı bir başlangıç değerlendirmesidir. Üretilen geçersiz TC/IBAN adayları da maskeleme hedefi olarak etiketlenir; `--strict` bu adayları bilerek reddedeceği için duyarlılık düşebilir. `checksum_valid` alanı bu ayrımı kaydeder; kontrol basamağı uygunluğu gerçek kimlik veya hesap varlığını doğrulamaz.

E-posta örnekleri `example.com` alanını kullanır. İsim ve telefon örneklerinin tesadüfen gerçek kişilerle örtüşmeyeceği garanti edilemez; örnekler iletişim veya sorgulama amacıyla kullanılmamalıdır.

### Veri üretimi ve değerlendirme komutları

Kurulum tamamlandıktan sonra proje klasöründe çalıştırın. NER ve hibrit değerlendirme için modelin indirilmiş olması gerekir.

```powershell
# Sentetik veri setini üretir (temiz kopyada ilk adım; mevcut dosyanın üzerine yazar).
.\.venv\Scripts\python.exe scripts\veri_uret.py --count 3000

# Her yaklaşım için ayrı değerlendirme raporu oluşturur.
.\.venv\Scripts\python.exe scripts\degerlendir.py --mode rules --output reports/rules.json
.\.venv\Scripts\python.exe scripts\degerlendir.py --mode ner --output reports/ner.json
.\.venv\Scripts\python.exe scripts\degerlendir.py --mode hybrid --output reports/hybrid.json

# Regresyon testlerini çalıştırır.
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Değerlendirme varsayılan olarak `test` bölümünü, `0.50` model eşiğini ve açık koruyucu modu kullanır. Farklı bir eşik için `--threshold 0.70`, koruyucu modu kapatmak için `--strict`, doğrulama bölümü için `--split dev` ekleyin.

### Tekrarlanabilirlik ve veri sürümleri

Eski veri ve raporları koruyarak yeni sürümü ayrı dosyalarla denemek için:

```powershell
.\.venv\Scripts\python.exe scripts\veri_uret.py --count 3000 --seed 42 --output data/sentetik_v2.jsonl
.\.venv\Scripts\python.exe scripts\degerlendir.py --data data/sentetik_v2.jsonl --mode rules --output reports/rules_v2.json
```

Aynı `--seed` ve üretici sürümü aynı örnekleri verir. Yeni kayıtlarda `dataset_version`, `seed`, etiket metni ve `checksum_valid` bilgileri bulunur. Değerlendirme raporları `dataset_versions` ve veri dosyasının SHA-256 özetini (`data_sha256`) içerir. Eski, sürümsüz kayıtlar `legacy` olarak belirtilir. Farklı veri dosyalarının skorları doğrudan bir model iyileşmesi olarak yorumlanmamalıdır.

### Yerel model entegrasyon testleri

Gerçek model testleri normal test çalıştırmasında atlanır. Yerel model indirildikten sonra Windows PowerShell'de aşağıdaki komutlarla etkinleştirilebilir. Bu testler uzun metnin iki ucundaki kişi tahminlerini ve modelin isimle birlikte seçtiği “tekrar” zarfının korunmasını kontrol eder:

```powershell
$env:METINKALKAN_TEST_NER = '1'
try {
    .\.venv\Scripts\python.exe -B -m unittest discover -s tests -t . -v
} finally {
    Remove-Item Env:METINKALKAN_TEST_NER
}
```

Bu testler modeli yerel dosyalardan yükler; eksik modelde test başarısız olur. Birkaç örneğin geçmesi genel model doğruluğunu göstermez.

### Hata örneklerinin incelenmesi

Raporun `error_samples` alanında kaçırılan (`missed`) ve beklenmedik (`unexpected`) tespitler örnek kimliği, konum ve etiketleriyle listelenir. `in_scope`, ilgili sınıfın seçilen mod tarafından aranıp aranmadığını belirtir; örneğin kural modunda PERSON kapsam dışıdır. Konum veya sınıfı yanlış bir tahmin hem kaçırılan hem beklenmedik alan olarak görünebilir. Bu kayıtlar yalnızca altın etiketler doğruysa gerçek model hatası olarak yorumlanabilir.

Varsayılan olarak ilk 50 hatalı örnek gösterilir; `--error-limit 100` sınırı değiştirir, `--error-limit 0` örnek listesini kapatır. `error_samples_total` tüm hatalı örneklerin sayısını, `error_samples_truncated` listenin kısaltılıp kısaltılmadığını gösterir. Özgün metin varsayılan olarak rapora eklenmez. Etiketli değerlendirme verisinin metnini de görmek için `--include-error-text` kullanın; bu seçenek özgün metni rapor dosyasına ve terminal çıktısına dahil eder:

```powershell
.\.venv\Scripts\python.exe scripts\degerlendir.py --data data/sentetik_v2.jsonl --split dev --mode hybrid --error-limit 100 --include-error-text --output reports/hybrid_v2_dev.json
```

### Metriklerin yorumlanması

- Doğru tespit için **başlangıç konumu, bitiş konumu ve sınıfın tamamı** eşleşmelidir; kısmi aralık eşleşmeleri doğru kabul edilmez.
- Kesinlik (*precision*), duyarlılık (*recall*) ve F1; sınıf bazında ve mikro ortalama olarak hesaplanır.
- `micro` tüm sınıfları kapsar; `micro_in_scope` yalnızca seçilen modun aradığı sınıfları (`evaluated_scope`) toplar. Örneğin kural modunda kapsam dışı PERSON etiketleri `micro` duyarlılığını düşürür, `micro_in_scope` değerini etkilemez. Modları karşılaştırırken `micro_in_scope` kullanın.
- Yalnızca NER değerlendirmesi kişi sınıfını hedefler. Diğer sınıflardaki sıfır skorlar bu kapsam farkıyla birlikte yorumlanmalıdır.
- Destek sayısı sıfır olan sınıflarda metrik değeri `0` gösterilir.
- Kural tabanlı tespitler için model puanı veya yapay bir “%100 güven” değeri üretilmez.

Akademik değerlendirme; daha çeşitli şablonlar, yazım hataları, Türkçe ekler, geçerli/geçersiz kontrol basamakları, yanıltıcı sayı dizileri ve bağımsız olarak elle etiketlenmiş kurmaca metinlerle genişletilmelidir. Eşik doğrulama bölümünde seçilmeli; test bölümü eşik ayarlamak için kullanılmamalıdır. Ek eğitim yapılacaksa yalnızca eğitim bölümü kullanılmalıdır.

## Gizlilik ve yerel çalışma

Uygulama, analiz edilen kullanıcı metnini diske, veritabanına veya uygulama günlüklerine kaydetmez; metin oturum belleğinde işlenir. Çıktı indirme işlemi kullanıcının seçimiyle gerçekleşir. Bu açıklama etkileşimli uygulama içindir; komut satırı değerlendirmesi rapor dosyaları üretir ve `--include-error-text` seçildiğinde değerlendirme metinlerini de rapora ve terminal çıktısına ekler.

Model dosyaları ayrı bir indirme adımıyla alınır; `scripts/model_indir.py`, `src/metinkalkan/detection/ner_model.py` içindeki `MODEL_REVISION` ile sabitlenmiş depo sürümünü indirir. Çıkarım sırasında `local_files_only` kullanılır ve haricî metin API'si çağrılmaz. Streamlit kullanım telemetrisi kapalıdır; sunucu `127.0.0.1` adresine bağlanacak şekilde yapılandırılmıştır.

Bu yerel çalışma açıklaması, uygulamanın kullanıcının kendi bilgisayarında çalıştırıldığı kurulum için geçerlidir. Paylaşımlı bir sunucuya taşındığında metin o sunucuda işlenir. Temizleme işlemi ilgili oturum verilerini kaldırır; fiziksel belleğin sıfırlanmasını garanti etmez.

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
