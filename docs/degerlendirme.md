# Veri ve değerlendirme

Başlangıç veri seti **sentetiktir**: 3.000 örneğin 2.100'ü eğitim (`train`), 450'si doğrulama (`dev`), 450'si test (`test`) bölümündedir. Şablon aileleri ve ad havuzları bölümler arasında ayrılmıştır.

Üreticinin 2. sürümü toplam 30 pozitif şablon, 24 tam ad ve 15 negatif şablon içerir. Telefon ve e-posta biçimleri çeşitlendirilir; TC/IBAN adayları rastgele üretilir ve kontrol basamakları doğru veya bozuk olabilir. İsim tekrarları, apostroflu ekler, numaralardan sonra gelen yıl/tutarlar ve sıradan kayıt numaraları da kapsanır. Her beş örnekten biri negatiftir. Mevcut veri dosyaları kendiliğinden güncellenmez.

Şablon tabanlı üretimde 3.000 satır, 3.000 bağımsız dilsel senaryo anlamına gelmez; yüksek sentetik veri skorları gerçek dünya başarısını göstermez. Veri hâlâ şablon tabanlı bir başlangıç değerlendirmesidir. Üretilen geçersiz TC/IBAN adayları da maskeleme hedefi olarak etiketlenir; `--strict` bu adayları bilerek reddedeceği için duyarlılık düşebilir. `checksum_valid` alanı bu ayrımı kaydeder; kontrol basamağı uygunluğu gerçek kimlik veya hesap varlığını doğrulamaz.

E-posta örnekleri `example.com` alanını kullanır. İsim ve telefon örneklerinin tesadüfen gerçek kişilerle örtüşmeyeceği garanti edilemez; örnekler iletişim veya sorgulama amacıyla kullanılmamalıdır.

## Veri üretimi ve değerlendirme komutları

Kurulum tamamlandıktan ve sanal ortam etkinleştirildikten sonra (`.\.venv\Scripts\Activate.ps1`) proje klasöründe çalıştırın. NER ve hibrit değerlendirme için modelin indirilmiş olması gerekir.

```powershell
# Sentetik veri setini üretir (temiz kopyada ilk adım; mevcut dosyanın üzerine yazar).
metinkalkan-generate-data --count 3000

# Her yaklaşım için ayrı değerlendirme raporu oluşturur.
metinkalkan-evaluate --mode rules --output reports/rules.json
metinkalkan-evaluate --mode ner --output reports/ner.json
metinkalkan-evaluate --mode hybrid --output reports/hybrid.json

# Regresyon testlerini çalıştırır.
pytest
```

Değerlendirme varsayılan olarak `test` bölümünü, `0.50` model eşiğini ve açık koruyucu modu kullanır. Farklı bir eşik için `--threshold 0.70`, koruyucu modu kapatmak için `--strict`, doğrulama bölümü için `--split dev` ekleyin.

## Tekrarlanabilirlik ve veri sürümleri

Eski veri ve raporları koruyarak yeni sürümü ayrı dosyalarla denemek için:

```powershell
metinkalkan-generate-data --count 3000 --seed 42 --output data/sentetik_v2.jsonl
metinkalkan-evaluate --data data/sentetik_v2.jsonl --mode rules --output reports/rules_v2.json
```

Aynı `--seed` ve üretici sürümü aynı örnekleri verir. Yeni kayıtlarda `dataset_version`, `seed`, etiket metni ve `checksum_valid` bilgileri bulunur. Değerlendirme raporları `dataset_versions` ve veri dosyasının SHA-256 özetini (`data_sha256`) içerir. Eski, sürümsüz kayıtlar `legacy` olarak belirtilir. Farklı veri dosyalarının skorları doğrudan bir model iyileşmesi olarak yorumlanmamalıdır.

## Yerel model entegrasyon testleri

Gerçek model testleri normal test çalıştırmasında atlanır. Yerel model indirildikten sonra Windows PowerShell'de aşağıdaki komutlarla etkinleştirilebilir. Bu testler uzun metnin iki ucundaki kişi tahminlerini ve modelin isimle birlikte seçtiği “tekrar” zarfının korunmasını kontrol eder:

```powershell
$env:METINKALKAN_TEST_NER = '1'
try {
    pytest tests/integration -v
} finally {
    Remove-Item Env:METINKALKAN_TEST_NER
}
```

Bu testler modeli yerel dosyalardan yükler; eksik modelde test başarısız olur. Birkaç örneğin geçmesi genel model doğruluğunu göstermez.

## Hata örneklerinin incelenmesi

Raporun `error_samples` alanında kaçırılan (`missed`) ve beklenmedik (`unexpected`) tespitler örnek kimliği, konum ve etiketleriyle listelenir. `in_scope`, ilgili sınıfın seçilen mod tarafından aranıp aranmadığını belirtir; örneğin kural modunda PERSON kapsam dışıdır. Konum veya sınıfı yanlış bir tahmin hem kaçırılan hem beklenmedik alan olarak görünebilir. Bu kayıtlar yalnızca altın etiketler doğruysa gerçek model hatası olarak yorumlanabilir.

