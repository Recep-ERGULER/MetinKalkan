# Bu modül, metin içerisindeki kişi isimlerini tespit eden (detect_people) ve
# bunları maskeleyen (mask, resolve) sistemin doğruluk testlerini içerir.
# Özellikle Yapay Zeka (NER) modellerinin zorlandığı kesme işaretli yabancı isimler
# (O'Connor), Türkçe çekim ekleri (Ahmet'e) ve kural tabanlı tespit (Adı: ...)
# gibi kenar durumlar (edge cases) üzerine odaklanılmıştır.

import unittest

from metinkalkan.detection.detector import mask, resolve
from metinkalkan.detection.person_guard import detect_people


class PersonGuardTests(unittest.TestCase):
    # Küçük harfli zarf sınır düzeltmesi, aynı yazımlı büyük harfli olası soyadı silmemelidir.
    def test_model_does_not_mask_repeat_adverb(self):
        text = 'Ahmet tekrar aradı.'
        prediction = {'entity_group': 'PER', 'start': 0, 'end': len('Ahmet tekrar'), 'score': 0.99}
        self.assertEqual(self.masked(text, [prediction]), '[AD SOYAD] tekrar aradı.')

        # Büyük harfli olası soyadı genel bir yasak listesiyle silme.
        text = 'Ahmet Tekrar aradı.'
        self.assertEqual(self.masked(text, [prediction]), '[AD SOYAD] aradı.')

    def test_full_name_repeats_without_model(self):
        self.assertEqual(
            self.masked('Ad: Ahmet Yılmaz. Ahmet Yılmaz geldi. ahmet yılmaz bekliyor.'),
            'Ad: [AD SOYAD]. [AD SOYAD] geldi. [AD SOYAD] bekliyor.',
        )
        self.assertEqual(
            self.masked("Ad: Ahmet Yılmaz. Ahmet  Yılmaz'ın raporu."),
            "Ad: [AD SOYAD]. [AD SOYAD]'ın raporu.",
        )

    # Deniz gibi ortak sözcüklerde kısa ad eşleşmesi tek başına kişisel bilgi kanıtı değildir.
    def test_short_repeats_need_person_context(self):
        self.assertEqual(
            self.masked('Ad Soyad: Ahmet Yılmaz. Ahmet tekrar aradı. Yılmaz mesaj bıraktı.'),
            'Ad Soyad: [AD SOYAD]. [AD SOYAD] tekrar aradı. [AD SOYAD] mesaj bıraktı.',
        )
        self.assertEqual(
            self.masked('Ad: Deniz Aksoy. Deniz bugün çok dalgalı. Deniz aradı.'),
            'Ad: [AD SOYAD]. Deniz bugün çok dalgalı. [AD SOYAD] aradı.',
        )

    def test_full_repeats_preserve_boundaries(self):
        for tail in (
            'Ahmet. Yılmaz',
            'Ahmet\nYılmaz',
            'Ahmet Yılmazlar',
            'Ahmet Yılmaz@example.com',
            'https://example.com/Ahmet/Yılmaz',
        ):
            with self.subTest(tail=tail):
                text = 'Ad: Ahmet Yılmaz. ' + tail
                self.assertEqual(self.masked(text), 'Ad: [AD SOYAD]. ' + tail)

    def masked(self, text, predictions=None):
        # Testler içinde sürekli aynı fonksiyonları çağırmamak için tasarlanmış
        # yardımcı (helper) metot. Tespit edilen kişileri resolve ile çözer ve maskeler.
        found, _ = detect_people(text, predictions or [])
        return mask(text, resolve(found, len(text)))

    def test_apostrophe_in_surname_is_not_a_suffix(self):
        # Yabancı isimlerde kök içinde yer alan kesme işaretinin (O'Connor)
        # yanlışlıkla Türkçe bir ek (suffix) gibi algılanıp dışarıda bırakılmamasını,
        # ancak bu isme Türkçe bir ek geldiğinde (O'Connor'a) o ekin doğru şekilde
        # maske dışında tutulmasını test eder.
        text = "O'Connor geldi."
        prediction = {
            'entity_group': 'PER',
            'start': 0,
            'end': 8,
            'score': 0.99,
        }
        self.assertEqual(
            self.masked(text, [prediction]),
            '[AD SOYAD] geldi.',
        )

        # İsme Türkçe yönelme eki geldiğinde maskelemenin doğru sınırda bitmesi gerekir
        suffixed = "O'Connor'a yazdım."
        prediction['end'] = len("O'Connor'a")
        self.assertEqual(
            self.masked(suffixed, [prediction]),
            "[AD SOYAD]'a yazdım.",
        )

    def test_turkish_person_suffix_stays_outside_mask(self):
        # Klasik Türkçe isimlere gelen iyelik, yönelme gibi çekim eklerinin
        # kişi isminden ayrılarak maskelenmeden (çıplak) bırakılmasını doğrular.
        text = "Ahmet'e yazdım."
        prediction = {
            'entity_group': 'PER',
            'start': 0,
            'end': 7,
            'score': 0.99,
        }
        self.assertEqual(
            self.masked(text, [prediction]),
            "[AD SOYAD]'e yazdım.",
        )

        # NER tahmini olmasa bile kural (Ad:) tabanlı tespitte de aynı durum geçerli olmalıdır
        self.assertEqual(
            self.masked('Ad: Ayşe’nin.', []),
            'Ad: [AD SOYAD]’nin.',
        )

    def test_model_person_inside_sentence_and_known_suffix_repeat(self):
        # NER modeli cümlede bir ismi (Ahmet Yılmaz) bir kez yüksek güvenle bulduysa,
        # aynı isim cümlenin devamında ek almış halde (Ahmet'e) geçerse sistemin
        # bunu otomatik tanıyıp ekini dışarıda bırakarak maskelemesini test eder.
        text = "Dün Ahmet Yılmaz ile görüştüm. Ahmet'e yazdım."
        start = text.index('Ahmet')
        prediction = {
            'entity_group': 'PER',
            'start': start,
            'end': start + len('Ahmet Yılmaz'),
            'score': 0.91,
        }
        self.assertEqual(
            self.masked(text, [prediction]),
            "Dün [AD SOYAD] ile görüştüm. [AD SOYAD]'e yazdım.",
        )

    def test_introduction_ends_before_sentence_words(self):
        # "Ben ..." veya "Adım ..." gibi kişiyi tanıtan giriş kalıplarında, sistemin
        # bütün cümleyi isim zannedip yutmamasını, ismin bittiği yeri kelime
        # bağlamından (ile, için, ve vb.) doğru anlamasını test eder.
        for text, expected in [
            ('Ben Ahmet Yılmaz ile görüştüm.', 'Ben [AD SOYAD] ile görüştüm.'),
            ('Adım Ahmet Yılmaz için yazıldı.', 'Adım [AD SOYAD] için yazıldı.'),
            ('Adım Ahmet Yılmaz ve öğrenciyim.', 'Adım [AD SOYAD] ve öğrenciyim.'),
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.masked(text), expected)

    def test_explicit_name_fields(self):
        # Form veya yapısal metinlerdeki (Adı:, Ad:, Ben ...) kural tabanlı regex
        # yakalamalarının başarılı şekilde çalışıp çalışmadığını test eder.
        # Küçük harfli isimlerin ve kesme işaretli isimlerin bu yapıda da korunduğunu doğrular.
        for text, expected in [
            ('Adı: Ahmet Yılmaz.', 'Adı: [AD SOYAD].'),
            ('Ad: Ahmet Yılmaz Tel: 0555 123 45 67', 'Ad: [AD SOYAD] Tel: 0555 123 45 67'),
            ('Ad: ahmet yılmaz.', 'Ad: [AD SOYAD].'),
            ("Ad: O'Connor.", 'Ad: [AD SOYAD].'),
            ("Ben O'Connor.", 'Ben [AD SOYAD].'),
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.masked(text), expected)

    def test_non_person_sentences_are_not_masked(self):
        # Yalancı pozitif (false positive) engelleme testi:
        # "Ben" veya "Ad" kelimeleri ile başlayan ancak bir kişiyi kastetmeyen
        # cümlelerde hatalı (yanlışlıkla) maskeleme yapılmamasını güvence altına alır.
        for text in [
            'Ben öğrenciyim.',
            'Ben yarın burada olacağım.',
            "Ben Bursa'ya gidiyorum.",
            'Ben Bursa’ya.',
            'Adım güzel bir gün olacak.',
            'Ad: bugün.',
            'Ad: güzel bir gün.',
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.masked(text), text)

    def test_partial_model_spans_cover_the_whole_apostrophized_name(self):
        # NER modellerinin en sık yaptığı hatalardan birini düzeltme testi:
        # Model, "O'Connor" içindeki kesme işaretinden dolayı kelimeyi bölüp
        # sadece "Conn" veya "Connor" kısmını kişi (PER) olarak işaretleyebilir.
        # Sistemin geriye dönük olarak ismin tamamını (O'Connor) kavramasını,
        # ayrıca farklı kesme işareti türlerini (', ’, ʼ, ＇) desteklemesini test eder.
        for name, fragment in [
            ("O'Connor", 'Conn'),
            ('O’Connor', 'Connor'),
            ('OʼConnor', 'Connor'),
            ('O＇Connor', 'Connor'),
            ("O'Neill", 'Neill'),
            ("D'Angelo", 'Angelo'),
            ("d'Artagnan", 'Artagnan'),
            ("N'Diaye", 'N'),
        ]:
            for suffix in ('', "'ın", "'a", '’ın'):
                text = f'Önce {name}{suffix} raporu geldi.'
                start = text.index(fragment)
                prediction = {
                    'entity_group': 'PER',
                    'start': start,
                    'end': start + len(fragment),
                    'score': 0.90,
                }
                with self.subTest(name=name, fragment=fragment, suffix=suffix):
                    self.assertEqual(
                        self.masked(text, [prediction]),
                        f'Önce [AD SOYAD]{suffix} raporu geldi.',
                    )

    def test_known_apostrophized_name_repeats_with_suffix(self):
        # Metin içinde hem sade (O'Connor) hem de ek almış (O’Connor'ın) haliyle
        # tekrarlanan yabancı isimlerin bütünleşik olarak başarıyla maskelenmesini test eder.
        # Farklı kesme işaretleri (düz ve eğik) kullanılmış olsa dahi eşleşmenin çalıştığını doğrular.
        text = "O'Connor isimli danışman geldi. O’Connor'ın raporunu gönderdim."
        prediction = {
            'entity_group': 'PER',
            'start': 2,
            'end': 8,
            'score': 0.90,
        }
        self.assertEqual(
            self.masked(text, [prediction]),
            "[AD SOYAD] isimli danışman geldi. [AD SOYAD]'ın raporunu gönderdim.",
        )

    def test_multiple_apostrophes_in_explicit_name_context(self):
        # Kural tabanlı (Ad:) yapısında hem isim kökünde (D'Angelo) hem de
        # aldığı ekte ('nun) kesme işareti olduğunda, sistemin çift kesme
        # işaretini doğru çözümleyip çözümlemediğini test eder.
        for text, expected in [
            ("Ad: D’Angelo'nun.", "Ad: [AD SOYAD]'nun."),
            ("Adı: O’Neill. O'Neill'e yazdım.", "Adı: [AD SOYAD]. [AD SOYAD]'e yazdım."),
            ("Adını “N'Diaye” olarak yazmış.", 'Adını “[AD SOYAD]” olarak yazmış.'),
            ("Ad: O'Connor. 'O'Connor'ın' raporu.", "Ad: [AD SOYAD]. '[AD SOYAD]'ın' raporu."),
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.masked(text), expected)

    def test_apostrophe_shape_alone_does_not_make_a_person(self):
        # Kesme işareti içeren her kelimenin yanlışlıkla kişi ismi (PER) gibi
        # değerlendirilmemesini garanti eder (Markalar, kısaltmalar, yer adları).
        # Ayrıca düşük güvenilirlik skoruna (score: 0.49 < 0.50 threshold) sahip
        # tahminlerin reddedildiğini test eder.
        for text in [
            "L'Oréal firmasına yazdım.",
            "McDonald's mağazası kapandı.",
            "rock'n'roll dinliyorum.",
            "Ankara'nın havası güzel.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.masked(text), text)

        text = "O'Connor isimli danışman"
        # Eşik (threshold) değerinin altında kalan model tahminleri maskelenmemelidir
        found, _ = detect_people(
            text,
            [
                {
                    'entity_group': 'PER',
                    'start': 2,
                    'end': 8,
                    'score': 0.49,
                }
            ],
            threshold=0.50,
        )
        self.assertEqual(found, [])

    def test_repeats_do_not_match_a_fragment_or_an_address(self):
        # Eğer metinde "O'Connor" kişi olarak bulunduyse, metnin devamında
        # sadece "Connor" geçen kelimenin zoraki maskelenmemesini (aşırı eşleşme engeli)
        # ve e-posta / URL gibi yapıların içindeki isim benzerliklerinin
        # algoritmayı bozmasını önlemeyi test eder.
        for text, expected in [
            ("Ad: O'Connor. Connor'ın raporu.", "Ad: [AD SOYAD]. Connor'ın raporu."),
            ("Ad: Connor. O'Connor'ın raporu.", "Ad: [AD SOYAD]. O'Connor'ın raporu."),
            (
                "Ad: O'Connor. O'Connor'ın@example.com https://example.com/O'Connor'ın",
                "Ad: [AD SOYAD]. O'Connor'ın@example.com https://example.com/O'Connor'ın",
            ),
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.masked(text), expected)

    def test_quotation_marks_are_not_part_of_the_name(self):
        # Model tahmini ismin hemen yanındaki tırnak işaretini dahil etmiş olsa bile
        # ('O'Connor'), temizleme mantığının tırnak işaretlerini ismin dışında
        # tutmasını ve yapıyı bozmamasını test eder.
        text = "'O'Connor' isimli danışman"
        prediction = {
            'entity_group': 'PER',
            'start': 3,
            'end': 9,
            'score': 0.90,
        }
        self.assertEqual(self.masked(text, [prediction]), "'[AD SOYAD]' isimli danışman")

    def test_titles_are_trimmed_from_model_spans(self):
        # Etiketleme kılavuzu: unvan ve hitap ad aralığına dahil değildir.
        # Model aralığa unvanı katsa da yalnızca ad maskelenmelidir. Adlar kurmacadır.
        cases = [
            ('Sayın Deniz Kaya geldi.', 'Sayın Deniz Kaya', 'Sayın [AD SOYAD] geldi.'),
            ('Sn. Deniz Kaya geldi.', 'Sn. Deniz Kaya', 'Sn. [AD SOYAD] geldi.'),
            ('VEKİL: AV. DENİZ KAYA', 'AV. DENİZ KAYA', 'VEKİL: AV. [AD SOYAD]'),
            ('SAYIN DENİZ KAYA', 'SAYIN DENİZ KAYA', 'SAYIN [AD SOYAD]'),
            ('Prof. Dr. Deniz Kaya konuştu.', 'Prof. Dr. Deniz Kaya', 'Prof. Dr. [AD SOYAD] konuştu.'),
            ('Deniz Kaya Bey ile görüştüm.', 'Deniz Kaya Bey', '[AD SOYAD] Bey ile görüştüm.'),
            ('Deniz Hanım dosyayı bekliyor.', 'Deniz Hanım', '[AD SOYAD] Hanım dosyayı bekliyor.'),
            ('dosyayı deniz kaya hocaya ilettim', 'deniz kaya hocaya', 'dosyayı [AD SOYAD] hocaya ilettim'),
            ('Dear Deniz Kaya, merhaba.', 'Dear Deniz Kaya', 'Dear [AD SOYAD], merhaba.'),
        ]
        for text, span, expected in cases:
            with self.subTest(text=text):
                start = text.index(span)
                prediction = {'entity_group': 'PER', 'start': start, 'end': start + len(span), 'score': 0.99}
                self.assertEqual(self.masked(text, [prediction]), expected)

        # Yalnızca unvanı işaretleyen tahmin kişi sayılmamalıdır.
        text = 'VEKİL: AV. DENİZ KAYA'
        found, _ = detect_people(text, [{'entity_group': 'PER', 'start': 7, 'end': 9, 'score': 0.99}])
        self.assertEqual(found, [])

    def test_suffix_only_prediction_does_not_create_a_person(self):
        # NER modelinin bazen yanlış hizalanarak sadece bir eki (örn: 'ın) veya
        # sadece başlangıç harfini (örn: O') kişi olarak işaretlemesi durumunda,
        # algoritmanın bu saçma tahminleri yoksayarak bozuk maskeleme yapmasını engeller.
        text = "O'Connor'ın raporu"
        # 9,11 arası "'ın" ekinin kendisi, 1,2 arası "O'" kısmıdır
        for start, end in [(9, 11), (1, 2)]:
            with self.subTest(start=start, end=end):
                found, _ = detect_people(
                    text,
                    [
                        {
                            'entity_group': 'PER',
                            'start': start,
                            'end': end,
                            'score': 0.90,
                        }
                    ],
                )
                self.assertEqual(found, [])


if __name__ == '__main__':
    unittest.main()
