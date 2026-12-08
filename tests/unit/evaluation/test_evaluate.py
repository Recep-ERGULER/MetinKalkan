import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from metinkalkan.detection.person_guard import detect_entities

# Değerlendirme sisteminin ana fonksiyonunu ve uygulamanın
# ortak kişisel bilgi tespit fonksiyonunu içe aktarır.
from metinkalkan.evaluation.evaluate import (
    document_record,
    main,
    overlap_true_positives,
    privacy_summary,
)


# Değerlendirme sistemi ile uygulamanın aynı tespit kurallarını
# kullanıp kullanmadığını kontrol eden birim testleri.
class EvaluationTests(unittest.TestCase):
    # Kasıtlı etiket farkı, hem kapsam dışı kaçırmayı hem beklenmedik tespiti aynı raporda sınar.
    def test_error_report_limits_scope_and_optional_text(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data.jsonl'
            output = Path(directory) / 'report.json'
            row = {
                'id': 'example',
                'split': 'test',
                'text': 'Ahmet a@example.com',
                'entities': [{'start': 0, 'end': 5, 'label': 'PERSON'}],
            }
            data.write_text('\n'.join(json.dumps(row) for _ in range(2)), encoding='utf-8')
            args = [
                'evaluate.py',
                '--data',
                str(data),
                '--output',
                str(output),
                '--mode',
                'rules',
                '--error-limit',
                '1',
            ]
            with patch('sys.argv', args), contextlib.redirect_stdout(io.StringIO()):
                main()
            report = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(report['error_samples_total'], 2)
            self.assertTrue(report['error_samples_truncated'])
            self.assertEqual(len(report['error_samples']), 1)
            sample = report['error_samples'][0]
            self.assertNotIn('text', sample)
            self.assertEqual(sample['missed'], [{'start': 0, 'end': 5, 'label': 'PERSON', 'in_scope': False}])
            self.assertEqual(sample['unexpected'], [{'start': 6, 'end': 19, 'label': 'EMAIL', 'in_scope': True}])
            with patch('sys.argv', args + ['--include-error-text']), contextlib.redirect_stdout(io.StringIO()):
                main()
            sample = json.loads(output.read_text(encoding='utf-8'))['error_samples'][0]
            self.assertEqual(sample['text'], row['text'])
            self.assertEqual(sample['unexpected'][0]['text'], 'a@example.com')

    # Kural modunda kapsam dışı PERSON etiketleri kapsam içi micro skoru düşürmemeli.
    def test_micro_in_scope_ignores_out_of_scope_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data.jsonl'
            output = Path(directory) / 'report.json'
            data.write_text(
                json.dumps(
                    {
                        'id': 'example',
                        'split': 'test',
                        'text': 'Ahmet a@example.com',
                        'entities': [
                            {'start': 0, 'end': 5, 'label': 'PERSON'},
                            {'start': 6, 'end': 19, 'label': 'EMAIL'},
                        ],
                    }
                ),
                encoding='utf-8',
            )
            args = ['evaluate.py', '--data', str(data), '--output', str(output), '--mode', 'rules']
            with patch('sys.argv', args), contextlib.redirect_stdout(io.StringIO()):
                main()
            report = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(report['micro']['recall'], 0.5)
            self.assertEqual(
                report['micro_in_scope'],
                {'precision': 1.0, 'recall': 1.0, 'f1': 1.0, 'tp': 1, 'fp': 0, 'fn': 0, 'support': 1},
            )

    def test_hybrid_uses_the_same_person_decisions_as_the_app(self):
        # Hibrit değerlendirme sistemi ile uygulamanın kişi adı
        # tespit kararlarının tutarlı olduğunu doğrular.
        text = 'Ben Ahmet Yılmaz.'
        start = text.index('Ahmet')

        # Gerçek NER modeli çalıştırılmadan örnek bir model
        # tahmini oluşturulur. Modelin "Ben" sözcüğünü kişi
        # olarak işaretlediği hatalı durum simüle edilir.
        predictions = [
            {
                'entity_group': 'PER',
                'start': 0,
                'end': 3,
                'score': 0.99,
            }
        ]

        # Uygulamanın ortak tespit fonksiyonu çalıştırılır.
        # Tanıtım bağlamından kişi adının doğru çıkarılması beklenir.
        entities, _ = detect_entities(text, predictions)

        # "Ben" sözcüğü yerine yalnızca "Ahmet Yılmaz"
        # ifadesinin PERSON olarak tespit edildiği doğrulanır.
        self.assertEqual(
            [(entity.start, entity.end, entity.label) for entity in entities],
            [(start, start + len('Ahmet Yılmaz'), 'PERSON')],
        )

        # Test verilerinin kalıcı proje dosyalarını etkilememesi
        # için otomatik temizlenen geçici bir klasör oluşturulur.
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data.jsonl'
            output = Path(directory) / 'report.json'

            # Değerlendirme dosyasının okuyacağı tek örneklik,
            # doğru karakter konumları etiketlenmiş JSONL verisi hazırlanır.
            data.write_text(
                json.dumps(
                    {
                        'text': text,
                        'split': 'test',
                        'entities': [
                            {
                                'start': start,
                                'end': start + len('Ahmet Yılmaz'),
                                'label': 'PERSON',
                            }
                        ],
                    },
                    ensure_ascii=False,
                )
                + '\n',
                encoding='utf-8',
            )

            # Komut satırı argümanları test ortamına uyarlanır.
            # Model yükleme ve tahmin fonksiyonları Mock ile taklit edilir.
            # Terminal çıktısı yakalanarak test sırasında gösterilmez.
            with (
                patch(
                    'sys.argv',
                    [
                        'evaluate.py',
                        '--data',
                        str(data),
                        '--mode',
                        'hybrid',
                        '--output',
                        str(output),
                    ],
                ),
                patch('metinkalkan.detection.ner_model.load_ner', return_value=object()),
                patch('metinkalkan.detection.ner_model.predict', return_value=predictions),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                # Hibrit değerlendirme sistemi test verisiyle çalıştırılır.
                main()

            # Oluşturulan değerlendirme raporu JSON olarak okunur.
            report = json.loads(output.read_text(encoding='utf-8'))

            self.assertEqual(report['data_sha256'], hashlib.sha256(data.read_bytes()).hexdigest())
            self.assertEqual(report['dataset_versions'], ['legacy'])

            # Kişi adı tespitinin doğru pozitif sayısı 1 olmalıdır.
            # Yanlış pozitif veya kaçırılan kişi adı bulunmamalıdır.
            self.assertEqual(report['per_label']['PERSON']['tp'], 1)
            self.assertEqual(report['per_label']['PERSON']['fp'], 0)
            self.assertEqual(report['per_label']['PERSON']['fn'], 0)

    def test_hybrid_uses_requested_model_threshold(self):
        # Hibrit sistemin komut satırından verilen model güven
        # eşiğini doğru şekilde uyguladığını kontrol eder.
        text = 'Deniz Aksoy geldi.'

        # Güven puanı 0.60 olan örnek bir NER tahmini hazırlanır.
        prediction = [
            {
                'entity_group': 'PER',
                'start': 0,
                'end': len('Deniz Aksoy'),
                'score': 0.60,
            }
        ]

        # Test verileri ve rapor dosyası geçici bir klasörde tutulur.
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data.jsonl'
            output = Path(directory) / 'report.json'

            # Kişi adının gerçek etiket olarak bulunduğu
            # tek örneklik değerlendirme verisi oluşturulur.
            data.write_text(
                json.dumps(
                    {
                        'text': text,
                        'split': 'test',
                        'entities': [
                            {
                                'start': 0,
                                'end': len('Deniz Aksoy'),
                                'label': 'PERSON',
                            }
                        ],
                    },
                    ensure_ascii=False,
                )
                + '\n',
                encoding='utf-8',
            )

            # Değerlendirme 0.70 güven eşiğiyle çalıştırılır.
            # Modelin 0.60 puanlı tahmini kabul edilmemelidir.
            with (
                patch(
                    'sys.argv',
                    [
                        'evaluate.py',
                        '--data',
                        str(data),
                        '--mode',
                        'hybrid',
                        '--threshold',
                        '0.70',
                        '--output',
                        str(output),
                    ],
                ),
                patch('metinkalkan.detection.ner_model.load_ner', return_value=object()),
                patch('metinkalkan.detection.ner_model.predict', return_value=prediction),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                main()

            # Değerlendirme sonuçları rapor dosyasından okunur.
            report = json.loads(output.read_text(encoding='utf-8'))

            # Belirlenen eşik değerinin rapora doğru aktarıldığı kontrol edilir.
            self.assertEqual(report['threshold'], 0.70)

            # Eşik altında kalan tahminin doğru pozitif sayılmadığı
            # ve tespit edilemeyen kişi bilgisi olarak FN'ye eklendiği doğrulanır.
            self.assertEqual(report['per_label']['PERSON']['tp'], 0)
            self.assertEqual(report['per_label']['PERSON']['fn'], 1)

    def test_strict_setting_matches_rule_mode(self):
        # Sıkı doğrulama modunun kural tabanlı değerlendirmeye
        # doğru aktarıldığını ve koruyucu maskelemeyi kapattığını test eder.

        # Gerçek proje verilerinden bağımsız geçici dosyalar oluşturulur.
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data.jsonl'
            output = Path(directory) / 'report.json'

            # Matematiksel doğrulamadan geçmeyen bir T.C. kimlik
            # numarası adayı içeren negatif test örneği hazırlanır.
            data.write_text(
                json.dumps(
                    {
                        'text': 'TC: 12345678901',
                        'split': 'test',
                        'entities': [],
                    }
                )
                + '\n',
                encoding='utf-8',
            )

            # Kural tabanlı değerlendirme --strict parametresiyle çalıştırılır.
            # Terminal çıktısı test sırasında gizlenir.
            with (
                patch(
                    'sys.argv',
                    [
                        'evaluate.py',
                        '--data',
                        str(data),
                        '--mode',
                        'rules',
                        '--strict',
                        '--output',
                        str(output),
                    ],
                ),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                main()

            # Oluşturulan JSON raporu okunur.
            report = json.loads(output.read_text(encoding='utf-8'))

            # Koruyucu modun devre dışı bırakıldığı doğrulanır.
            self.assertFalse(report['protective'])

            # Geçersiz T.C. kimlik numarası adayının yanlış pozitif
            # olarak tespit edilmediği kontrol edilir.
            self.assertEqual(report['per_label']['TC']['fp'], 0)


class PrivacyMetricTests(unittest.TestCase):
    # Ad soyadın yalnızca bir kısmı maskelenince kalan karakterler sızıntı sayılmalı.
    def test_partial_person_counts_leaked_characters_and_partial_match(self):
        text = 'Ben Ahmet Yılmaz, tel 0532 123 45 67.'
        gold = {(4, 16, 'PERSON'), (22, 36, 'PHONE')}
        pred = {(4, 9, 'PERSON'), (22, 36, 'PHONE'), (0, 3, 'PERSON')}
        record = document_record(text, gold, pred, ['PERSON', 'PHONE'], {'phenomenon': 'tek_ad'})
        # "Yılmaz" maskelenmedi; telefon boşlukları sayılmaz.
        self.assertEqual(record['leaked_chars'], 6)
        self.assertEqual(record['gold_chars'], 22)
        # "Ben" kişisel bilgi değil ama maskelendi.
        self.assertEqual(record['over_masked_chars'], 3)
        self.assertEqual(record['exact'], (1, 2, 1))
        self.assertEqual(record['partial'], (2, 1, 0))
        summary = privacy_summary([record])
        self.assertEqual(summary['leak_rate'], round(6 / 22, 4))
        self.assertEqual(summary['docs_with_leak'], 1)

    # Farklı etiketli çakışma kısmi eşleşme sayılmamalı; bir tahmin iki altın aralığı eşleyemez.
    def test_overlap_requires_same_label_and_is_one_to_one(self):
        gold = {(0, 5, 'PERSON'), (6, 11, 'PERSON')}
        self.assertEqual(overlap_true_positives(gold, {(0, 11, 'PERSON')}), 1)
        self.assertEqual(overlap_true_positives(gold, {(0, 5, 'PHONE')}), 0)

    # Kapsam dışı sınıfların kaçırılması sızıntı oranını etkilememeli.
    def test_leak_rate_uses_only_scope_labels(self):
        text = 'Ahmet 0532 123 45 67'
        record = document_record(text, {(0, 5, 'PERSON'), (6, 20, 'PHONE')}, {(6, 20, 'PHONE')}, ['PHONE'], {})
        self.assertEqual(record['leaked_chars'], 0)
        self.assertEqual(record['over_masked_chars'], 0)

    # Olgu alanı olan veride rapor grup bazında özet ve güven aralığı içermeli.
    def test_report_includes_privacy_groups_and_bootstrap(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data.jsonl'
            output = Path(directory) / 'report.json'
            rows = [
                {
                    'split': 'dev',
                    'phenomenon': 'telefon_bicim',
                    'genre': 'mesaj',
                    'text': 'Tel: 0532 123 45 67',
                    'entities': [{'start': 5, 'end': 19, 'label': 'PHONE'}],
                },
                {
                    'split': 'dev',
                    'phenomenon': 'negatif',
                    'genre': 'haber',
                    'text': 'Bugün hava güzel.',
                    'entities': [],
                },
            ]
            data.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows), encoding='utf-8')
            base = ['evaluate.py', '--data', str(data), '--split', 'dev', '--mode', 'rules', '--output', str(output)]
            with patch('sys.argv', base + ['--bootstrap', '50']), contextlib.redirect_stdout(io.StringIO()):
                main()
            report = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(report['privacy']['leak_rate'], 0.0)
            self.assertEqual(report['privacy']['over_mask_rate'], 0.0)
            self.assertEqual(report['partial_in_scope']['f1'], 1.0)
            self.assertEqual(set(report['by_group']['phenomenon']), {'telefon_bicim', 'negatif'})
            self.assertEqual(report['by_group']['genre']['mesaj']['exact_in_scope']['tp'], 1)
            self.assertEqual(report['bootstrap_95']['rounds'], 50)
            self.assertEqual(report['bootstrap_95']['leak_rate'], [0.0, 0.0])
            with patch('sys.argv', base + ['--bootstrap', '0']), contextlib.redirect_stdout(io.StringIO()):
                main()
            self.assertIsNone(json.loads(output.read_text(encoding='utf-8'))['bootstrap_95'])


# Dosya doğrudan çalıştırıldığında tanımlanan birim testleri başlatılır.
if __name__ == '__main__':
    unittest.main()
