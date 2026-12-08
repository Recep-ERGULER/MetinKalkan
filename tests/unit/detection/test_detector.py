import unittest

# Kişisel bilgi tespiti, doğrulama, maskeleme ve NER çıktılarının
# işlenmesinde kullanılan fonksiyonları içe aktarır.
from metinkalkan.detection.detector import (
    Entity,
    detect_rules,
    from_ner,
    mask,
    numbered_person_labels,
    resolve,
    valid_iban,
    valid_tc,
)


# Kural tabanlı kişisel bilgi tespit sisteminin doğruluğunu
# kontrol etmek amacıyla birim testleri tanımlanır.
class DetectorTests(unittest.TestCase):
    def test_incomplete_identifiers_keep_following_year_or_amount(self):
        for value, label in (
            ('TC: 1234567', 'TC KİMLİK'),
            ('IBAN: TR00 0000 00', 'IBAN'),
            ('IBAN: TR00 0000 0000 0000 0000 000', 'IBAN'),
        ):
            for suffix in ('2026 yılında.', '3200 TL ödendi.'):
                text = f'{value} {suffix}'
                with self.subTest(text=text):
                    prefix = text.split(':')[0]
                    self.assertEqual(mask(text, self.detect(text)), f'{prefix}: [{label}] {suffix}')
                    self.assertEqual(mask(text, self.detect(text, False)), text)

    def test_complete_grouped_identifiers_are_not_shortened(self):
        for value in ('123 456 789 01', '123 456 789 50'):
            text = f'TC: {value} yılında kaydedildi.'
            self.assertEqual(mask(text, self.detect(text)), 'TC: [TC KİMLİK] yılında kaydedildi.')
        text = 'IBAN: TR00 0000 0000 0000 0000 0000 00 TL'
        self.assertEqual(mask(text, self.detect(text)), 'IBAN: [IBAN] TL')
        # Gruplanmış 11 haneli aday, ardından tutar birimi gelse de bölünmez.
        text = 'TC: 1234 5678 901 TL'
        self.assertEqual(mask(text, self.detect(text)), 'TC: [TC KİMLİK] TL')

    # Ad varyantları birleşirken kısa adlar ayrı kalmalı ve eski kişi numaraları korunmalıdır.
    def test_numbered_people_share_exact_names_not_short_names(self):
        text = 'Ahmet Yılmaz; ahmet  yılmaz; Ahmet; Selin Aydın; a@example.com'
        values = [
            ('Ahmet Yılmaz', 'PERSON'),
            ('ahmet  yılmaz', 'PERSON'),
            ('Ahmet', 'PERSON'),
            ('Selin Aydın', 'PERSON'),
            ('a@example.com', 'EMAIL'),
        ]
        entities = []
        cursor = 0
        for value, label in values:
            start = text.index(value, cursor)
            entities.append(Entity(start, start + len(value), label, 'test'))
            cursor = start + len(value)
        aliases = numbered_person_labels(text, entities)
        self.assertEqual(mask(text, entities, aliases), '[KİŞİ_1]; [KİŞİ_1]; [KİŞİ_2]; [KİŞİ_3]; [E-POSTA]')
        remaining = entities[2:]
        self.assertEqual(numbered_person_labels(text, remaining, aliases), aliases)
        self.assertIn('[KİŞİ_3]', mask(text, remaining, aliases))
        self.assertNotIn('KİŞİ_', mask(text, entities))

    def detect(self, text, protective=True):
        # Metindeki kişisel bilgileri kurallarla tespit eder.
        # Çakışan tespitleri düzenleyerek sonuçları döndürür.
        return resolve(detect_rules(text, protective), len(text))

    def test_phone_variants(self):
        # Farklı biçimlerde yazılmış geçerli telefon numaralarının
        # aynı maskeleme etiketiyle gizlendiğini doğrular.
        for value in ['0555 123 45 67', '+90 (555) 123-45-67', '0090 555 123 4567', '5551234567', '0212 123 45 67']:
            with self.subTest(value=value):
                self.assertEqual(mask(value, self.detect(value)), '[TELEFON]')

    def test_parenthesized_area_code_keeps_parentheses_balanced(self):
        # "(0212)" yazımında açılış parantezi maskenin dışında kalmamalı;
        # kapanışı olmayan bir parantez ise metne ait olduğu için korunur.
        for text, expected in (
            ('(0212) 555 12 34', '[TELEFON]'),
            ('Tel: (0532) 111 22 33.', 'Tel: [TELEFON].'),
            ('Not (0555 123 45 67 yeni numara)', 'Not ([TELEFON] yeni numara)'),
        ):
            with self.subTest(text=text):
                self.assertEqual(mask(text, self.detect(text)), expected)

    def test_phone_followed_by_another_number(self):
        # Telefon numarasından sonra gelen yıl veya diğer sayıların
        # yanlışlıkla telefon numarasına dahil edilmesini kontrol eder.
        # Harf-rakam karışıklıkları ve ardışık telefonlar da test edilir.
        for text, expected in [
            ('Beni 0555 123 45 67 2026 yılında ara.', 'Beni [TELEFON] 2026 yılında ara.'),
            ('Telefon: 0555 123 45 67 2026 yılında.', 'Telefon: [TELEFON] 2026 yılında.'),
            ('Beni 0555 123 45 67, 2026 yılında ara.', 'Beni [TELEFON], 2026 yılında ara.'),
            ('Tel: O555 123 45 6l 2026 yılında.', 'Tel: [TELEFON] 2026 yılında.'),
            ('Telefon: 0555 123 456 2026 yılında.', 'Telefon: [TELEFON] 2026 yılında.'),
            ('Tel: O555 123 456 2026 yılında.', 'Tel: [TELEFON] 2026 yılında.'),
            ('Tel: 0555 123 45 67 0212 456 78 90', 'Tel: [TELEFON] [TELEFON]'),
        ]:
            with self.subTest(text=text):
                self.assertEqual(mask(text, self.detect(text)), expected)

    def test_phone_context_needs_plausible_length(self):
        # Telefon etiketi bulunsa bile normal yılların veya çok kısa
        # sayı dizilerinin telefon olarak algılanmamasını doğrular.
        self.assertEqual(self.detect('Telefon: 2026 yılında değişti.'), [])
        self.assertEqual(self.detect('Tel: 20O6 yılında değişti.'), [])

        # Eksik ancak telefon bağlamında bulunan numaranın
        # koruyucu tespit yaklaşımıyla maskelenmesini kontrol eder.
        self.assertEqual(
            mask('Telefon: 0555 123 456', self.detect('Telefon: 0555 123 456')),
            'Telefon: [TELEFON]',
        )

        # Sipariş numarası bağlamındaki sayıların yanlışlıkla
        # telefon olarak değerlendirilmemesini kontrol eder.
        self.assertEqual(self.detect('Sipariş numarası: 0555 123 45 67'), [])

    def test_email_punctuation(self):
        # E-posta adresinden sonra gelen noktalama işaretlerinin
        # maskeleme aralığına dahil edilmediğini doğrular.
        self.assertEqual(
            mask('Mail: a.b+demo@example.com.', self.detect('Mail: a.b+demo@example.com.')), 'Mail: [E-POSTA].'
        )

    def test_email_contains_phone(self):
        # E-posta adresinin kullanıcı adında telefon numarasına
        # benzeyen rakamlar bulunsa bile bütün olarak maskelenmesini test eder.
        text = '05551234567@example.com'
        self.assertEqual(mask(text, self.detect(text)), '[E-POSTA]')

    def test_tc_context(self):
        # T.C. kimlik numarasına benzeyen sayıların bağlamına göre
        # değerlendirilmesini ve sipariş numaralarıyla karıştırılmamasını kontrol eder.
        self.assertEqual([e.label for e in self.detect('T.C. kimlik numaram: 12345678901')], ['TC'])
        self.assertEqual(self.detect('Sipariş numaram: 12345678901'), [])

    def test_record_numbers_are_not_phone_or_tc(self):
        # Kayıt/müşteri numaraları telefon veya kimlik biçimine benzese de
        # bağlamları kişisel bilgi olmadığını gösterir. Değerler kurmacadır.
        for text in [
            'Müşteri no: 5123456789',
            'MÜŞTERİ NO: 5123456789',
            'Müşteri numaranız 10000000146 olarak tanımlandı.',
            'Abone numarası 5123456789 olarak güncellendi.',
            'Poliçe no: 10000000146',
            'Sözleşme numarası: 5123456789',
            'Barkod: 5123456789',
            'Ürün barkodu 10000000146',
            'Sicil no 5123456789',
            'Hasta protokol no: 5123456789',
            'Sınav aday numarası: 5123456789',
            'Öğrenci no: 10000000146',
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.detect(text), [])

        # Telefon ve kimlik bağlamları etkilenmemelidir.
        self.assertEqual([e.label for e in self.detect('Telefon: 5123456789')], ['PHONE'])
        self.assertEqual([e.label for e in self.detect('Hasta yakını telefonu: 0532 123 45 67')], ['PHONE'])
        self.assertEqual([e.label for e in self.detect('T.C. kimlik no: 10000000146')], ['TC'])

    def test_tc_strict(self):
        # Matematiksel doğrulama koşullarını sağlamayan
        # T.C. kimlik numarası adaylarının reddedildiğini doğrular.
        self.assertFalse(valid_tc('12345678901'))
        self.assertEqual(self.detect('TC: 12345678901', False), [])

        # Kontrol basamakları hesaplanarak matematiksel açıdan
        # geçerli bir test numarası oluşturulur.
        base = '123456789'
        nums = list(map(int, base))
        d10 = (7 * sum(nums[::2]) - sum(nums[1::2])) % 10
        tc = base + str(d10) + str((sum(nums) + d10) % 10)

        # Oluşturulan test numarasının sıkı doğrulama modunda
        # geçerli T.C. kimlik adayı olarak algılanması beklenir.
        self.assertTrue(valid_tc(tc))
        self.assertEqual([e.label for e in self.detect(tc, False)], ['TC'])

    def test_iban(self):
        # IBAN doğrulama algoritmasına uygun kontrol basamakları
        # hesaplanarak test amacıyla bir IBAN değeri oluşturulur.
        bban = '0000000000000000000000'
        check = 98 - int(bban + '292700') % 97
        value = 'TR' + f'{check:02}' + bban

        # Matematiksel doğrulamadan geçen IBAN'ın tespit edilerek
        # doğru etiketle maskelenmesini kontrol eder.
        self.assertTrue(valid_iban(value))
        self.assertEqual(mask(value, self.detect(value)), '[IBAN]')

        # Kontrol basamakları geçersiz olan IBAN adayının
        # koruyucu modda maskelenmesi, sıkı modda reddedilmesi test edilir.
        text = 'IBAN: TR00 0000 0000 0000 0000 0000 00.'
        self.assertEqual(mask(text, self.detect(text)), 'IBAN: [IBAN].')
        self.assertEqual(self.detect(text, False), [])

    def test_long_numbers_not_phone(self):
        # Telefon uzunluğunu aşan sayı dizilerinin
        # yanlışlıkla telefon numarası olarak tespit edilmesini önler.
        self.assertEqual(self.detect('990555123456799'), [])

    def test_tc_followed_by_another_number(self):
        for value in ('12345678901', '123 456 789 01', '234 567 890 12'):
            for suffix in ('2026 yılında kaydedildi.', '1500 TL ödendi.', '0555 123 45 67'):
                text = f'TC: {value} {suffix}'
                expected_tail = '[TELEFON]' if suffix.startswith('0555') else suffix
                with self.subTest(text=text):
                    self.assertEqual(mask(text, self.detect(text)), f'TC: [TC KİMLİK] {expected_tail}')

        valid = '12345678950'
        self.assertTrue(valid_tc(valid))
        for prefix in ('TC: ', ''):
            text = f'{prefix}{valid} 2026 yılında.'
            self.assertEqual(mask(text, self.detect(text, False)), f'{prefix}[TC KİMLİK] 2026 yılında.')
        text = 'TC: 12345678901 2026 yılında.'
        self.assertEqual(mask(text, self.detect(text, False)), text)

    def test_iban_followed_by_another_number(self):
        bban = '0' * 22
        valid = 'TR' + f'{98 - int(bban + "292700") % 97:02}' + bban
        for value, protective in ((valid, False), ('TR' + '0' * 24, True)):
            for formatted in (value, ' '.join(value[i : i + 4] for i in range(0, len(value), 4))):
                for prefix in ('', 'IBAN: '):
                    for suffix in ('2026 yılında.', '1500 TL.', '0555 123 45 67'):
                        text = f'{prefix}{formatted} {suffix}'
                        tail = '[TELEFON]' if suffix.startswith('0555') else suffix
                        with self.subTest(text=text, protective=protective):
                            self.assertEqual(mask(text, self.detect(text, protective)), f'{prefix}[IBAN] {tail}')

    def test_number_boundaries_preserve_existing_candidates(self):
        for text, expected in (
            ('TC: 1234567', 'TC: [TC KİMLİK]'),
            ('IBAN: TR00 0000 00', 'IBAN: [IBAN]'),
            ('Sipariş numarası: 12345678950 2026', 'Sipariş numarası: 12345678950 2026'),
        ):
            self.assertEqual(mask(text, self.detect(text)), expected)
        for text in ('TR' + '0' * 28, '123456789502026'):
            self.assertEqual(self.detect(text, False), [])

    def test_negative(self):
        # Kişisel bilgi içermeyen normal bir cümlede
        # yanlış pozitif tespit yapılmadığını kontrol eder.
        self.assertEqual(self.detect('Deniz bugün dalgalı. Toplantı saat 14.30.'), [])

    def test_mask_offsets_and_repeat(self):
        # Aynı e-posta adresinin metinde birden fazla kez
        # geçmesi durumunda bütün tekrarların maskelenmesini doğrular.
        # Karakter konumlarının doğru hesaplanması da test edilir.
        text = 'İletişim: a@example.com ve a@example.com; teşekkürler.'
        self.assertEqual(mask(text, self.detect(text)), 'İletişim: [E-POSTA] ve [E-POSTA]; teşekkürler.')

    def test_union_no_tail_leak(self):
        # Birbiriyle örtüşen farklı türdeki kişisel bilgi
        # aralıklarının tek bir maskeleme alanında birleştirilmesini kontrol eder.
        # Böylece çakışma nedeniyle metin parçasının açıkta kalması önlenir.
        self.assertEqual(
            mask('abcdefghij', [Entity(0, 6, 'EMAIL', 'test'), Entity(4, 10, 'PERSON', 'test')]), '[E-POSTA]'
        )

    def test_selection(self):
        # Kullanıcının yalnızca belirli kişisel bilgi türlerini
        # maskelemek istemesi durumunda seçili etiketin uygulanmasını doğrular.
        text = 'a@example.com 05551234567'
        self.assertEqual(mask(text, resolve(detect_rules(text), len(text), ['EMAIL'])), '[E-POSTA] 05551234567')

    def test_model_adapter_suffix(self):
        # NER modelinin kişi adıyla birlikte Türkçe ekini de
        # işaretlemesi durumunda ekin maskeleme dışında kalmasını test eder.
        text = "Ahmet Yılmaz'a iletin."
        found = from_ner(text, [{'entity_group': 'PER', 'start': 0, 'end': 14, 'score': 0.99}])
        self.assertEqual(mask(text, found), "[AD SOYAD]'a iletin.")

    def test_model_threshold_and_org(self):
        # Güven eşiğinin altında kalan kişi adı tahminlerinin
        # ve PERSON dışında etiketlenen kurum tahminlerinin
        # kişi adı olarak kabul edilmediğini doğrular.
        pred = [
            {'entity_group': 'PER', 'start': 0, 'end': 5, 'score': 0.2},
            {'entity_group': 'ORG', 'start': 0, 'end': 5, 'score': 0.99},
        ]
        self.assertEqual(from_ner('Deniz', pred), [])


# Bu dosya doğrudan çalıştırıldığında bütün birim testlerini başlatır.
if __name__ == '__main__':
    unittest.main()
