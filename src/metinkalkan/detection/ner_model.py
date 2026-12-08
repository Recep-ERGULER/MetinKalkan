"""Model yalnızca yerel ağırlıklarla çalışır; metin bir API'ye gönderilmez."""

import os

from ..config import MODELS_DIR

# Hugging Face kütüphanesinin telemetri verisi göndermesini devre dışı bırakır.
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')

# Kullanılan önceden eğitilmiş Türkçe NER modelinin Hugging Face kimliği.
MODEL_ID = 'savasy/bert-base-turkish-ner-cased'

# İndirilecek model deposu sürümü (Hugging Face commit kimliği). Sabitlenen sürüm,
# depo sonradan değişse bile aynı ağırlıkların indirilmesini sağlar.
MODEL_REVISION = '7678083d645af39967e0ebe8213a6049deb6e2cc'

# Model dosyalarının bilgisayarda saklandığı yerel klasör.
MODEL_DIR = MODELS_DIR / 'turkish-ner'


def load_ner():
    # Modelin yapılandırma dosyasının mevcut olup olmadığını kontrol eder.
    # Dosya bulunamazsa kullanıcıya modelin indirilmesi gerektiğini bildirir.
    if not (MODEL_DIR / 'config.json').exists():
        raise RuntimeError('Kişi adı modeli bulunamadı. Önce `metinkalkan-download-model` komutunu çalıştırın.')

    # Transformer tabanlı token sınıflandırma modeli,
    # tokenizer ve tahmin işlem hattı içe aktarılır.
    # Ağır model bağımlılıklarını yalnızca model gerçekten istendiğinde yükle.
    from transformers import AutoModelForTokenClassification, AutoTokenizer, pipeline

    # Tokenizer yalnızca yerel model klasöründen yüklenir.
    # İnternet üzerinden dosya indirilmesine izin verilmez.
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), use_fast=True, local_files_only=True)

    # Önceden eğitilmiş NER modelinin ağırlıkları yerel dosyalardan yüklenir.
    # Model ağırlıkları safetensors biçiminde okunur.
    model = AutoModelForTokenClassification.from_pretrained(str(MODEL_DIR), local_files_only=True, use_safetensors=True)

    # Token sayısı modelin desteklediği maksimum giriş uzunluğuyla sınırlandırılır.
    # Pencere boyutu modelin konumsal gömme kapasitesini aşmamalıdır.
    tokenizer.model_max_length = min(512, model.config.max_position_embeddings)

    # Token sınıflandırma işlem hattı oluşturulur.
    # aggregation_strategy='simple' aynı varlığa ait tokenları birleştirir.
    # device=-1 modelin CPU üzerinde çalışmasını sağlar.
    return pipeline('token-classification', model=model, tokenizer=tokenizer, aggregation_strategy='simple', device=-1)


def predict(ner, text):
    # Örtüşen token pencereleri: uzun metnin sonunu sessizce kesme.
    # stride=64 ardışık pencereler arasında 64 tokenlık örtüşme sağlar.
    # Böylece uzun metinlerde pencere sınırına denk gelen kişi adlarının
    # tespit edilme olasılığı artırılır.
    return ner(text, stride=64)


def download_model():
    """Sabitlenmiş model sürümünü indirir ve uygulamanın yükleme yoluyla doğrular.

    İnternet gereken tek adım budur; kullanıcı metni okunmaz veya gönderilmez.
    Başarısız olursa sıfırdan farklı çıkış koduyla sonlanır.
    """
    try:
        from huggingface_hub import snapshot_download

        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        print('Türkçe kişi adı modeli indiriliyor. İlk indirme birkaç dakika sürebilir.')
        # Yalnızca yapılandırma, tokenizer, ağırlık ve lisans/belge dosyalarını indir.
        snapshot_download(
            repo_id=MODEL_ID,
            revision=MODEL_REVISION,
            local_dir=MODEL_DIR,
            allow_patterns=['*.json', '*.txt', '*.safetensors', 'README.md', 'LICENSE*'],
        )
        # İndirme başarısı tek başına yeterli değildir; uygulamayla aynı yükleme yolunu doğrula.
        model = load_ner()
        # Kurmaca örnekle çıkarım kontrolü; tespit sayısı doğruluk ölçüsü değildir.
        print('Model hazır. Örnek tespit sayısı:', len(predict(model, 'Ahmet Yılmaz ile görüşebilirsiniz.')))
    except Exception as error:
        print(
            'Model hazırlanamadı. İnternet bağlantısını, boş disk alanını ve `pip install -e .` kurulumunu kontrol edin.'
        )
        # Teşhis için hata türünü ve mesajını göster; kullanıcı metni burada işlenmez.
        print(f'Hata ayrıntısı: {type(error).__name__}: {error}')
        raise SystemExit(1) from error
