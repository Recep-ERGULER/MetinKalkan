# MetinKalkan — Kurulum ve İlk Kullanım

Bu kılavuz, MetinKalkan'ı yerel bilgisayarınızda kurmak, başlatmak ve ilk analizinizi gerçekleştirmek için gereken adımları açıklar. Uygulama Python ve Streamlit ile çalışır.

Projenin özellikleri, çalışma yöntemi ve sınırlamaları için [README dosyasına](../README.md), arayüzün ayrıntılı kullanımı için [kullanım kılavuzuna](kullanim.md) bakın.

## Gereksinimler

| Gereksinim | Açıklama |
| --- | --- |
| Python | Python 3.11 veya üzeri. Geliştirme ortamı Python 3.13 (64 bit) kullanır; komutlar Python 3.13 içindir. |
| Terminal | Windows için PowerShell veya Komut İstemi (CMD). |
| İnternet bağlantısı | Python bağımlılıklarının kurulması ve kişi adı modelinin ilk indirilmesi için gereklidir. |
| Disk alanı | Sanal ortam, PyTorch bağımlılıkları ve model dosyaları için yeterli boş alan bulunmalıdır. Model ağırlıkları yüzlerce MB olabilir. |
| İşlemci | Model CPU üzerinde çalışır; GPU zorunlu değildir. |

Bağımlılıklar ve model hazırlandıktan sonra metin analizi yerel dosyalarla gerçekleştirilir; kullanıcı metni haricî bir metin API'sine gönderilmez.

## Windows kurulumu

### 1. Proje klasörünü hazırlayın

Projeyi ZIP olarak aldıysanız dosyaya sağ tıklayıp **Tümünü ayıkla** seçeneğiyle çıkarın. İçindeki `MetinKalkan` klasörünü açın.

VS Code kullanıyorsanız bu klasörü **Dosya → Klasör Aç** üzerinden seçin, ardından **Terminal → Yeni Terminal** ile bir terminal başlatın. VS Code kullanılması zorunlu değildir.

**Bu kılavuzdaki tüm komutları, `pyproject.toml` dosyasının bulunduğu proje kök klasöründe (`MetinKalkan`) çalıştırın.**

### 2. Python sürümünü kontrol edin

```powershell
py -3.13 --version
```

Komutun `Python 3.13.x` biçiminde bir sürüm göstermesi beklenir. Komut bulunamıyorsa Python 3.13'ün ve Windows Python başlatıcısının kurulu olduğunu kontrol edin. Python kurulumunda **Add Python to PATH** seçeneğini etkinleştirin ve terminali yeniden açın.

Python başlatıcısı (`py`) yoksa `python --version` ile sürümü doğrulayın. Python 3.13 kullanıldığından emin olduktan sonra aşağıdaki sanal ortam oluşturma komutunda `py -3.13` yerine `python` kullanabilirsiniz.

Mevcut bir sanal ortamınız varsa kullandığı sürümü `.\.venv\Scripts\python.exe --version` komutuyla kontrol edin; 3.11 veya üzeriyse yeniden oluşturmanız gerekmez.

### 3. Sanal ortamı oluşturun ve paketi kurun

Komutları sırayla çalıştırın; her adımın tamamlanmasını bekleyin:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
```

Bu işlem, projeye özel `.venv` klasörünü oluşturur, `pyproject.toml` içindeki bağımlılıkları yükler ve MetinKalkan paketini geliştirme modunda (`-e`) kurar. Geliştirme modunda kaynak kodda yaptığınız değişiklikler yeniden kurulum gerektirmez; yalnızca `pyproject.toml` değişirse bu komutu tekrar çalıştırın. Geliştirme araçlarını (pytest, ruff, pre-commit) da kurmak için `pip install -e ".[dev]"` kullanın. Özellikle PyTorch kurulumu, bağlantı hızına bağlı olarak zaman alabilir.

Komutlar doğrudan sanal ortamın Python yorumlayıcısını kullanır. Bu nedenle ortamı ayrıca etkinleştirmeniz veya PowerShell betik çalıştırma izinlerini değiştirmeniz gerekmez.

### 4. Kişi adı modelini indirin

**Hibrit** modda kişi adlarını tespit etmek için aşağıdaki komutu çalıştırın:

```powershell
.\.venv\Scripts\metinkalkan-download-model.exe
```

Model, `models/turkish-ner` klasörüne indirilir. İndirilen sürüm `src/metinkalkan/detection/ner_model.py` içindeki `MODEL_REVISION` ile sabitlenmiştir; böylece her kurulumda aynı ağırlıklar alınır. İndirme başarısız olursa komut hata türünü ve mesajını da yazdırır. Komut, indirmenin ardından modeli yükler ve kurmaca bir metinle çıkarım kontrolü yapar. Terminalde **Model hazır** mesajının görünmesi, bu kontrolün tamamlandığını gösterir; örnek tespit sayısı doğruluk ölçüsü değildir.

Model ağırlıkları dağıtım paketine dahil değildir. Bu adım internet bağlantısı gerektirir ve kullanıcı metni göndermez. Başarılı indirme sonrasında her açılışta tekrarlanması gerekmez.

Yalnızca kural motorunu kullanacaksanız bu adımı atlayabilirsiniz; ayrıntılar için aşağıdaki **Model indirmeden kullanım** bölümüne bakın.

### 5. Uygulamayı başlatın

```powershell
.\.venv\Scripts\metinkalkan.exe
```

Tarayıcı otomatik açılmazsa [127.0.0.1:8501](http://127.0.0.1:8501) adresini ziyaret edin. Farklı bir port kullanıyorsanız terminalde gösterilen yerel adresi açın.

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

**TXT, DOCX veya PDF dosyasından metin yükle** bölümünde bir belge seçin ve **Dosyadaki metni aktar** düğmesine basın. Karakter kodlaması seçimi yalnızca TXT dosyaları içindir. DOCX ve PDF okuyucuları `python-docx` ve `pypdf` paketlerini kullanır; bunlar `pip install -e .` ile birlikte kurulur.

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
.\.venv\Scripts\metinkalkan.exe
```

