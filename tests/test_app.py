"""
Bu modül, Streamlit uygulamasının (app.py) kullanıcı arayüzü ve temel iş mantığını
otomatize edilmiş bir şekilde test etmek için yazılmıştır. Streamlit'in AppTest 
altyapısı kullanılarak uçtan uca (E2E) benzeri testler gerçekleştirilmektedir.
"""

import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

# Projenin kök dizinini dinamik olarak belirler. Bu sayede testler farklı 
# çalışma dizinlerinden çalıştırıldığında da 'src/metinkalkan/app.py' dosyasını doğru bulur.
ROOT=Path(__file__).resolve().parents[1]

class AppTests(unittest.TestCase):
    def app(self):
        """
        Her test için temiz ve izole bir Streamlit AppTest ortamı başlatır.
        Zaman aşımı (timeout) 30 saniye olarak ayarlanmıştır, böylece model 
        yükleme gibi uzun sürebilecek işlemlerin testi kilitlenmesi önlenir.
        """
        return AppTest.from_file(str(ROOT/'src'/'metinkalkan'/'app.py')).run(timeout=30)

    def test_rule_flow_and_invalidation(self):
        """
        'Yalnızca kurallar' (Regex tabanlı) modunun temel işleyişini test eder.
        Metin girilip işlem yapıldığında e-posta ve telefonun maskelendiğini,
        isimlerin ise bu modda maskelenmeden kaldığını doğrular. Ayrıca girdi 
        değiştiğinde eski sonucun ekrandan silindiğini (invalidation) kontrol eder.
        """
        at=self.app()
        # Uygulamanın başlangıcında herhangi bir hata/istisna olmadığını doğrula
        self.assertEqual(len(at.exception),0)
        
        # Yan menüden 'Yalnızca kurallar' modunu seç ve uygula
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        
        # Test metnini text_area bileşenine gir
        at.text_area[0].set_value('Ahmet Yılmaz: a@example.com, 0555 123 45 67').run()
        
        # Maskeleme işlemini başlatan butonu bul ve tıkla
        next(b for b in at.button if b.label=='Bilgileri tespit et ve maskele').click().run()
        
        self.assertEqual(len(at.exception),0)
        # İşlem sonrası ekranda girdi ve çıktı olmak üzere 2 text_area olmalı
        self.assertEqual(len(at.text_area), 2)
        
        # Çıktı metninde kural tabanlı maskelemelerin doğru yapıldığını kontrol et
        self.assertIn('[E-POSTA]', at.text_area[1].value)
        self.assertIn('[TELEFON]', at.text_area[1].value)
        # Sadece kural tabanlı çalıştığı için isim maskelenmeden kalmalıdır
        self.assertIn('Ahmet Yılmaz', at.text_area[1].value)
        
        # Kullanıcı metni değiştirdiğinde eski sonucun kaybolduğunu doğrula
        at.text_area[0].set_value('Yeni metin').run()
        self.assertEqual(len(at.text_area), 1)

    def test_model_failure_blocks_partial_output(self):
        """
        Yapay zeka (NER) modelinin yüklenememesi durumunda (Exception fırlattığında)
        sistemin nasıl davrandığını test eder. Uygulamanın çökmemesi, kullanıcıya 
        hata mesajı göstermesi ve eksik/hatalı bir maskeleme çıktısı vermemesi beklenir.
        """
        # load_ner fonksiyonunu taklit ederek (mock) kasıtlı olarak hata fırlat
        with patch('metinkalkan.detection.ner_model.load_ner', side_effect=RuntimeError('unavailable')):
            at=self.app()
            at.text_area[0].set_value('Ahmet Yılmaz: a@example.com').run()
            next(b for b in at.button if b.label=='Bilgileri tespit et ve maskele').click().run()
            
            # Ekranda hatanın kullanıcıya bildirildiğini doğrula
            self.assertTrue(any('Analiz tamamlanamadı' in x.value for x in at.error))
            # Hata olduğu için çıktı bileşeninin (ikinci text_area) oluşmadığını doğrula
            self.assertEqual(len(at.text_area), 1)

    def test_hybrid_uses_person_guard(self):
        """
        Hibrit (Kurallar + Model) modda NER modelinin kişileri başarıyla tespit 
        edip [AD SOYAD] etiketi ile değiştirdiğini test eder.
        """
        text = 'Ben Ahmet Yılmaz.'
        # Modelin döndüreceği tahmini (prediction) yapay olarak tanımla
        prediction = [{'entity_group': 'PER', 'start': 0, 'end': 3,
                       'score': 0.99}]
                       
        # Hem modelin yüklenmesini hem de tahmin üretmesini mock'la
        with (patch('metinkalkan.detection.ner_model.load_ner', return_value=object()),
              patch('metinkalkan.detection.ner_model.predict', return_value=prediction)):
            at = self.app()
            at.text_area[0].set_value(text).run()
            next(b for b in at.button
                 if b.label == 'Bilgileri tespit et ve maskele').click().run()
                 
            self.assertEqual(len(at.exception), 0)
            # Modelin 'PER' (Kişi) olarak işaretlediği yerin maskelendiğini doğrula
            self.assertEqual(at.text_area[1].value, 'Ben [AD SOYAD].')

    def test_empty_input(self):
        """
        Boş girdi ile işlem yapılmaya çalışıldığında uygulamanın hata vermek 
        yerine kullanıcıyı uyarmasını (warning) test eder. (Edge Case)
        """
        at=self.app()
        next(b for b in at.button if b.label=='Bilgileri tespit et ve maskele').click().run()
        self.assertTrue(any('Önce metin girin' in x.value for x in at.warning))

    def test_partial_apostrophized_person_and_repeat_in_hybrid_output(self):
        """
        Kesme işareti içeren karmaşık isimlerin (örn. O'Connor), metin içinde 
        tekrarlanan kelimelerin ve Regex tabanlı (Telefon, E-posta) maskelemelerin 
        aynı anda doğru ve uyumlu şekilde çalışıp çalışmadığını test eder.
        """
        text = (
            "O'Connor isimli danışman. O’Connor'ın raporunu gönderdim. "
            "Telefon: 0555 123 45 67 2026 yılında. E-posta: a@example.com"
        )
        
        # 'O'Connor' kelimesinin NER modeli tarafından kişi olarak algılandığını simüle et
        predictions = [{
            'entity_group': 'PER', 'start': 2, 'end': 8, 'score': 0.90,
        }]
        
        with (patch('metinkalkan.detection.ner_model.load_ner', return_value=object()),
              patch('metinkalkan.detection.ner_model.predict', return_value=predictions)):
            at = self.app()
            at.text_area[0].set_value(text).run()
            next(b for b in at.button
                 if b.label == 'Bilgileri tespit et ve maskele').click().run()
                 
            self.assertEqual(len(at.exception), 0)
            self.assertEqual(len(at.error), 0)
            
            # Hem kurallı (Regex) hem de model (NER) tabanlı maskelemenin, 
            # kesme işaretleri gibi zorlayıcı karakterlerde dahi metin bütünlüğünü 
            # bozmadan uygulandığını doğrula
            self.assertEqual(
                at.text_area[1].value,
                "[AD SOYAD] isimli danışman. [AD SOYAD]'ın raporunu gönderdim. "
                "Telefon: [TELEFON] 2026 yılında. E-posta: [E-POSTA]",
            )

    def test_clear(self):
        """
        Kullanıcı arayüzündeki yardımcı butonların ('Kurmaca örneği yükle' ve 
        'Metni ve sonucu temizle') işlevselliğini ve state (durum) sıfırlamasını test eder.
        """
        at=self.app()
        # Örnek metin yükleme butonuna tıkla ve metnin text_area'ya dolduğunu doğrula
        next(b for b in at.button if b.label=='Kurmaca örneği yükle').click().run()
        self.assertIn('Ahmet',at.text_area[0].value)
        
        # Temizle butonuna tıkla ve girdinin boş bir string'e döndüğünü doğrula
        next(b for b in at.button if b.label=='Metni ve sonucu temizle').click().run()
        self.assertEqual(at.text_area[0].value,'')

    def test_upload_docx_pdf_and_reject_unreadable_without_losing_text(self):
        from tests.test_document_import import docx_bytes, pdf_bytes
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        for filename, data, expected in (
            ('test.docx', docx_bytes(), 'Ayşe Şahin'),
            ('test.pdf', pdf_bytes(['deneme@example.com']), 'deneme@example.com'),
        ):
            at.file_uploader[0].set_value((filename, data, 'application/octet-stream')).run()
            next(b for b in at.button if b.label == 'Dosyadaki metni aktar').click().run()
            self.assertIn(expected, at.text_area[0].value)
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            self.assertIn('[E-POSTA]', at.text_area[1].value)
        original = at.text_area[0].value
        at.file_uploader[0].set_value(('empty.pdf', pdf_bytes(['']), 'application/pdf')).run()
        next(b for b in at.button if b.label == 'Dosyadaki metni aktar').click().run()
        self.assertEqual(at.text_area[0].value, original)
        self.assertTrue(any('OCR' in error.value for error in at.error))
        self.assertEqual(len(at.exception), 0)

    def test_clear_all_choices_and_undo(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        text = 'a@example.com 0555 123 45 67'
        at.text_area[0].set_value(text).run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        at.checkbox[0].uncheck().run()
        before = at.text_area[1].value
        next(b for b in at.button if b.label == 'Tüm seçimleri kaldır').click().run()
        self.assertEqual(at.text_area[1].value, text)
        self.assertFalse(any(box.value for box in at.checkbox))
        self.assertTrue(next(b for b in at.button if b.label == 'Tüm seçimleri kaldır').disabled)
        next(b for b in at.button if b.label == 'Son işlemi geri al').click().run()
        self.assertEqual(at.text_area[1].value, before)
        self.assertEqual([box.value for box in at.checkbox], [False, True])
        at.text_area[1].set_value('Elle düzenleme').run()
        self.assertTrue(next(b for b in at.button if b.label == 'Tüm seçimleri kaldır').disabled)
        self.assertEqual(len(at.exception), 0)

    def test_custom_masks_and_undo_preserve_output_and_choices(self):
        with patch('streamlit.download_button', return_value=False) as download:
            at = self.app()
            at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
            at.text_area[0].set_value('Kod ALFA ve ALFA. a@example.com').run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            self.assertTrue(next(b for b in at.button if b.label == 'Son işlemi geri al').disabled)
            at.text_input[0].set_value('ALFA').run()
            next(w for w in at.selectbox if w.label == 'Bilgi türü').set_value('CUSTOM').run()
            next(w for w in at.multiselect if w.label == 'Gizlenecek konumlar').set_value([4, 12]).run()
            next(b for b in at.button if b.label == 'Seçilen alanları maskele').click().run()
            self.assertEqual(at.text_area[1].value, 'Kod [ÖZEL BİLGİ] ve [ÖZEL BİLGİ]. [E-POSTA]')
            at.checkbox[0].uncheck().run()
            next(b for b in at.button if b.label == 'Kaldır').click().run()
            self.assertEqual(at.text_area[1].value, 'Kod ALFA ve [ÖZEL BİLGİ]. a@example.com')
            next(b for b in at.button if b.label == 'Son işlemi geri al').click().run()
            self.assertEqual(at.text_area[1].value, 'Kod [ÖZEL BİLGİ] ve [ÖZEL BİLGİ]. a@example.com')
            self.assertFalse(at.checkbox[0].value)
            next(b for b in at.button if b.label == 'Son işlemi geri al').click().run()
            self.assertTrue(at.checkbox[0].value)
            next(b for b in at.button if b.label == 'Son işlemi geri al').click().run()
            self.assertEqual(at.text_area[1].value, 'Kod ALFA ve ALFA. [E-POSTA]')
            self.assertEqual(len(at.checkbox), 1)
            self.assertTrue(next(b for b in at.button if b.label == 'Son işlemi geri al').disabled)
            self.assertEqual(download.call_args.kwargs['data'].decode('utf-8-sig'), at.text_area[1].value)
            self.assertEqual(len(at.exception), 0)

    def test_undo_numbering_protects_edits_and_resets_on_new_analysis(self):
        with (patch('metinkalkan.detection.ner_model.load_ner', return_value=object()),
              patch('metinkalkan.detection.ner_model.predict', return_value=[])):
            at = self.app()
            at.text_area[0].set_value('Ad: Ahmet Yılmaz.').run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            next(w for w in at.toggle if w.label == 'Kişileri numaralandır').set_value(True).run()
            self.assertEqual(at.text_area[1].value, 'Ad: [KİŞİ_1].')
            at.text_area[1].set_value('Elle düzenleme').run()
            self.assertTrue(next(b for b in at.button if b.label == 'Son işlemi geri al').disabled)
            next(b for b in at.button if b.label == 'Elle düzeltmeleri sıfırla ve seçimlere dön').click().run()
            next(b for b in at.button if b.label == 'Son işlemi geri al').click().run()
            self.assertEqual(at.text_area[1].value, 'Ad: [AD SOYAD].')
            self.assertFalse(next(w for w in at.toggle if w.label == 'Kişileri numaralandır').value)
            at.checkbox[0].uncheck().run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            self.assertTrue(next(b for b in at.button if b.label == 'Son işlemi geri al').disabled)
            self.assertEqual(at.text_area[1].value, 'Ad: [AD SOYAD].')
            self.assertEqual(len(at.exception), 0)

    def test_numbered_people_update_selection_and_download(self):
        with (patch('metinkalkan.detection.ner_model.load_ner', return_value=object()),
              patch('metinkalkan.detection.ner_model.predict', return_value=[]),
              patch('streamlit.download_button', return_value=False) as download):
            at = self.app()
            at.text_area[0].set_value('Ad: Ahmet Yılmaz. Ad: Selin Aydın. Ahmet Yılmaz aradı.').run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            next(w for w in at.toggle if w.label == 'Kişileri numaralandır').set_value(True).run()
            self.assertEqual(at.text_area[1].value,
                             'Ad: [KİŞİ_1]. Ad: [KİŞİ_2]. [KİŞİ_1] aradı.')
            at.checkbox[0].uncheck().run()
            self.assertEqual(at.text_area[1].value,
                             'Ad: Ahmet Yılmaz. Ad: [KİŞİ_2]. [KİŞİ_1] aradı.')
            self.assertEqual(download.call_args.kwargs['data'].decode('utf-8-sig'), at.text_area[1].value)
            at.text_area[1].set_value('Elle düzenleme').run()
            self.assertTrue(next(w for w in at.toggle if w.label == 'Kişileri numaralandır').disabled)
            next(b for b in at.button if b.label == 'Elle düzeltmeleri sıfırla ve seçimlere dön').click().run()
            next(w for w in at.toggle if w.label == 'Kişileri numaralandır').set_value(False).run()
            self.assertEqual(at.text_area[1].value,
                             'Ad: Ahmet Yılmaz. Ad: [AD SOYAD]. [AD SOYAD] aradı.')
            self.assertEqual(len(at.exception), 0)

    def test_individual_mask_choices_update_output_highlights_and_download(self):
        with patch('streamlit.download_button', return_value=False) as download:
            at = self.app()
            at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
            at.text_area[0].set_value('a@example.com ve a@example.com').run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            self.assertEqual(at.text_area[1].value, '[E-POSTA] ve [E-POSTA]')
            at.checkbox[0].uncheck().run()
            self.assertEqual(at.text_area[1].value, 'a@example.com ve [E-POSTA]')
            self.assertEqual(download.call_args.kwargs['data'].decode('utf-8-sig'),
                             at.text_area[1].value)
            highlighted = next(item.value for item in at.markdown if '<mark>' in item.value)
            self.assertEqual(highlighted.count('<mark>'), 1)
            at.checkbox[1].uncheck().run()
            self.assertEqual(at.text_area[1].value, 'a@example.com ve a@example.com')
            self.assertFalse(any('<mark>' in item.value for item in at.markdown))
            at.checkbox[0].check().run()
            self.assertEqual(at.text_area[1].value, '[E-POSTA] ve a@example.com')
            self.assertEqual(len(at.exception), 0)

    def test_manual_edits_lock_choices_until_explicit_reset(self):
        with patch('streamlit.download_button', return_value=False) as download:
            at = self.app()
            at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
            at.text_area[0].set_value('a@example.com ve 0555 123 45 67').run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            at.checkbox[0].uncheck().run()
            expected = at.text_area[1].value
            at.text_area[1].set_value('Elle düzeltilmiş çıktı').run()
            self.assertTrue(all(box.disabled for box in at.checkbox))
            self.assertEqual(download.call_args.kwargs['data'].decode('utf-8-sig'),
                             'Elle düzeltilmiş çıktı')
            at.run()
            self.assertEqual(at.text_area[1].value, 'Elle düzeltilmiş çıktı')
            next(b for b in at.button if b.label == 'Elle düzeltmeleri sıfırla ve seçimlere dön').click().run()
            self.assertEqual(at.text_area[1].value, expected)
            self.assertFalse(any(box.disabled for box in at.checkbox))
            self.assertFalse(at.checkbox[0].value)
            at.checkbox[0].check().run()
            self.assertEqual(at.text_area[1].value, '[E-POSTA] ve [TELEFON]')
            self.assertEqual(len(at.exception), 0)

    def test_new_analysis_resets_individual_choices(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        at.text_area[0].set_value('a@example.com').run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        at.checkbox[0].uncheck().run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        self.assertTrue(at.checkbox[0].value)
        self.assertEqual(at.text_area[1].value, '[E-POSTA]')
        at.text_area[0].set_value('Kişisel bilgi yok.').run()
        self.assertEqual(len(at.checkbox), 0)
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        self.assertEqual(at.text_area[1].value, 'Kişisel bilgi yok.')
        self.assertEqual(len(at.exception), 0)

    def test_clear_removes_upload_and_allows_same_file_again(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        upload = ('ornek.txt', 'İletişim: a@example.com'.encode('utf-8'), 'text/plain')
        at.file_uploader[0].set_value(upload).run()
        next(b for b in at.button if b.label == 'Dosyadaki metni aktar').click().run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        self.assertIn('[E-POSTA]', at.text_area[1].value)
        at.text_area[1].set_value('Elle düzenlenen çıktı').run()

        next(b for b in at.button if b.label == 'Metni ve sonucu temizle').click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.text_area[0].value, '')
        self.assertEqual(len(at.text_area), 1)
        self.assertIsNone(at.file_uploader[0].value)
        self.assertTrue(next(b for b in at.button if b.label == 'Dosyadaki metni aktar').disabled)
        self.assertNotIn('result', at.session_state)
        self.assertNotIn('reviewed_output', at.session_state)

        at.file_uploader[0].set_value(upload).run()
        next(b for b in at.button if b.label == 'Dosyadaki metni aktar').click().run()
        self.assertEqual(at.text_area[0].value, 'İletişim: a@example.com')
        self.assertEqual(len(at.exception), 0)

    def test_manual_mask_selected_occurrence_and_download(self):
        with patch('streamlit.download_button', return_value=False) as download:
            at = self.app()
            at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
            text = 'Ahmet geldi. Ahmet aradı. a@example.com'
            at.text_area[0].set_value(text).run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            at.checkbox[0].uncheck().run()
            at.text_input[0].set_value('Ahmet').run()
            next(w for w in at.multiselect if w.label == 'Gizlenecek konumlar').set_value([13]).run()
            next(b for b in at.button if b.label == 'Seçilen alanları maskele').click().run()
            expected = 'Ahmet geldi. [AD SOYAD] aradı. a@example.com'
            self.assertEqual(at.text_area[1].value, expected)
            self.assertFalse(at.checkbox[0].value)
            self.assertEqual(download.call_args.kwargs['data'].decode('utf-8-sig'), expected)
            highlighted = next(item.value for item in at.markdown if '<mark>' in item.value)
            self.assertIn('Ahmet geldi. <mark>Ahmet</mark>', highlighted)
            at.checkbox[1].uncheck().run()
            self.assertEqual(at.text_area[1].value, text)
            self.assertEqual(len(at.exception), 0)

    # Ortadan alan silinince komşu satırların seçimleri korunmalı; indis kayması olmamalıdır.
    def test_remove_manual_mask_preserves_other_choices_and_can_readd(self):
        with patch('streamlit.download_button', return_value=False) as download:
            at = self.app()
            at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
            text = 'a@example.com ALFA BETA GAMA'
            at.text_area[0].set_value(text).run()
            next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
            at.checkbox[0].uncheck().run()
            for phrase in ('ALFA', 'BETA', 'GAMA'):
                at.text_input[0].set_value(phrase).run()
                next(w for w in at.multiselect if w.label == 'Gizlenecek konumlar').set_value([text.index(phrase)]).run()
                next(b for b in at.button if b.label == 'Seçilen alanları maskele').click().run()
            at.checkbox[2].uncheck().run()
            manual_panel = next(e for e in at.expander if e.label == 'Kaçırılan bilgiyi elle maskele')
            self.assertEqual(len([b for b in manual_panel.button if b.label == 'Kaldır']), 3)
            next(b for b in manual_panel.button if b.label == 'Kaldır').click().run()
            self.assertEqual(at.text_area[1].value, 'a@example.com ALFA BETA [AD SOYAD]')
            self.assertEqual([box.value for box in at.checkbox], [False, False, True])
            self.assertEqual(download.call_args.kwargs['data'].decode('utf-8-sig'), at.text_area[1].value)
            at.text_input[0].set_value('ALFA').run()
            next(w for w in at.multiselect if w.label == 'Gizlenecek konumlar').set_value([text.index('ALFA')]).run()
            next(b for b in at.button if b.label == 'Seçilen alanları maskele').click().run()
            self.assertEqual(at.text_area[1].value, 'a@example.com [AD SOYAD] BETA [AD SOYAD]')
            self.assertEqual(len(at.exception), 0)

    def test_remove_last_manual_mask_and_protect_edited_output(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        at.text_area[0].set_value('Yanlış sözcük.').run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        at.text_input[0].set_value('Yanlış').run()
        next(w for w in at.multiselect if w.label == 'Gizlenecek konumlar').set_value([0]).run()
        next(b for b in at.button if b.label == 'Seçilen alanları maskele').click().run()
        self.assertEqual(at.text_area[1].value, '[AD SOYAD] sözcük.')
        at.text_area[1].set_value('Düzeltilmiş metin').run()
        self.assertTrue(next(b for b in at.button if b.label == 'Kaldır').disabled)
        self.assertEqual(at.text_area[1].value, 'Düzeltilmiş metin')
        next(b for b in at.button if b.label == 'Elle düzeltmeleri sıfırla ve seçimlere dön').click().run()
        next(b for b in at.button if b.label == 'Kaldır').click().run()
        self.assertEqual(at.text_area[1].value, 'Yanlış sözcük.')
        self.assertEqual(len(at.checkbox), 0)
        self.assertFalse(any('<mark>' in item.value for item in at.markdown))
        self.assertEqual(len(at.exception), 0)

    # A+B gibi girdiler regex değil düz metin olarak aranmalı; tekrarlar ayrı seçilebilmelidir.
    def test_manual_mask_without_detections_and_literal_search(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        text = 'Kod A+B. Yeniden A+B.'
        at.text_area[0].set_value(text).run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        at.text_area[1].set_value('Elle düzenleme').run()
        self.assertTrue(at.text_input[0].disabled)
        next(b for b in at.button if b.label == 'Elle düzeltmeleri sıfırla ve seçimlere dön').click().run()
        at.text_input[0].set_value('A+B').run()
        next(w for w in at.multiselect if w.label == 'Gizlenecek konumlar').set_value([4, 17]).run()
        next(b for b in at.button if b.label == 'Seçilen alanları maskele').click().run()
        self.assertEqual(at.text_area[1].value, 'Kod [AD SOYAD]. Yeniden [AD SOYAD].')
        self.assertEqual(len(at.checkbox), 2)
        self.assertTrue(next(b for b in at.button if b.label == 'Seçilen alanları maskele').disabled)
        at.text_input[0].set_value('bulunmayan ifade').run()
        self.assertTrue(any('bulunamadı' in item.value for item in at.info))
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        self.assertEqual(len(at.checkbox), 0)
        self.assertEqual(at.text_input[0].value, '')
        self.assertEqual(at.text_area[1].value, text)
        self.assertEqual(len(at.exception), 0)

    # Vurgu paneli boş satırlardan sonra da metni Markdown olarak yorumlamamalı.
    def test_highlight_panel_keeps_markdown_characters_literal(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        at.text_area[0].set_value('Tel: 0555 123 45 67\n\n# Başlık\n\n*yıldız* [bağ](http://example.com) <b>x</b>').run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        highlighted = next(item.value for item in at.markdown if '<mark>' in item.value)
        self.assertNotIn('\n', highlighted)
        self.assertIn('<mark>0555 123 45 67</mark><br><br># Başlık<br><br>*yıldız* [bağ](http://example.com) &lt;b&gt;x&lt;/b&gt;', highlighted)
        self.assertEqual(len(at.exception), 0)

    # Sonuç silindikten sonra ekranda kalan eski widget'ların callback'leri çökmemeli.
    def test_stale_widget_callbacks_without_result_do_not_crash(self):
        at = self.app()
        at.sidebar.radio[0].set_value('Yalnızca kurallar').run()
        at.text_area[0].set_value('a@example.com 0555 123 45 67').run()
        next(b for b in at.button if b.label == 'Bilgileri tespit et ve maskele').click().run()
        self.assertEqual(len(at.checkbox), 2)
        # Analiz sürerken sonucun kaldırılmış olduğu ana benzet.
        del at.session_state['result']
        at.checkbox[0].uncheck().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.checkbox), 0)
        self.assertEqual(len(at.text_area), 1)

if __name__=='__main__':
    # Modül doğrudan çalıştırıldığında testleri başlatır
    unittest.main()
