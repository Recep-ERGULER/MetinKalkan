import unittest
from detector import Entity, detect_rules, from_ner, mask, resolve, valid_iban, valid_tc

class DetectorTests(unittest.TestCase):
    def detect(self, text, protective=True):
        return resolve(detect_rules(text, protective), len(text))

    def test_phone_variants(self):
        for value in ['0555 123 45 67', '+90 (555) 123-45-67', '0090 555 123 4567', '5551234567', '0212 123 45 67']:
            with self.subTest(value=value):
                self.assertEqual(mask(value, self.detect(value)), '[TELEFON]')

    def test_email_punctuation(self):
        self.assertEqual(mask('Mail: a.b+demo@example.com.', self.detect('Mail: a.b+demo@example.com.')), 'Mail: [E-POSTA].')

    def test_email_contains_phone(self):
        text = '05551234567@example.com'
        self.assertEqual(mask(text, self.detect(text)), '[E-POSTA]')

    def test_tc_context(self):
        self.assertEqual([e.label for e in self.detect('T.C. kimlik numaram: 12345678901')], ['TC'])
        self.assertEqual(self.detect('Sipariş numaram: 12345678901'), [])

    def test_tc_strict(self):
        self.assertFalse(valid_tc('12345678901'))
        self.assertEqual(self.detect('TC: 12345678901', False), [])
        base = '123456789'
        nums = list(map(int, base))
        d10 = (7*sum(nums[::2])-sum(nums[1::2]))%10
        tc = base + str(d10) + str((sum(nums)+d10)%10)
        self.assertTrue(valid_tc(tc))
        self.assertEqual([e.label for e in self.detect(tc, False)], ['TC'])

    def test_iban(self):
        bban = '0000000000000000000000'
        check = 98-int(bban+'292700')%97
        value = 'TR'+f'{check:02}'+bban
        self.assertTrue(valid_iban(value))
        self.assertEqual(mask(value, self.detect(value)), '[IBAN]')
        text = 'IBAN: TR00 0000 0000 0000 0000 0000 00.'
        self.assertEqual(mask(text, self.detect(text)), 'IBAN: [IBAN].')
        self.assertEqual(self.detect(text, False), [])

    def test_long_numbers_not_phone(self):
        self.assertEqual(self.detect('990555123456799'), [])

    def test_negative(self):
        self.assertEqual(self.detect('Deniz bugün dalgalı. Toplantı saat 14.30.'), [])

    def test_mask_offsets_and_repeat(self):
        text = 'İletişim: a@example.com ve a@example.com; teşekkürler.'
        self.assertEqual(mask(text, self.detect(text)), 'İletişim: [E-POSTA] ve [E-POSTA]; teşekkürler.')

    def test_union_no_tail_leak(self):
        self.assertEqual(mask('abcdefghij', [Entity(0,6,'EMAIL','test'), Entity(4,10,'PERSON','test')]), '[E-POSTA]')

    def test_selection(self):
        text='a@example.com 05551234567'
        self.assertEqual(mask(text, resolve(detect_rules(text),len(text),['EMAIL'])), '[E-POSTA] 05551234567')

    def test_model_adapter_suffix(self):
        text="Ahmet Yılmaz'a iletin."
        found=from_ner(text,[{'entity_group':'PER','start':0,'end':14,'score':0.99}])
        self.assertEqual(mask(text,found), "[AD SOYAD]'a iletin.")

    def test_model_threshold_and_org(self):
        pred=[{'entity_group':'PER','start':0,'end':5,'score':0.2},{'entity_group':'ORG','start':0,'end':5,'score':0.99}]
        self.assertEqual(from_ner('Deniz',pred),[])

if __name__=='__main__':
    unittest.main()
