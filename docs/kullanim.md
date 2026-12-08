# Kullanım kılavuzu

Uygulamanın kurulumu için [kurulum kılavuzuna](kurulum.md) bakın.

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

## Adım adım kullanım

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
