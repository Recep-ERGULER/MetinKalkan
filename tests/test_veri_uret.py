import unittest
from collections import Counter
from itertools import combinations

from metinkalkan.detection.detector import valid_tc, valid_iban
from metinkalkan.evaluation.veri_uret import generate, NAMES, TEMPLATES


class SyntheticDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = generate()

    def test_reproducible_seed_and_counts(self):
        self.assertEqual(self.rows, generate(seed=42))
        self.assertNotEqual(generate(20, 42), generate(20, 43))
        self.assertEqual(Counter(row['split'] for row in self.rows),
                         {'train': 2100, 'dev': 450, 'test': 450})
        self.assertEqual(len({row['id'] for row in self.rows}), 3000)
        for count in (0, -1, 19, True):
            with self.subTest(count=count), self.assertRaises(ValueError):
                generate(count)

    # Bölümler arası ad/şablon ortaklığı değerlendirmeyi yapay biçimde kolaylaştırmamalıdır.
    def test_names_and_templates_are_separated(self):
        for left, right in combinations(NAMES, 2):
            self.assertFalse(set(NAMES[left]) & set(NAMES[right]))
            self.assertFalse(set(TEMPLATES[left]) & set(TEMPLATES[right]))

    # Altın etiketler metin dilimleriyle, geçerlilik bayrakları bağımsız doğrulayıcılarla sınanır.
    def test_all_spans_and_checksums_are_consistent(self):
        for row in self.rows:
            previous_end = 0
            for entity in row['entities']:
                start, end = entity['start'], entity['end']
                self.assertGreaterEqual(start, previous_end)
                self.assertGreater(end, start)
                self.assertEqual(row['text'][start:end], entity['text'])
                previous_end = end
                validator = {'TC': valid_tc, 'IBAN': valid_iban}.get(entity['label'])
                if validator:
                    self.assertEqual(validator(entity['text']),
                                     row['checksum_valid'][entity['label']])
            self.assertEqual(row['dataset_version'], 2)

    def test_each_split_has_diverse_positive_and_negative_examples(self):
        for split in NAMES:
            rows = [row for row in self.rows if row['split'] == split]
            self.assertEqual(sum(not row['entities'] for row in rows), len(rows) // 5)
            self.assertEqual(len({row['template_family'] for row in rows}),
                             len(TEMPLATES[split]) + 1)
            for label in ('TC', 'IBAN'):
                self.assertEqual({row['checksum_valid'][label] for row in rows
                                  if label in row['checksum_valid']}, {True, False})
                values = {entity['text'] for row in rows for entity in row['entities']
                          if entity['label'] == label}
                self.assertGreater(len(values), 20)
            self.assertTrue(any(sum(e['label'] == 'PERSON' for e in row['entities']) > 1
                                for row in rows))


if __name__ == '__main__':
    unittest.main()
