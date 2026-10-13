"""İnternet gereken tek model adımı. Kullanıcı metni okumaz."""
from ner_model import MODEL_DIR, MODEL_ID


def main():
    from huggingface_hub import snapshot_download
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    print('Türkçe kişi adı modeli indiriliyor. İlk indirme birkaç dakika sürebilir.')
    snapshot_download(repo_id=MODEL_ID, local_dir=MODEL_DIR, allow_patterns=['*.json', '*.txt', '*.safetensors', 'README.md', 'LICENSE*'])
    from ner_model import load_ner, predict
    model = load_ner()
    # Kurmaca örnekle yükleme ve çıkarım kontrolü. Puanı başarı metriği değildir.
    print('Model hazır. Örnek tespit sayısı:', len(predict(model, 'Ahmet Yılmaz ile görüşebilirsiniz.')))

if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('Model hazırlanamadı. İnternet bağlantısını, boş disk alanını ve requirements.txt kurulumunu kontrol edin.')
        raise SystemExit(1)
