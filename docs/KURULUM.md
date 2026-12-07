# MetinKalkan — Kurulum ve İlk Kullanım

Bu kılavuz, MetinKalkan'ı yerel bilgisayarınızda kurmak, başlatmak ve ilk analizinizi gerçekleştirmek için gereken adımları açıklar. Uygulama Python ve Streamlit ile çalışır.

Projenin özellikleri, çalışma yöntemi ve sınırlamaları için [README dosyasına](../README.md) bakın.

## Gereksinimler

| Gereksinim | Açıklama |
| --- | --- |
| Python | Mevcut Windows geliştirme ortamı Python 3.13.15 (64 bit) kullanır; komutlar Python 3.13 içindir. |
| Terminal | Windows için PowerShell veya Komut İstemi (CMD). |
| İnternet bağlantısı | Python bağımlılıklarının kurulması ve kişi adı modelinin ilk indirilmesi için gereklidir. |
| Disk alanı | Sanal ortam, PyTorch bağımlılıkları ve model dosyaları için yeterli boş alan bulunmalıdır. Model ağırlıkları yüzlerce MB olabilir. |
| İşlemci | Model CPU üzerinde çalışır; GPU zorunlu değildir. |

Bağımlılıklar ve model hazırlandıktan sonra metin analizi yerel dosyalarla gerçekleştirilir; kullanıcı metni haricî bir metin API'sine gönderilmez.

## Windows kurulumu

### 1. Proje klasörünü hazırlayın

Projeyi ZIP olarak aldıysanız dosyaya sağ tıklayıp **Tümünü ayıkla** seçeneğiyle çıkarın. İçindeki `MetinKalkan` klasörünü açın.

VS Code kullanıyorsanız bu klasörü **Dosya → Klasör Aç** üzerinden seçin, ardından **Terminal → Yeni Terminal** ile bir terminal başlatın. VS Code kullanılması zorunlu değildir.

**Bu kılavuzdaki tüm komutları, `requirements.txt` dosyasının bulunduğu proje kök klasöründe (`MetinKalkan`) çalıştırın.**

### 2. Python sürümünü kontrol edin

```powershell
py -3.13 --version
```

Komutun `Python 3.13.x` biçiminde bir sürüm göstermesi beklenir. Komut bulunamıyorsa Python 3.13'ün ve Windows Python başlatıcısının kurulu olduğunu kontrol edin. Python kurulumunda **Add Python to PATH** seçeneğini etkinleştirin ve terminali yeniden açın.

Python başlatıcısı (`py`) yoksa `python --version` ile sürümü doğrulayın. Python 3.13 kullanıldığından emin olduktan sonra aşağıdaki sanal ortam oluşturma komutunda `py -3.13` yerine `python` kullanabilirsiniz.

Mevcut bir sanal ortamınız varsa kullandığı sürümü `.\.venv\Scripts\python.exe --version` komutuyla kontrol edin. Çalışan Python 3.13.15 ortamını, belgelerde daha önce 3.11 önerildiği için yeniden oluşturmanız gerekmez.

### 3. Sanal ortamı oluşturun ve bağımlılıkları kurun

Komutları sırayla çalıştırın; her adımın tamamlanmasını bekleyin:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Bu işlem, projeye özel `.venv` klasörünü oluşturur ve `requirements.txt` içindeki bağımlılıkları yükler. Özellikle PyTorch kurulumu, bağlantı hızına bağlı olarak zaman alabilir.

Komutlar doğrudan sanal ortamın Python yorumlayıcısını kullanır. Bu nedenle ortamı ayrıca etkinleştirmeniz veya PowerShell betik çalıştırma izinlerini değiştirmeniz gerekmez.

### 4. Kişi adı modelini indirin

**Hibrit** modda kişi adlarını tespit etmek için aşağıdaki komutu çalıştırın:

```powershell
.\.venv\Scripts\python.exe scripts\model_indir.py
```

Model, `models/turkish-ner` klasörüne indirilir. İndirilen sürüm `src/metinkalkan/detection/ner_model.py` içindeki `MODEL_REVISION` ile sabitlenmiştir; böylece her kurulumda aynı ağırlıklar alınır. İndirme başarısız olursa betik hata türünü ve mesajını da yazdırır. Betik, indirmenin ardından modeli yükler ve kurmaca bir metinle çıkarım kontrolü yapar. Terminalde **Model hazır** mesajının görünmesi, bu kontrolün tamamlandığını gösterir; örnek tespit sayısı doğruluk ölçüsü değildir.

