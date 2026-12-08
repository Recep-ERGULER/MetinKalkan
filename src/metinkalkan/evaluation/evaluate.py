"""Tam span + etiket eşleşmesiyle precision/recall/F1. Veri eğitmez."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from ..config import DATA_DIR, REPORTS_DIR

# Modül hafiftir; ağır transformers içe aktarımı yalnızca load_ner() çağrılınca yapılır.
# Fonksiyonlar modül üzerinden çağrılır ki testlerde taklit edilebilsin.
from ..detection import ner_model

# Kişisel bilgi etiketlerini, NER tahmin dönüştürücüsünü
# ve çakışan tespitleri düzenleyen fonksiyonu içe aktarır.
from ..detection.detector import LABELS, from_ner, resolve

# Kural tabanlı ve model tabanlı tespitleri birleştiren
# ortak kişisel bilgi tespit fonksiyonunu içe aktarır.
from ..detection.person_guard import detect_entities


def metrics(tp, fp, fn):
    # Precision: Yapılan tespitlerin ne kadarının doğru olduğunu ölçer.
    # Recall: Gerçek kişisel bilgilerin ne kadarının yakalandığını ölçer.
    # Sıfıra bölme hatalarını önlemek için paydalar kontrol edilir.
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0

    # F1-score, precision ve recall değerlerinin harmonik ortalamasıdır.
    # TP, FP, FN ve toplam gerçek etiket sayısı rapora eklenir.
    return {
        'precision': round(p, 4),
        'recall': round(r, 4),
        'f1': round(2 * p * r / (p + r), 4) if p + r else 0.0,
        'tp': tp,
        'fp': fp,
        'fn': fn,
        'support': tp + fn,
    }


def main():
    # Değerlendirme sırasında kullanılacak komut satırı
    # parametreleri ve varsayılan değerler tanımlanır.
    parser = argparse.ArgumentParser()

    # Değerlendirilecek etiketli JSONL veri kümesinin dosya yolu.
    parser.add_argument('--data', default=str(DATA_DIR / 'sentetik_baslangic.jsonl'))

    # Değerlendirme yöntemi: kural tabanlı, NER veya hibrit.
    parser.add_argument('--mode', choices=['rules', 'ner', 'hybrid'], default='rules')

    # Veri kümesinin hangi bölümünün değerlendirileceğini belirler.
    parser.add_argument('--split', choices=['train', 'dev', 'test', 'all'], default='test')

    # NER tahminlerinin kabul edilmesi için gereken güven eşiği.
    parser.add_argument('--threshold', type=float, default=0.50)

    # Şüpheli TC ve IBAN adaylarının koruyucu şekilde
    # maskelenmesini devre dışı bırakan isteğe bağlı parametre.
    parser.add_argument('--strict', action='store_true', help='Şüpheli TC ve IBAN adaylarını maskeleme.')

    # Değerlendirme sonuçlarının kaydedileceği JSON dosyası.
    parser.add_argument('--output', default=str(REPORTS_DIR / 'evaluation.json'))
    parser.add_argument(
        '--error-limit', type=int, default=50, help='Raporda gösterilecek en fazla hatalı örnek sayısı; 0 kapatır.'
    )
    parser.add_argument(
        '--include-error-text', action='store_true', help='Hatalı örneklerin özgün metinlerini de rapora ekle.'
    )

    args = parser.parse_args()
    if args.error_limit < 0:
        parser.error('Hata örneği sınırı negatif olamaz.')

    # Güven eşiğinin geçerli olabilecek 0-1 aralığında
    # bulunduğu doğrulanır.
    if not 0.0 <= args.threshold <= 1.0:
        parser.error('Model eşiği 0 ile 1 arasında olmalı.')

    # JSONL dosyasındaki her satır bağımsız bir JSON kaydı
    # olarak okunur ve değerlendirme listesine alınır.
    data_bytes = Path(args.data).read_bytes()
    rows = [json.loads(line) for line in data_bytes.decode('utf-8').splitlines() if line.strip()]

    # Yalnızca seçilen train, dev veya test bölümündeki
    # örnekler değerlendirmeye dahil edilir.
    rows = [r for r in rows if args.split == 'all' or r.get('split') == args.split]

    # Seçilen veri bölümünde örnek yoksa işlem sonlandırılır.
    if not rows:
        parser.error('Seçilen bölümde örnek yok.')

    # NER modeli yalnızca ner veya hybrid modunda yüklenir.
    # Rules modunda model yüklenmeden kural tabanlı tespit yapılır.
    ner = None
    if args.mode != 'rules':
        ner = ner_model.load_ner()

    # Her kişisel bilgi türü için TP, FP ve FN sayaçları oluşturulur.
    # Değerlendirme süresini ölçmek için başlangıç zamanı kaydedilir.
    stats = {label: [0, 0, 0] for label in LABELS}
    start = time.perf_counter()
    error_samples = []
    # Ayrıntı sınırı yalnızca saklanan örnekleri kısıtlar; toplam hata sayısı tüm veriyi kapsar.
    error_samples_total = 0
    # Kapsam bilgisi raporu yorumlamak içindir; altın etiketleri veya sayaçları filtrelemez.
    scope = (
        ['PERSON']
        if args.mode == 'ner'
        else [label for label in LABELS if label != 'PERSON']
        if args.mode == 'rules'
        else list(LABELS)
    )

    # Veri kümesindeki her metin ayrı ayrı değerlendirilir.
    for row_index, row in enumerate(rows):
        # Orijinal metin ve veri kümesinde önceden etiketlenmiş
        # doğru kişisel bilgi aralıkları (gold labels) alınır.
        text = row['text']
        gold = {(e['start'], e['end'], e['label']) for e in row['entities']}

        # Altın etiketlerin metin sınırları içinde ve
        # sistemin desteklediği etiket türlerinden olduğu doğrulanır.
        if not all(0 <= s < e <= len(text) and label in LABELS for s, e, label in gold):
            raise ValueError('Geçersiz altın etiket konumu veya sınıfı.')

        # NER modunda yalnızca model tahminleri kullanılır.
        # Tahminler standart varlık yapısına dönüştürülerek
        # çakışan karakter aralıkları düzenlenir.
        if args.mode == 'ner':
            entities = resolve(
                from_ner(text, ner_model.predict(ner, text), args.threshold),
                len(text),
            )

        else:
            # Hibrit modda tüm kişisel bilgi etiketleri değerlendirilir.
            # Rules modunda PERSON etiketi kapsam dışında tutulur.
            selected = LABELS if args.mode == 'hybrid' else [label for label in LABELS if label != 'PERSON']

            # Model yüklenmişse metin için NER tahminleri oluşturulur.
            # Rules modunda tahmin kullanılmaz.
            predictions = ner_model.predict(ner, text) if ner is not None else None

            # Kural tabanlı ve gerektiğinde NER destekli tespitler
            # ortak işleme hattı üzerinden gerçekleştirilir.
            entities, _ = detect_entities(
                text,
                predictions=predictions,
                threshold=args.threshold,
                protective=not args.strict,
                selected=selected,
            )

        # Sistemin tahmin ettiği kişisel bilgi aralıkları
        # başlangıç, bitiş ve etiket bilgileriyle kümeye dönüştürülür.
        pred = {(e.start, e.end, e.label) for e in entities}

        # Tam konum veya etiket farkı iki yönde raporlanır: kaçırılan ve beklenmedik tespit.
        if gold != pred:
            error_samples_total += 1
            if len(error_samples) < args.error_limit:

                def describe(spans, text=text):
                    items = []
                    for begin, end, label in sorted(spans):
                        item = {
                            'start': begin,
                            'end': end,
                            'label': label,
                            # Kapsam dışı sınıfları, seçilen yöntemin kaçırdığı alanlardan ayır.
                            'in_scope': label in scope,
                        }
                        # Özgün kişisel bilgi yalnızca açık seçenekle rapor içeriğine alınır.
                        if args.include_error_text:
                            item['text'] = text[begin:end]
                        items.append(item)
                    return items

                sample = {
                    'id': row.get('id', f'row-{row_index + 1}'),
                    'row_index': row_index,
                    'missed': describe(gold - pred),
                    'unexpected': describe(pred - gold),
                }
                if args.include_error_text:
                    sample['text'] = text
                error_samples.append(sample)

        # Her etiket türü için gerçek ve tahmin edilen
        # kişisel bilgi alanları karşılaştırılır.
        for label in LABELS:
            g = {e for e in gold if e[2] == label}
            p = {e for e in pred if e[2] == label}

            # TP: Doğru tespit edilen alanlar.
            # FP: Sistemin yanlışlıkla tespit ettiği alanlar.
            # FN: Sistemin tespit edemediği gerçek alanlar.
            # Eşleşme için karakter konumu ve etiket aynı olmalıdır.
            for idx, value in enumerate([len(g & p), len(p - g), len(g - p)]):
                stats[label][idx] += value

    # Tüm kişisel bilgi türlerinin TP, FP ve FN değerleri
    # birleştirilerek micro metrikleri için toplamlar hesaplanır.
    sums = [sum(s[i] for s in stats.values()) for i in range(3)]

    # Değerlendirme ayarları, işlem süresi, genel metrikler
    # ve her kişisel bilgi türüne ait sonuçlar raporda tutulur.
    report = {
        # Dosya özeti, farklı veri sürümlerinden alınan sonuçların karıştırılmasını önler.
        'data_sha256': hashlib.sha256(data_bytes).hexdigest(),
        'dataset_versions': sorted({str(row.get('dataset_version', 'legacy')) for row in rows}),
        'mode': args.mode,
        'split': args.split,
        'threshold': args.threshold,
        'protective': not args.strict,
        'samples': len(rows),
        'seconds': round(time.perf_counter() - start, 3),
        'matching': 'exact_character_span_and_label',
        'evaluated_scope': scope,
        'error_samples_total': error_samples_total,
        'error_samples_truncated': error_samples_total > len(error_samples),
        'error_samples': error_samples,
        # Sentetik veri sonuçlarının gerçek dünya başarısını
        # doğrudan temsil etmediği raporda açıkça belirtilir.
        'warning': (
            'Basit sentetik veri sonuçları gerçek dünya başarısı değildir. NER modeli sadece PERSON kapsamındadır.'
        ),
        # Micro değerler tüm etiketlerin toplamından hesaplanır.
        # Per-label değerler her bilgi türünü ayrı ayrı değerlendirir.
        'micro': metrics(*sums),
        # Yalnızca seçilen modun aradığı sınıflar; kapsam dışı altın etiketler FN sayılmaz.
        'micro_in_scope': metrics(*[sum(stats[label][i] for label in scope) for i in range(3)]),
        'per_label': {k: metrics(*v) for k, v in stats.items()},
    }

    # Rapor klasörü oluşturulur ve değerlendirme sonuçları
    # Türkçe karakterler korunarak JSON biçiminde kaydedilir.
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    # Oluşturulan rapor terminal ekranına da yazdırılır.
    print(json.dumps(report, ensure_ascii=False, indent=2))


# Dosya doğrudan çalıştırıldığında değerlendirme başlatılır.
if __name__ == '__main__':
    main()
