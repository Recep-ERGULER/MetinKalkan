# MetinKalkan — Kurulum ve ilk kullanım

Python 3.11 (64 bit) önerilir. Bu sürüm Windows üzerinde kullanılabilecek yerel bir Python/Streamlit projesidir. İnternete yayınlamanız gerekmez.

## 1. ZIP dosyasını çıkarın

ZIP'e sağ tıklayın → Tümünü ayıkla. İçindeki `MetinKalkan` klasörünü VS Code'da açın. Terminal → Yeni Terminal. Terminalin bulunduğu klasörde `app.py` ve `requirements.txt` görünmeli.

## 2. Projeye özel sanal ortam oluşturun

PowerShell veya CMD'de sırayla:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`py -3.11` bulunamazsa Python 3.11 kurun; kurulumda Add Python to PATH seçeneğini işaretleyin. Ardından terminali yeniden açın. Kurulum birkaç dakika sürebilir; PyTorch büyük bir pakettir.

Sanal ortamı etkinleştirmek zorunda değilsiniz; yukarıdaki komutlar doğrudan o ortamın Python'unu kullanır. Böylece PowerShell Activate.ps1 izniyle uğraşmazsınız. Her açılışta kurulum yapılmaz.

## 3. Kişi adı modelini bir kez indirin

```powershell
.\.venv\Scripts\python.exe model_indir.py
```

İnternet gerekir. Model `models/turkish-ner` klasörüne iner; ağırlıklar yüzlerce MB olabilir. İndirme betiği yalnızca model dosyalarını indirir. Kullanıcı metni göndermez. Model dosyaları ZIP'in içinde değildir.

## 4. Uygulamayı açın

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Tarayıcı açılmazsa terminaldeki yerel adresi açın; varsayılanı http://localhost:8501. Sonraki açılışlarda `baslat.bat` dosyasına çift tıklayabilirsiniz. Terminali kapatmak uygulamayı durdurur.

## 5. İlk deneme

1. “Kurmaca örneği yükle” düğmesine basın.
2. Hibrit modu ve beş bilgi türünü seçili bırakın.
3. “Bilgileri tespit et ve maskele” düğmesine basın.
4. Soldaki vurguları ve sağdaki maskelenmiş metni karşılaştırın.
5. Çıktıyı kopyalamak için kod kutusunun kopyalama simgesini veya indirme düğmesini kullanın.

Örnekteki TC ve IBAN bilerek geçersiz kontrol basamakları içerir. “Şüpheli adayları da maskele” açıkken maskelenirler. İsim tespiti olasılıksaldır, her ifadede doğru sonuç garanti edilmez.

## Modeli kurmadan hızlı açılış

Yalnızca kural motorunu denemek isterseniz:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Ekrandan **Yalnızca kurallar** seçin. Bu mod kişi isimlerini maskelemez. Tam sürüme geçmek için requirements.txt ve model_indir.py adımlarını tamamlayın.

## Sorun çözme

- **No module named streamlit/transformers:** Kurulumu ve başlatmayı aynı `.venv\Scripts\python.exe` ile yapın.
- **Kişi modeli çalıştırılamadı:** Tam bağımlılık kurulumunu ve model indirmeyi tamamlayın. Yarım indirme için model_indir.py komutunu tekrar çalıştırın.
- **İndirme hatası:** İnternet bağlantısını, Hugging Face erişimini ve disk alanını kontrol edin.
- **Port kullanımda:** Başlatma komutuna `--server.port 8502` ekleyin.
- **Yavaş çalışma:** İlk model yüklemesi daha yavaştır; model daha sonraki işlemlerde bellekte tutulur. CPU kullanılır, GPU zorunlu değildir.
- **Bir isim bulunmadı:** Modelin eşik puanını azaltıp tekrar deneyin. Bunun yanlış tespitleri de artırabileceğini unutmayın.

## macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python model_indir.py
.venv/bin/python -m streamlit run app.py
```
