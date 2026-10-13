import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]

class AppTests(unittest.TestCase):
    def app(self):
        return AppTest.from_file(str(ROOT/'app.py')).run(timeout=30)

    def test_rule_flow_and_invalidation(self):
        at=self.app()
        self.assertEqual(len(at.exception),0)
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        at.text_area[0].set_value('Ahmet Yılmaz: a@example.com, 0555 123 45 67').run()
        next(b for b in at.button if b.label=='Bilgileri tespit et ve maskele').click().run()
        self.assertEqual(len(at.exception),0)
        self.assertIn('[E-POSTA]',at.code[0].value)
        self.assertIn('Ahmet Yılmaz',at.code[0].value)
        at.text_area[0].set_value('Yeni metin').run()
        self.assertEqual(len(at.code),0)

    def test_model_failure_blocks_partial_output(self):
        with patch('ner_model.load_ner', side_effect=RuntimeError('unavailable')):
            at=self.app()
            at.text_area[0].set_value('Ahmet Yılmaz: a@example.com').run()
            next(b for b in at.button if b.label=='Bilgileri tespit et ve maskele').click().run()
            self.assertTrue(any('Kişi adı modeli çalıştırılamadı' in x.value for x in at.error))
            self.assertEqual(len(at.code),0)

    def test_empty_input(self):
        at=self.app()
        next(b for b in at.button if b.label=='Bilgileri tespit et ve maskele').click().run()
        self.assertTrue(any('Önce bir metin' in x.value for x in at.warning))

    def test_clear(self):
        at=self.app()
        next(b for b in at.button if b.label=='Kurmaca örneği yükle').click().run()
        self.assertIn('Ahmet',at.text_area[0].value)
        next(b for b in at.button if b.label=='Metni ve sonucu temizle').click().run()
        self.assertEqual(at.text_area[0].value,'')

if __name__=='__main__':
    unittest.main()