`baslat.bat`, mevcut `.venv` ortamını kullanır; kurulumu kendisi gerçekleştirmez. Paket kurulu değilse hangi komutu çalıştırmanız gerektiğini gösterir.

## Model indirmeden kullanım

Yalnızca kural tabanlı analizi denemek için sanal ortam ve bağımlılık kurulumunu tamamlayın, model indirme adımını atlayın ve uygulamayı başlatın. Arayüzde **Yalnızca kurallar** modunu seçin.

Bu mod; telefon, e-posta, T.C. kimlik numarası adayı ve TR IBAN tespiti yapar. **Kişi adlarını aramaz veya maskelemez.** Model indirmesini atlamak, `pip install -e .` kurulumunu atlamak anlamına gelmez.

Daha sonra hibrit analize geçmek için `metinkalkan-download-model` komutunu çalıştırıp arayüzden **Hibrit** modunu seçin.

## Sorun giderme

| Sorun | Kontrol ve çözüm |
| --- | --- |
| `py` veya Python 3.13 bulunamıyor | Python kurulumunu ve başlatıcıyı kontrol edin. Kurulumdan sonra terminali yeniden açın. |
| `.venv\Scripts\python.exe` bulunamıyor | Doğru proje klasöründe olduğunuzu doğrulayın ve sanal ortam oluşturma adımını tamamlayın. |
| `No module named streamlit` veya `transformers` | Paketi `.venv\Scripts\python.exe -m pip install -e .` komutuyla kurun; uygulamayı aynı sanal ortamla başlatın. |
| `No module named metinkalkan` | Paket kurulmamış: `.venv\Scripts\python.exe -m pip install -e .` komutunu çalıştırın. |
| Kişi adı modeli bulunamıyor | Proje klasöründe `.venv\Scripts\metinkalkan-download-model.exe` komutunu çalıştırın. |
| Model indirilemiyor | İnternet bağlantısını, Hugging Face erişimini ve boş disk alanını kontrol edin. Kesintiye uğrayan indirme için komutu yeniden çalıştırın. |
| Analiz tamamlanamıyor | Arayüzdeki teknik hata ayrıntısını inceleyin. Modelle ilgili hatalarda bağımlılık kurulumunu ve model indirme adımını kontrol edin. |
| Uygulama ilk analizde yavaş | Modelin ilk yüklenmesi zaman alabilir. Sonraki analizlerde model bellekte tutulur; işlem CPU üzerinde yapılır. |
| Bir kişi adı bulunamıyor | Hibrit modun ve kişi türünün seçili olduğunu kontrol edin. Eşiği düşürmek bazı model tahminlerini dahil edebilir; yanlış tespitleri de artırabilir. |
| TXT dosyası okunamıyor veya Türkçe karakterler bozuk | Dosyanın kaydedildiği kodlamaya uygun seçeneği kullanın. Dosya boyutu ve karakter sınırını kontrol edin. |

### Port kullanımda ise

Uygulamayı farklı bir portta başlatın:

```powershell
.\.venv\Scripts\metinkalkan.exe --server.port 8502
```

Ardından [127.0.0.1:8502](http://127.0.0.1:8502) adresini açın.

## macOS ve Linux

Python 3.11 veya üzerini kullanın (geliştirme ortamıyla tutarlılık için 3.13 önerilir). `python3 --version` ile kullanılacak sürümü kontrol edin ve proje klasöründe aşağıdaki komutları çalıştırın:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/metinkalkan-download-model
.venv/bin/metinkalkan
```

`venv` modülü bulunamazsa işletim sisteminizin paket yöneticisi üzerinden kullandığınız Python sürümüne uygun sanal ortam desteğini kurun. Yalnızca kuralları kullanacaksanız model indirme komutunu atlayabilirsiniz.

Sonraki açılışlarda `.venv/bin/metinkalkan` komutu yeterlidir. `baslat.bat` yalnızca Windows içindir.

## Yerel çalışma ve gizlilik

`metinkalkan` komutu sunucuyu `127.0.0.1` adresine bağlar ve Streamlit kullanım telemetrisini kapatır; bu ayarlar `.streamlit/config.toml` dosyasında da bulunur. Model çıkarımı yerel dosyalarla gerçekleştirilir.

Uygulama, analiz edilen metni diske, veritabanına veya uygulama günlüklerine kaydetmez. Çıktı indirme işlemi kullanıcının seçimiyle gerçekleşir. Uygulamayı paylaşımlı bir sunucuda çalıştırırsanız metin o sunucuda işlenir; bu kılavuzdaki yerel kullanım açıklaması kendi bilgisayarınızda yapılan kurulum içindir.
