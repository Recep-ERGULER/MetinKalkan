"""Yerel gerçek model testleri: METINKALKAN_TEST_NER=1 ile etkinleştirilir."""

import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from metinkalkan.detection.detector import mask
from metinkalkan.detection.ner_model import load_ner, predict
from metinkalkan.detection.person_guard import detect_entities


# Büyük yerel model normal test çalıştırmasına yük bindirmesin; açıkça etkinleştirilsin.
@unittest.skipUnless(os.environ.get('METINKALKAN_TEST_NER') == '1', 'Gerçek model testi isteğe bağlıdır.')
class RealModelTests(unittest.TestCase):
    # transformers pipeline türleri çok geniş tanımlı; testte dinamik nesne olarak ele al.
    ner: Any

    # Ağırlıkları sınıf başına bir kez yükle; iki senaryo aynı yerel modeli paylaşsın.
    @classmethod
    def setUpClass(cls):
        cls.ner = load_ner()

    def test_repeat_adverb_with_real_model(self):
        text = 'Ad Soyad: Ahmet Yılmaz.\nAhmet tekrar aradı.'
        entities, _ = detect_entities(text, predict(self.ner, text))
        self.assertEqual(mask(text, entities), 'Ad Soyad: [AD SOYAD].\n[AD SOYAD] tekrar aradı.')

    def test_long_text_keeps_predictions_at_both_ends(self):
        first = 'Ahmet Yılmaz'
        last = 'Mehmet Demir'
        text = first + ' ile görüştüm. ' + 'Toplantı yarın yapılacak. ' * 300
        text += last + ' ile görüştüm.'
        tokens = self.ner.tokenizer(text, truncation=False, add_special_tokens=False)['input_ids']
        # Örnek gerçekten birden fazla pencereyi aşmalı; kısa metin bu regresyonu yakalayamaz.
        self.assertGreater(len(tokens), 2 * self.ner.tokenizer.model_max_length)
        predictions: Any = predict(self.ner, text)
        for name, start in ((first, 0), (last, text.rindex(last))):
            with self.subTest(name=name):
                self.assertTrue(
                    any(
                        item['entity_group'] in ('PER', 'PERSON')
                        and item['start'] <= start
                        and item['end'] >= start + len(name)
                        for item in predictions
                    ),
                    'Gerçek model metnin bu ucundaki adı kaçırdı.',
                )
        entities, _ = detect_entities(text, predictions)
        output = mask(text, entities)
        self.assertTrue(output.startswith('[AD SOYAD] ile görüştüm.'))
        self.assertTrue(output.endswith('[AD SOYAD] ile görüştüm.'))


# Model yokken gösterilen yönerge, taşınan indirme betiğinin gerçek yolunu göstermeli.
class MissingModelMessageTests(unittest.TestCase):
    def test_missing_model_points_to_download_command(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch('metinkalkan.detection.ner_model.MODEL_DIR', Path(directory)),
        ):
            with self.assertRaises(RuntimeError) as raised:
                load_ner()
        self.assertIn('metinkalkan-download-model', str(raised.exception))