Model ağırlıkları dağıtım paketine dahil değildir. Bu adım internet bağlantısı gerektirir ve kullanıcı metni göndermez. Başarılı indirme sonrasında her açılışta tekrarlanması gerekmez.

Yalnızca kural motorunu kullanacaksanız bu adımı atlayabilirsiniz; ayrıntılar için aşağıdaki **Model indirmeden kullanım** bölümüne bakın.

### 5. Uygulamayı başlatın

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/metinkalkan/app.py
```

Tarayıcı otomatik açılmazsa [localhost:8501](http://localhost:8501) adresini ziyaret edin. Farklı bir port kullanıyorsanız terminalde gösterilen yerel adresi açın.

Uygulama çalışırken terminali açık bırakın. Uygulamayı durdurmak için terminalde **Ctrl+C** tuşlarına basın. Tarayıcı sekmesini kapatmak tek başına sunucuyu durdurmaz.

## İlk kullanım

1. **Kurmaca örneği yükle** düğmesine basın.
2. **Hibrit** modunu ve beş bilgi türünü seçili bırakın.
3. **Şüpheli kimlik ve IBAN adaylarını da maskele** seçeneğini açık bırakın. Varsayılan kişi adı modeli eşik puanı **0,50**'dir.
4. **Bilgileri tespit et ve maskele** düğmesiyle analizi başlatın.
5. Soldaki otomatik vurguları inceleyin; sağdaki **Son kontrol ve düzeltme** alanında paylaşılacak metni gözden geçirin ve gerekirse düzenleyin.
6. Sonucu kopyalayın veya **Maskelenmiş metni TXT olarak indir** düğmesini kullanın. İndirilen dosya, elle yaptığınız düzeltmeleri de içerir.

Kurmaca örnekteki kimlik ve IBAN alanları bilerek eksik yazılmıştır. Koruyucu seçenek, bu tür şüpheli adayların da kurallar kapsamında değerlendirilmesini sağlar. Model ve bağlam kuralları hata yapabilir; paylaşmadan önce sonucu kontrol edin.

### TXT, DOCX veya PDF dosyasından metin yükleme

**TXT, DOCX veya PDF dosyasından metin yükle** bölümünde bir belge seçin ve **Dosyadaki metni aktar** düğmesine basın. Karakter kodlaması seçimi yalnızca TXT dosyaları içindir. DOCX ve PDF okuyucuları `requirements.txt` içindeki `python-docx` ve `pypdf` paketlerini kullanır; güncelleme sonrası bağımlılıkları yeniden kurun.

| Seçenek | Kullanım |
| --- | --- |
| UTF-8 | UTF-8 veya UTF-8 BOM ile kaydedilmiş dosyalar için önerilen seçenek. |
| Windows Türkçe | `cp1254` kodlamasıyla kaydedilmiş eski Türkçe metin dosyaları. |
| UTF-16 | UTF-16 kodlamasıyla kaydedilmiş dosyalar. |

TXT sınırı **2 MB**, DOCX/PDF sınırı **10 MB**, metin sınırı **20.000 karakter**'dir. 10 MB'tan büyük dosyaları yükleme ekranı doğrudan reddeder (`.streamlit/config.toml` içindeki `maxUploadSize`). PDF en fazla 100 sayfa olabilir. Sınırı aşan metin kesilmez; aktarım reddedilir. Dosyadan aktarılan metin, giriş alanındaki mevcut metnin yerini alır. Aktarım tamamlandıktan sonra analizi ayrıca başlatın. DOCX/PDF biçimi korunmaz; çıktı TXT olur. Şifreli veya metinsiz sayfa içeren PDF'ler aktarılmaz; OCR desteği yoktur. Word metin kutuları ve dipnotları desteklenmez. Görsel yazıları, Word yorumları ve PDF açıklamaları aktarılmaz; aktarılan metni kontrol edin.

## Sonraki açılışlar

İlk kurulum tamamlandıktan sonra sanal ortamı yeniden oluşturmanız, bağımlılıkları yeniden kurmanız veya modeli tekrar indirmeniz gerekmez.

Windows'ta `MetinKalkan` klasöründeki `baslat.bat` dosyasına çift tıklayın veya proje klasöründe şu komutu çalıştırın:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/metinkalkan/app.py
```

