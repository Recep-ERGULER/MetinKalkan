
"""İnternet gereken tek model adımı. Kullanıcı metni okumaz."""

import sys
from pathlib import Path

# Betik doğrudan çalıştırıldığında paketin bulunabilmesi için src/ klasörünü ekler.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

# NER modelinin yerel kayıt dizinini ve Hugging Face model kimliğini içe aktarır.
from metinkalkan.detection.ner_model import MODEL_DIR, MODEL_ID, MODEL_REVISION  # noqa: E402


def main():
    # Hugging Face Hub üzerinden model dosyalarını indirmek için
    # gerekli fonksiyon içe aktarılır.
    from huggingface_hub import snapshot_download

    # Modelin kaydedileceği yerel klasörü oluşturur.
    # Klasör zaten mevcutsa herhangi bir hata oluşturmaz.
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    # Model indirme işleminin başladığı kullanıcıya bildirilir.
    print('Türkçe kişi adı modeli indiriliyor. İlk indirme birkaç dakika sürebilir.')

    # MODEL_ID ile belirtilen önceden eğitilmiş Türkçe NER modelini indirir.
    # allow_patterns yalnızca gerekli yapılandırma, tokenizer,
    # model ağırlıkları ve dokümantasyon dosyalarının indirilmesini sağlar.
    # İndirilen dosyalar MODEL_DIR klasöründe saklanır.
    snapshot_download(repo_id=MODEL_ID, revision=MODEL_REVISION, local_dir=MODEL_DIR, allow_patterns=['*.json', '*.txt', '*.safetensors', 'README.md', 'LICENSE*'])

    # İndirilen modelin doğru yüklenip yüklenmediğini kontrol etmek
    # amacıyla yerel model yükleme ve tahmin fonksiyonları içe aktarılır.
    from metinkalkan.detection.ner_model import load_ner, predict

    # Önceden indirilen model yerel dosyalardan belleğe yüklenir.
    # İndirme başarısı tek başına yeterli değildir; uygulamayla aynı yükleme yolunu doğrula.
    model = load_ner()

    # Kurmaca örnekle yükleme ve çıkarım kontrolü. Puanı başarı metriği değildir.
    # Örnek metindeki varlık tahminlerinin sayısı ekrana yazdırılır.
    # Bu işlem yalnızca modelin çalışabildiğini kontrol eder.
    print('Model hazır. Örnek tespit sayısı:', len(predict(model, 'Ahmet Yılmaz ile görüşebilirsiniz.')))


if __name__ == '__main__':
    # Dosya doğrudan çalıştırıldığında model indirme ve
    # doğrulama işlemleri başlatılır.
    try:
        main()

    # İndirme veya model yükleme sırasında hata oluşursa
    # kullanıcıya olası nedenler bildirilerek program sonlandırılır.
    except Exception as error:
        print('Model hazırlanamadı. İnternet bağlantısını, boş disk alanını ve requirements.txt kurulumunu kontrol edin.')
        # Teşhis için hata türünü ve mesajını göster; kullanıcı metni burada işlenmez.
        print(f'Hata ayrıntısı: {type(error).__name__}: {error}')
        # Başarısız kurulumu çağıran terminal veya betik sıfırdan farklı çıkış koduyla ayırt eder.
        raise SystemExit(1)
