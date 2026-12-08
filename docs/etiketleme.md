# Etiketleme kılavuzu

Bu kılavuz, MetinKalkan değerlendirme verisinin elle etiketlenmesi için ortak kuralları tanımlar. Amaç, iki farklı kişinin aynı metni aynı biçimde etiketlemesidir. Kural belirsiz kalan bir örnekle karşılaşırsanız örneği `notes` alanına yazın ve bu kılavuzu güncelleyin.

## Genel ilkeler

- **Altın etiketler sistemden bağımsızdır.** Sistemin ön etiketi kullanılsa bile her aralık elle kontrol edilir. Sistemin hiç işaretlemediği yerler ayrıca taranır.
- **Gerçek kişisel bilgi depoya girmez.** Gerçek metinlerdeki değerler aynı biçimde sahte değerlerle değiştirilir (boşluklar, tireler, büyük/küçük harf ve ekler korunur).
- **Aralıklar `[start, end)` karakter konumudur** ve `text[start:end]` tam olarak etiketlenen değeri vermelidir.
- **Etiket, ne maskelenmeli sorusuna göre konur.** Bir bilgi kişiyi tanımlamaya yarıyorsa etiketlenir.

## Sınıflar

### PERSON (ad soyad)

- Gerçek bir kişinin adı, soyadı veya ikisi birlikte etiketlenir. Tek ad da (`Ahmet`) etiketlenir.
- Büyük/küçük harf fark etmez: `ahmet yılmaz`, `AHMET YILMAZ` ve `Ahmet Yılmaz` aynı şekilde etiketlenir.
- **Unvan ve hitap dahil edilmez:** `Sayın [Ahmet Yılmaz]`, `Dr. [Ayşe Kara]`, `[Mehmet] Bey`, `[Fatma] Hanım`.
- **Kesme işaretli ek dahil edilmez:** `[Ahmet Yılmaz]'ın`.
- **Kesme işaretsiz ek dahil edilir** (tüm sözcük etiketlenir): `[Ahmetin] dosyası`. Ekin nerede başladığı belirsiz olduğundan sözcüğün tamamı maskelenmelidir.
- Ad ile soyad arasındaki tek boşluk aralığa dahildir; virgül, nokta ve tırnak dahil değildir.
- Yabancı adlar da etiketlenir.
- **Kurum, yer, cadde ve okul adlarının içindeki kişi adları etiketlenmez:** `Ahmet Yılmaz Ortaokulu`, `Atatürk Bulvarı`. *(Açık karar: bu adların da maskelenmesi istenirse kural değişir ve zorluk setindeki `kurum_ici_ad` örnekleri yeniden etiketlenir.)*
- Ad olarak da kullanılan sıradan sözcükler yalnızca kişiyi gösterdiğinde etiketlenir: `[Deniz] yarın izinli` etiketlenir, `Deniz bugün dalgalı` etiketlenmez.
- Kullanıcı adı veya e-posta içindeki ad parçaları ayrıca PERSON olarak etiketlenmez; e-posta aralığı onları zaten kapsar.

### PHONE (telefon)

- Türkiye telefon numaraları; ülke kodu (`+90`, `0090`), baştaki `0` ve parantezler aralığa dahildir: `[+90 (532) 123-45-67]`.
- `tel:`, `cep`, `numaram` gibi etiket sözcükleri dahil değildir.
- Telefon biçiminde olup başka bir şeyi gösteren numaralar (müşteri no, poliçe no, sipariş no, barkod) etiketlenmez.
- Kısmen gizlenmiş numaralar (`0532 *** ** 67`) etiketlenir.

### EMAIL (e-posta)

- Adresin tamamı etiketlenir, sondaki nokta dahil değildir.
- `[at]`, `(at)`, `[dot]` gibi gizlenmiş yazımlar da adresin parçasıdır.

### TC (T.C. kimlik numarası)

- 11 haneli kimlik numarası, gruplu yazılmışsa boşluklarla birlikte etiketlenir.
- Kontrol basamağı tutmasa bile kimlik bağlamında yazılmışsa etiketlenir (kullanıcı hatalı yazmış olabilir).
- Kimlik bağlamı olmayan, başka bir numara olduğu açık olan 11 haneli sayılar etiketlenmez.

### IBAN

- `TR` ile başlayan IBAN, boşluklarla birlikte bütün olarak etiketlenir. Sonrasındaki tutar (`1500 TL`) dahil değildir.

## Kayıt biçimi

Her satır bir JSON nesnesidir:

```json
{"id": "gercek-0001", "split": "dev", "genre": "eposta", "phenomenon": "unvan_hitap",
 "text": "Sayın Ahmet Yılmaz, ...", "entities": [{"start": 6, "end": 18, "label": "PERSON", "text": "Ahmet Yılmaz"}],
 "synthetic": false, "annotator": "A", "notes": ""}
```

- `genre`: `dilekce`, `eposta`, `mesaj`, `form`, `ocr`, `haber` değerlerinden biri.
- `phenomenon`: isteğe bağlı; örneğin hedeflediği zorluk (`kucuk_harf`, `tek_ad`, `unvan_hitap`, ...).
- `split`: geliştirme sırasında yalnızca `dev` kullanılır; `test` örnekleri dondurulur ve yalnızca sürüm öncesi ölçülür.

## Uyum kontrolü

- Örneklerin %15–20'si ikinci bir kişi tarafından, birinci kişinin etiketlerini görmeden etiketlenir.
- İki etiket kümesi `metinkalkan-evaluate` ile karşılaştırılabilir: bir kişinin etiketleri altın veri, diğerininki tahmin gibi düşünülür. Tam eşleşme F1 değeri 0.90'ın altındaysa önce bu kılavuz netleştirilir.
- Anlaşmazlıklar tartışılarak tek etikete indirilir ve karar bu kılavuza örnek olarak eklenir.

## Zorluk seti (`data/zorluk_v1.jsonl`)

Elle yazılmış cümlelerden oluşan, her biri belirli bir zayıflığı hedefleyen 309 örnek. Tüm değerler kurmacadır ve `split` değeri `dev`'dir. Gerçek dünya başarısını göstermez; hangi olguda sistemin zorlandığını gösterir. Örnek komut:

```powershell
metinkalkan-evaluate --data data/zorluk_v1.jsonl --split dev --mode hybrid --output reports/zorluk_hybrid.json
```

Raporun `by_group.phenomenon` bölümü her olgu için ayrı skor verir.
