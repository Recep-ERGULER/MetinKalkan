# MetinKalkan v0.1

**Türkçe Metinlerde Hibrit Doğal Dil İşleme Yöntemleriyle Kişisel Bilgi Tespiti ve Maskeleme**

Yerel bilgisayarda çalıştırılan ders projesi başlangıcı. Kurulum için **KURULUM.md** dosyasını okuyun.

## Bu sürüm ne yapıyor?

- Türkçe kişi adı modeli ve regex kurallarını birleştirir.
- Ad soyad, Türkiye telefon biçimleri, e-posta, T.C. kimlik adayları ve TR IBAN tespit eder.
- Başlangıç/bitiş karakter konumlarını kullanarak yalnızca tespit edilen aralıkları değiştirir.
- Çakışan tespitlerin birleşimini maskeler; öncelik EMAIL > IBAN > TC > PHONE > PERSON.
- Kullanıcı seçimini tespit birleşiminden önce uygular.
- Tespitleri metin üzerinde gösterir; maskelenmiş TXT indirmeyi sağlar.
- Uzun metinlerde modelin örtüşen token pencerelerini kullanır. Arayüz sınırı 20.000 karakterdir.
- Eşik, türler veya metin değişirse eski sonucu kaldırır.
- Hibrit modda kişi modeli çalışmazsa eksik sonuç üretmek yerine hata gösterir.

## Dosyalar

| Dosya | Amaç |
|---|---|
| app.py | Streamlit arayüzü |
| detector.py | Regex, doğrulama, model çıktısı dönüştürme, örtüşme çözümü ve maskeleme |
| ner_model.py | Yerel Türkçe NER yükleme ve uzun metin çıkarımı |
| model_indir.py | Modeli bir defa indirme |
| veri_uret.py | Tekrarlanabilir sentetik başlangıç örnekleri |
| degerlendir.py | Entity düzeyinde tam konum ve etiket eşleşmesi metrikleri |
| data/sentetik_baslangic.jsonl | 3.000 sentetik örnek; 2.100 eğitim / 450 doğrulama / 450 test |
| tests/ | Motor ve arayüz regresyon kontrolleri |
| reports/ | Bu hazırlık sırasında gerçekten çalıştırılan kontrol sonuçları |

## Yöntem ve kapsam

NER modeli: `savasy/bert-base-turkish-ner-cased`. Hazır model kullanılıyor; bu projede henüz fine-tuning yapılmadı. Sadece PER/PERSON çıktıları maskeleme kapsamındadır. ORG/LOC kişisel bilgi kabul edilerek otomatik maskelenmez.

Kural kontrol basamağının tutması gerçek kimlik veya hesap sahibini doğrulamaz. Kontrol basamağı tutan rastgele bir 11 haneli sipariş numarası da TC adayı sayılabilir. Koruyucu modda, kontrol basamağı tutmayan 11 haneli değer ancak açık TC/kimlik bağlamıyla; biçimi uygun geçersiz TR IBAN ise doğrudan maskelenir. Serbest yazımlı telefonlar, yazıyla yazılmış sayılar, tüm uluslararası e-posta biçimleri desteklenmez. Adres maskelemesi ve OCR yoktur.

NER eşiği bir güvenlik garantisi veya kalibre edilmiş olasılık değildir. Çok düşük eşik yanlış tespitleri artırabilir. Apostroflu Türkçe kişi eki modelin span'ine girerse ayrılır; tüm Türkçe ek durumları çözülmüş değildir. Bağlam kişiyi belli edebilir: maskeleme tam anonimleştirme değildir.

## Veri ve değerlendirme

Veri seti **sentetiktir** ve şablonları özellikle basittir. Aynı kimlik/IBAN örneklerinin tekrarları, küçük ad havuzları ve tekrar eden negatif örnekler içerir. 3.000 satır 3.000 bağımsız dilsel senaryo anlamına gelmez. Şablon aileleri ve ad havuzları bölümler arasında ayrılmıştır; buna rağmen yüksek skorlar gerçek dünya performansını göstermez. Bu veri yalnızca başlangıç ve işlem hattı kontrolüdür. Telefon/isim örneklerinin tesadüfen gerçek kişilere denk gelmeyeceği garanti edilemez; hiçbir örnek iletişim veya sorgulama için kullanılmaz. E-postalar example.com alanındadır.

Gerçek akademik değerlendirme için daha çeşitli şablonlar, yazım hataları, ekler, geçerli/geçersiz kontrol basamakları, yanıltıcı sayı dizileri ve bağımsız elle etiketlenmiş kurmaca metinler eklenmeli. Test setiyle eşik ayarlanmaz; eşik doğrulama setinde seçilir. Fine-tuning yapılacaksa yalnızca train bölümü kullanılır.

```powershell
.\.venv\Scripts\python.exe veri_uret.py --count 3000
.\.venv\Scripts\python.exe degerlendir.py --mode rules --output reports/rules.json
.\.venv\Scripts\python.exe degerlendir.py --mode ner --output reports/ner.json
.\.venv\Scripts\python.exe degerlendir.py --mode hybrid --output reports/hybrid.json
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Ölçüm tam karakter aralığı + sınıf eşleşmesine dayanır. Kısmi span eşleşmeleri doğru kabul edilmez. Precision, Recall, F1 hem sınıf bazında hem micro olarak hesaplanır. Sadece NER modu yalnızca kişi sınıfını hedefler; diğer sınıflardaki sıfır skorlar kapsam farkıdır. Destek sayısı sıfırsa metrikte 0 gösterilir. Kuralların score değeri yoktur; yapay bir “%100 güven” puanı üretilmez.

## Gizlilik tasarımı

Kullanıcı metni diske, veritabanına veya loga yazılmaz; yalnızca oturum belleğinde tutulur. Sadece kullanıcı isterse maskelenmiş metin indirilir. Model dosyaları açık bir indirme adımıyla alınır; uygulama model çıkarımında local_files_only kullanır ve haricî metin API'si çağırmaz. Streamlit kullanım telemetrisi kapalıdır. Paylaşımlı sunucuya taşınırsa metin sunucuya gideceğinden “yalnızca kendi bilgisayarında” ifadesi geçerli olmaz; bu paket localhost kullanımına ayarlanmıştır. Temizle düğmesi oturum verisini kaldırır; fiziksel bellek sıfırlama garantisi vermez.

## Akademik kaynaklar / üçüncü taraflar

- Model ve model sahibinin atıf bilgileri: https://huggingface.co/savasy/bert-base-turkish-ner-cased
- BERTurk taban modeli: https://huggingface.co/dbmdz/bert-base-turkish-cased
- Transformers token classification: https://huggingface.co/docs/transformers/main_classes/pipelines
- Streamlit: https://docs.streamlit.io/

Ai4Privacy veri seti ve Presidio bu ilk sürümde kullanılmadı. Hazır model kendi model kartı/koşullarına tabidir; model ağırlıkları bu ZIP'te yeniden dağıtılmıyor. Bu proje resmî kimlik doğrulama veya kurumsal veri güvenliği sertifikası sunmaz.