`baslat.bat`, mevcut `.venv` ortamını kullanır; kurulumu kendisi gerçekleştirmez.

## Model indirmeden kullanım

Yalnızca kural tabanlı analizi denemek için sanal ortam ve bağımlılık kurulumunu tamamlayın, model indirme adımını atlayın ve uygulamayı başlatın. Arayüzde **Yalnızca kurallar** modunu seçin.

Bu mod; telefon, e-posta, T.C. kimlik numarası adayı ve TR IBAN tespiti yapar. **Kişi adlarını aramaz veya maskelemez.** Model indirmesini atlamak, `requirements.txt` kurulumunu atlamak anlamına gelmez.

Daha sonra hibrit analize geçmek için `scripts/model_indir.py` komutunu çalıştırıp arayüzden **Hibrit** modunu seçin.

## Sorun giderme

| Sorun | Kontrol ve çözüm |
| --- | --- |
| `py` veya Python 3.13 bulunamıyor | Python kurulumunu ve başlatıcıyı kontrol edin. Kurulumdan sonra terminali yeniden açın. |
| `.venv\Scripts\python.exe` bulunamıyor | Doğru proje klasöründe olduğunuzu doğrulayın ve sanal ortam oluşturma adımını tamamlayın. |
| `No module named streamlit` veya `transformers` | Bağımlılıkları `.venv\Scripts\python.exe -m pip install -r requirements.txt` komutuyla kurun; uygulamayı aynı yorumlayıcıyla başlatın. |
| Kişi adı modeli bulunamıyor | Proje klasöründe `.venv\Scripts\python.exe scripts\model_indir.py` komutunu çalıştırın. |
| Model indirilemiyor | İnternet bağlantısını, Hugging Face erişimini ve boş disk alanını kontrol edin. Kesintiye uğrayan indirme için komutu yeniden çalıştırın. |
| Analiz tamamlanamıyor | Arayüzdeki teknik hata ayrıntısını inceleyin. Modelle ilgili hatalarda bağımlılık kurulumunu ve model indirme adımını kontrol edin. |
| Uygulama ilk analizde yavaş | Modelin ilk yüklenmesi zaman alabilir. Sonraki analizlerde model bellekte tutulur; işlem CPU üzerinde yapılır. |
| Bir kişi adı bulunamıyor | Hibrit modun ve kişi türünün seçili olduğunu kontrol edin. Eşiği düşürmek bazı model tahminlerini dahil edebilir; yanlış tespitleri de artırabilir. |
| TXT dosyası okunamıyor veya Türkçe karakterler bozuk | Dosyanın kaydedildiği kodlamaya uygun seçeneği kullanın. Dosya boyutu ve karakter sınırını kontrol edin. |

### Port kullanımda ise

Uygulamayı farklı bir portta başlatın:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/metinkalkan/app.py --server.port 8502
```

Ardından [localhost:8502](http://localhost:8502) adresini açın.

## macOS ve Linux

Windows ortamında kullanılan Python serisiyle tutarlılık için Python 3.13 kullanın. `python3 --version` ile kullanılacak sürümü kontrol edin ve proje klasöründe aşağıdaki komutları çalıştırın:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/model_indir.py
.venv/bin/python -m streamlit run src/metinkalkan/app.py
```

`venv` modülü bulunamazsa işletim sisteminizin paket yöneticisi üzerinden kullandığınız Python sürümüne uygun sanal ortam desteğini kurun. Yalnızca kuralları kullanacaksanız model indirme komutunu atlayabilirsiniz.

Sonraki açılışlarda `.venv/bin/python -m streamlit run src/metinkalkan/app.py` komutu yeterlidir. `baslat.bat` yalnızca Windows içindir.

## Yerel çalışma ve gizlilik

Sunucu, `.streamlit/config.toml` içinde `127.0.0.1` adresine bağlanacak şekilde yapılandırılmıştır; Streamlit kullanım telemetrisi kapalıdır. Model çıkarımı yerel dosyalarla gerçekleştirilir.

Uygulama, analiz edilen metni diske, veritabanına veya uygulama günlüklerine kaydetmez. Çıktı indirme işlemi kullanıcının seçimiyle gerçekleşir. Uygulamayı paylaşımlı bir sunucuda çalıştırırsanız metin o sunucuda işlenir; bu kılavuzdaki yerel kullanım açıklaması kendi bilgisayarınızda yapılan kurulum içindir.