Varsayılan olarak ilk 50 hatalı örnek gösterilir; `--error-limit 100` sınırı değiştirir, `--error-limit 0` örnek listesini kapatır. `error_samples_total` tüm hatalı örneklerin sayısını, `error_samples_truncated` listenin kısaltılıp kısaltılmadığını gösterir. Özgün metin varsayılan olarak rapora eklenmez. Etiketli değerlendirme verisinin metnini de görmek için `--include-error-text` kullanın; bu seçenek özgün metni rapor dosyasına ve terminal çıktısına dahil eder:

```powershell
metinkalkan-evaluate --data data/sentetik_v2.jsonl --split dev --mode hybrid --error-limit 100 --include-error-text --output reports/hybrid_v2_dev.json
```

## Metriklerin yorumlanması

- Doğru tespit için **başlangıç konumu, bitiş konumu ve sınıfın tamamı** eşleşmelidir; kısmi aralık eşleşmeleri doğru kabul edilmez.
- Kesinlik (*precision*), duyarlılık (*recall*) ve F1; sınıf bazında ve mikro ortalama olarak hesaplanır.
- `micro` tüm sınıfları kapsar; `micro_in_scope` yalnızca seçilen modun aradığı sınıfları (`evaluated_scope`) toplar. Örneğin kural modunda kapsam dışı PERSON etiketleri `micro` duyarlılığını düşürür, `micro_in_scope` değerini etkilemez. Modları karşılaştırırken `micro_in_scope` kullanın.
- Yalnızca NER değerlendirmesi kişi sınıfını hedefler. Diğer sınıflardaki sıfır skorlar bu kapsam farkıyla birlikte yorumlanmalıdır.
- Destek sayısı sıfır olan sınıflarda metrik değeri `0` gösterilir.
- Kural tabanlı tespitler için model puanı veya yapay bir “%100 güven” değeri üretilmez.

### Mahremiyet metrikleri

Tam aralık eşleşmesi, kişisel bilginin ne kadarının açıkta kaldığını göstermez. Örneğin "Ahmet Yılmaz" yerine yalnızca "Ahmet" maskelenirse tam eşleşmede hem kaçırma hem yanlış tespit sayılır, ama asıl sorun "Yılmaz"ın açıkta kalmasıdır. Rapordaki ek alanlar:

- `privacy.leak_rate`: Kapsamdaki kişisel bilgi karakterlerinden maskelenmeden kalanların oranı (boşluklar sayılmaz, maske etiketi önemsenmez). **Ana mahremiyet ölçütüdür; düşük olan iyidir.**
- `privacy.over_mask_rate`: Kişisel bilgi olmayan karakterlerden gereksiz maskelenenlerin oranı. Metnin okunabilirliğini gösterir.
- `privacy.docs_with_leak_rate`: Kişisel bilgi içeren örneklerden en az bir karakteri sızanların oranı.
- `partial_in_scope`: Aynı sınıfta çakışan aralıkları doğru sayan kısmi eşleşme. Tam eşleşmeyle arasındaki fark sınır kaymalarından gelir.
- `by_group`: Veride `phenomenon` (olgu) veya `genre` (metin türü) alanı varsa her grup için ayrı özet.
- `bootstrap_95`: Örnekler yeniden örneklenerek hesaplanan %95 güven aralığı (`micro_in_scope` F1 ve sızıntı oranı). İki sürümün aralıkları büyük ölçüde örtüşüyorsa fark anlamlı olmayabilir. `--bootstrap 0` kapatır.

### Zorluk seti

`data/zorluk_v1.jsonl`, belirli zayıflıkları hedefleyen 309 elle yazılmış kurmaca örnek içerir (19 olgu: küçük harf, tamamı büyük harf, tek ad, unvan/hitap, ad olan sıradan sözcükler, kayıt numaraları vb.). Tüm örnekler `dev` bölümündedir. Etiketleme kuralları: [etiketleme.md](etiketleme.md).

```powershell
metinkalkan-evaluate --data data/zorluk_v1.jsonl --split dev --mode rules --output reports/zorluk_rules.json
metinkalkan-evaluate --data data/zorluk_v1.jsonl --split dev --mode ner --output reports/zorluk_ner.json
metinkalkan-evaluate --data data/zorluk_v1.jsonl --split dev --mode hybrid --output reports/zorluk_hybrid.json
```

Akademik değerlendirme; daha çeşitli şablonlar, yazım hataları, Türkçe ekler, geçerli/geçersiz kontrol basamakları, yanıltıcı sayı dizileri ve bağımsız olarak elle etiketlenmiş kurmaca metinlerle genişletilmelidir. Eşik doğrulama bölümünde seçilmeli; test bölümü eşik ayarlamak için kullanılmamalıdır. Ek eğitim yapılacaksa yalnızca eğitim bölümü kullanılmalıdır.
