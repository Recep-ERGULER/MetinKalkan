"""Model yalnızca yerel ağırlıklarla çalışır; metin bir API'ye gönderilmez."""
import os
from pathlib import Path
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
MODEL_ID = 'savasy/bert-base-turkish-ner-cased'
MODEL_DIR = Path(__file__).resolve().parent / 'models' / 'turkish-ner'


def load_ner():
    if not (MODEL_DIR / 'config.json').exists():
        raise RuntimeError('Kişi adı modeli bulunamadı. Önce python model_indir.py komutunu çalıştırın.')
    from transformers import AutoModelForTokenClassification, AutoTokenizer, pipeline
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), use_fast=True, local_files_only=True)
    model = AutoModelForTokenClassification.from_pretrained(str(MODEL_DIR), local_files_only=True, use_safetensors=True)
    tokenizer.model_max_length = min(512, model.config.max_position_embeddings)
    return pipeline('token-classification', model=model, tokenizer=tokenizer, aggregation_strategy='simple', device=-1)


def predict(ner, text):
    # Örtüşen token pencereleri: uzun metnin sonunu sessizce kesme.
    return ner(text, stride=64)
