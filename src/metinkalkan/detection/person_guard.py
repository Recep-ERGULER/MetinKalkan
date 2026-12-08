import math
import re

from .detector import (
    APOSTROPHES,
    LABELS,
    PERSON_WORD,
    Entity,
    detect_rules,
    normalize_person,
    resolve,
    strip_person_suffix,
)

# Kişi adı tespitinde kullanılacak temel kelime deseni.
WORD = PERSON_WORD

# Kelime sınırlarını kontrol ederek isim adaylarını yakalar.
# E-posta, URL ve benzeri yapıların içindeki parçaların
# bağımsız kişi adı olarak değerlendirilmesini sınırlar.
PERSON_TOKEN = re.compile(
    rf'(?<![\w@./+\-])(?<!\w[{APOSTROPHES}])(?P<word>{WORD})'
    rf'(?![\w@]|[{APOSTROPHES}][^\W\d_]|[./+\-]\w)'
)

# Farklı Unicode apostrof karakterlerini karşılaştırma için
# standart tek tırnak karakterine dönüştürür.
APOSTROPHE_FOLD = str.maketrans({char: "'" for char in APOSTROPHES})

# İsim alanından sonra gelebilecek diğer kişisel bilgi
# etiketlerini tanımlar. Alanların birbirine karışmasını önler.
NEXT_FIELD = (
    r'(?:tel(?:efon)?|gsm|e-?posta|mail|iban|tckn|tc|kimlik)'
    r'[ \t]*[:=]'
)

NAME_WORD = rf'(?!{NEXT_FIELD}){WORD}'


# "Ad:", "Ad Soyad:" ve benzeri açık alanlarda yazılan
# kişi isimlerini tespit etmek için kullanılan regex.
# En fazla dört kelimelik isim alanlarını destekler.
FIELD = re.compile(
    rf'\b(?:ad\s*soyad[ıi]?|isim\s*soyisim|adım\s*soyadım|adım|ismim|ad[ıi]?|isim)'
    rf'[ \t]*[:=][ \t]*(?P<name>{NAME_WORD}(?:[ \t]+{NAME_WORD}){{0,3}})'
    rf'(?=[ \t]*(?:$|[\r\n.,;!?]|{NEXT_FIELD}))',
    re.I,
)


# "Ben Ahmet Yılmaz" veya "Adım Ahmet Yılmaz" gibi
# kişinin kendisini tanıttığı ifadeleri yakalar.
INTRO = re.compile(
    rf'(?<!\w)(?P<cue>Ben|Adım|İsmim)[ \t]+'
    rf'(?P<name>{WORD}(?:[ \t]+{WORD}){{0,3}})'
    r'(?!\w)',
    re.I,
)


def fold(value):
    """Türkçe I/İ dönüşümünü dikkate al."""
    return value.translate(str.maketrans({'I': 'ı', 'İ': 'i'})).lower()


def has_person_suffix(word):
    # Kelimenin kişi adına eklenmiş bir Türkçe ek içerip
    # içermediğini mevcut ek ayırma fonksiyonuyla kontrol eder.
    return strip_person_suffix(word) != word


# İsim sözlüğü değildir.
# Tanıtım kalıbına benzeyen yaygın normal cümleleri elemek içindir.
NON_NAMES = set(
    'ben sen o biz siz onlar bana sana bize size bugün yarın dün '
    'şimdi burada orada çok bir bu şu öğrenciyim öğretmenim '
    'mühendisim doktorum geldim gittim iyiyim hazırım mutluyum '
    'yorgunum çalışıyorum bilmiyorum merhaba teşekkürler '
    'yanlışlıkla yanlışlık üzere sadece yalnızca'.split()
)

# İsim adaylarının sonunda bulunabilecek bağlaç ve edatlar.
# Bu kelimeler isim aralığının gereksiz uzamasını engeller.
NAME_BOUNDARIES = {'ile', 'için', 'gibi', 've', 'veya', 'olarak', 'diye'}
NAME_EXCLUSIONS = NON_NAMES | NAME_BOUNDARIES


def excluded_name_word(word):
    # Türkçe ekleri ayırıp harfleri normalize ederek
    # kelimenin kişi adı dışında tutulup tutulmayacağını belirler.
    return fold(strip_person_suffix(word)) in NAME_EXCLUSIONS


# Etiketleme kılavuzuna göre unvan ve hitaplar ad aralığına dahil değildir.
# Bey/Hanım/Hoca ad ile birlikte apostrofsuz çekimlenebildiği için
# ("hocaya", "Hanımın") ekli biçimleri de kapsanır.
TITLE_WORD = re.compile(
    r'(?:sayın|sn|dr|av|prof|doç|doc|uzm|op|yrd|arş|öğr|bay|bayan|dear|mr|mrs|ms'
    r'|(?:bey|hanım)(?:efendi)?(?:[ei]|[ae]|[ıi]n|l[ae]|d[ae]n|[ıi]m)?'
    r'|hoca(?:m|mız|ya|yı|nın|dan|yla|sı)?)'
)


def title_word(word):
    return bool(TITLE_WORD.fullmatch(fold(strip_person_suffix(word))))


def find_person_repeats(text, entities):
    """Tam ad tekrarlarını ve kişi bağlamındaki kısa tekrarları bulur."""

    # Önceden tespit edilmiş kişi adlarından karşılaştırma
    # amacıyla kullanılacak normalize edilmiş kelimeler oluşturulur.
    known = set()
    full_names = set()

    def name_key(word):
        return fold(strip_person_suffix(word)).translate(APOSTROPHE_FOLD)

    for entity in entities:
        if entity.label != 'PERSON':
            continue

        value = text[entity.start : entity.end]
        words = re.findall(WORD, value)
        if len(words) >= 2:
            full_names.add(tuple(name_key(word) for word in words))

        for token in words:
            key = fold(strip_person_suffix(token)).translate(APOSTROPHE_FOLD)

            if len(key) >= 2 and key not in NON_NAMES:
                known.add(key)

    repeats = []
    # Sözcük sınırları e-posta ve URL içindeki ad parçalarının bağımsız tekrar sayılmasını önler.
    tokens = list(PERSON_TOKEN.finditer(text))

    def add_repeat(start, end):
        if any(start < entity.end and end > entity.start for entity in entities + repeats):
            return
        repeats.append(
            Entity(
                start,
                end,
                'PERSON',
                'Metin içi tekrar',
                'Aynı metindeki kişi tespitine dayanan tekrar; kontrol gerekir',
            )
        )

    # Tam adı tek aralık olarak maskele; noktalama, URL ve satır atlama
    # üzerinden sözcükleri birleştirme. En uzun bilinen ad önce gelir.
    for index, token in enumerate(tokens):
        # Önce uzun adları denemek, aynı konumdaki kısa bir adın tam adı parçalanmış göstermesini önler.
        for name in sorted(full_names, key=len, reverse=True):
            group = tokens[index : index + len(name)]
            if len(group) != len(name):
                continue
            if tuple(name_key(item['word']) for item in group) != name:
                continue
            if any(
                not re.fullmatch(r'[ \t]+', text[left.end() : right.start()])
                for left, right in zip(group, group[1:], strict=False)
            ):
                continue
            # Ek yalnızca adın son sözcüğünde olabilir.
            if any(has_person_suffix(item['word']) for item in group[:-1]):
                continue
            end = group[-1].start() + len(strip_person_suffix(group[-1]['word']))
            add_repeat(token.start(), end)

    # Tek ad/soyadın normal bir sözcük olma ihtimaline karşı ek bağlam ara.
    person_action = re.compile(
        r'^[ \t]+(?:tekrar[ \t]+)?(?:'
        r'aradı|telefon[ \t]+etti|mesaj[ \t]+(?:bıraktı|gönderdi)|'
        r'e-posta[ \t]+gönderdi|imzaladı)\b',
        re.I,
    )

    # Metindeki kelimeler taranarak önceden tanınan isimlerin
    # Türkçe ek almış veya apostroflu tekrarları aranır.
    for match in tokens:
        word = match['word']
        base = strip_person_suffix(word)

        if base == word and not any(char in APOSTROPHES for char in base):
            if not base[0].isupper() or not person_action.match(text[match.end() :]):
                continue

        if fold(base).translate(APOSTROPHE_FOLD) not in known:
            continue

        start = match.start('word')
        end = start + len(base)

        add_repeat(start, end)

    return repeats


def find_explicit_person_fields(text):
    # Açık isim ve imza bağlamlarında kullanılacak isim deseni.
    name = rf'{WORD}(?:[ \t]+{WORD}){{0,3}}'

    # Tırnak içinde belirtilen isimleri ve imza ifadelerini
    # tespit etmek amacıyla özel bağlam desenleri tanımlanır.
    patterns = [
        rf'\b(?:imza\s+bölüm(?:üne|ünde)|ad(?:ı|ını|ım)|ism(?:i|ini|im))'
        rf'(?:\s+(?:yalnızca|yanlışlıkla|yanlış))?\s*[:=]?\s*[“"]'
        rf'(?P<name>{name})[”"]',
        rf'[“"](?P<name>{name})[”"]\s+imzasıyla\b',
        rf'\badı\b[^\n.!?;]{{0,160}}?\bdiğerinde\s+ise\s+'
        rf'(?P<name>{name})(?=\s+olarak\s+yaz)',
    ]

    # Yakınlık belirten sözcükler, haber verme ve imza bağlamları.
    # İlk harfi tüketmeden büyük harfle başlayıp başlamadığını kontrol et.
    capital = rf'(?=(?-i:[A-ZÇĞİÖŞÜ])){WORD}'

    patterns.extend(
        [
            rf'\b(?:komşumuz|kardeşim|eşim|arkadaşım)\s+'
            rf'(?P<name>{capital}(?:[ \t]+{capital}){{0,2}})',
            rf'(?P<name>{capital})[ \t]+haber[ \t]+ver(?:in|iniz)?\b',
            rf'(?im:^[ \t]*(?:teşekkürler|saygılarımla|sevgiler)[,!.]?[ \t]*\r?\n'
            rf'[ \t]*(?P<name>{capital}(?:[ \t]+{capital}){{0,3}})'
            rf'[ \t]*[.!]?[ \t]*(?=\r?$))',
            # Küçük harfli tanıtımı tek sözcük ve virgülle sınırla.
            rf'\bben[ \t]+(?P<name>{WORD})(?=[ \t]*,)',
        ]
    )

    result = []
    seen = set()

    # Her desen metin üzerinde çalıştırılır ve eşleşen
    # kişi adı aralıkları normalize edilerek kaydedilir.
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.I):
            if any(excluded_name_word(w) for w in match['name'].split()):
                continue

            start, end = normalize_person(text, *match.span('name'))

            # Geçersiz veya tekrarlanan aralıklar sonuçlara eklenmez.
            if start >= end or (start, end) in seen:
                continue

            seen.add((start, end))

            result.append(
                Entity(
                    start,
                    end,
                    'PERSON',
                    'Açık isim/imza bağlamı',
                    'Yazım hatalı olabilen alan değeri; kişi kimliği doğrulanmaz',
                )
            )

    return result


def detect_people(text, predictions, threshold=0.50):
    # Kişi adı tespiti önce açık alan ve imza bağlamlarıyla başlar.
    # Model tahminleri daha sonra aynı sonuç listesine dahil edilir.
    found = find_explicit_person_fields(text)
    audit = []
    introductions = []

    def add_context(match, note, candidate_end=None):
        # Bağlam kurallarıyla bulunan isim adaylarının karakter
        # aralıkları normalize edilir ve sonuç listesine eklenir.
        start, end = normalize_person(
            text,
            match.start('name'),
            match.end('name') if candidate_end is None else candidate_end,
        )

        found.append(
            Entity(
                start,
                end,
                'PERSON',
                'Bağlam kuralı',
                note,
            )
        )

    # Açık isim alanlarında küçük harfle yazılmış isimler de kabul edilir.
    fields = [
        match for match in FIELD.finditer(text) if not any(excluded_name_word(word) for word in match['name'].split())
    ]

    # Etiketli isim alanlarında bulunan adaylar kişi olarak kaydedilir.
    for match in fields:
        add_context(
            match,
            'Açık isim alanı; kullanıcı kontrolü gerekir',
        )

    # Tanıtım cümleleri değerlendirilerek kişi adı olabilecek
    # kelimeler belirlenir ve uygun olmayan ifadeler elenir.
    for match in INTRO.finditer(text):
        if any(field.start() <= match.start() < field.end() for field in fields):
            continue

        explicit_name = fold(match['cue']) in {'adım', 'ismim'}
        name_words = []
        candidate_words = list(re.finditer(WORD, match['name']))

        # Tanıtım ifadesindeki kelimeler sırayla kontrol edilir.
        # Bağlaçlar, yaygın normal sözcükler ve büyük harf
        # koşulları kullanılarak isim aralığı sınırlandırılır.
        for word in candidate_words:
            value = word.group()
            base = strip_person_suffix(value)

            if excluded_name_word(value) or (not explicit_name and not base[0].isupper()):
                break

            name_words.append(word)

        # Geçerli isim içermeyen veya bağlam açısından
        # yeterli olmayan tanıtım adayları reddedilir.
        if not name_words or (
            len(name_words) == 1
            and (
                (not explicit_name and has_person_suffix(name_words[0].group()))
                or (len(candidate_words) > 1 and (not explicit_name or not name_words[0].group()[0].isupper()))
            )
        ):
            continue

        add_context(
            match,
            'Tanıtım ifadesindeki isim adayı; kesinlik garantisi yok',
            match.start('name') + name_words[-1].end(),
        )

        introductions.append(match)

    # NER modelinden gelen tahminler işlenir.
    # Yalnızca PER veya PERSON etiketli tahminler değerlendirilir.
    for item in predictions:
        label = str(item.get('entity_group', '')).upper()

        if label not in {'PER', 'PERSON'}:
            continue

        start = int(item['start'])
        end = int(item['end'])
        score = float(item['score'])

        # Modelin döndürdüğü karakter aralıkları ve güven puanı
        # doğrulanır. Geçersiz değerlerde işlem durdurulur.
        if not 0 <= start < end <= len(text) or not math.isfinite(score):
            raise ValueError('Model geçersiz kişi aralığı veya puanı döndürdü.')

        # Modelin ham tahmini denetim raporu için saklanır.
        row = {
            'Ham metin': text[start:end],
            'Başlangıç': start,
            'Bitiş': end,
            'Puan': round(score, 4),
        }

        # Modelin tahmin ettiği isim aralığı normalize edilir.
        # Böylece eksik veya ek içeren aralıklar düzenlenebilir.
        start, end = normalize_person(text, start, end)

        # Modelin isimle birlikte seçtiği bağlaç/zarf, unvan/hitap ve dış tırnakları ayır.
        tokens = list(re.finditer(WORD, text[start:end]))

        while tokens and (excluded_name_word(tokens[0].group()) or title_word(tokens[0].group())):
            tokens.pop(0)

        while tokens and (excluded_name_word(tokens[-1].group()) or title_word(tokens[-1].group())):
            tokens.pop()

        # Model "Ahmet tekrar"ı tek kişi sayabilir. Küçük harfli zarfı
        # yalnızca ardından kişi eylemi geliyorsa ayır; olası soyadı koru.
        if (
            len(tokens) > 1
            and tokens[-1].group() == 'tekrar'
            and re.match(
                r'^[ \t]+(?:aradı|telefon[ \t]+etti|'
                r'mesaj[ \t]+(?:bıraktı|gönderdi)|imzaladı)\b',
                text[start + tokens[-1].end() :],
                re.I,
            )
        ):
            tokens.pop()

        if tokens:
            origin = start
            start, end = normalize_person(
                text,
                origin + tokens[0].start(),
                origin + tokens[-1].end(),
            )
        else:
            start = end

        decision = 'Kabul'

        # Tahminin açık bir isim alanının içinde bulunup
        # bulunmadığı kontrol edilir.
        in_field = any(field.start('name') <= start < field.end('name') for field in fields)

        if not in_field:
            # Modelin tanıtım sözcüğünü isimle birlikte
            # işaretlediği durumlarda isim başlangıcı düzeltilir.
            for match in introductions:
                if match.start('cue') <= start < match.start('name'):
                    start = match.start('name')
                    decision = 'Tanıtım sözcüğü aralıktan çıkarıldı'
                    break

            # "Ben öğrenciyim" gibi normal ifadelerde
            # "Ben" kelimesinin kişi adı olarak kabul edilmesi önlenir.
            if start < end and fold(text[start:end]) == 'ben':
                after = text[end:]

                if re.match(
                    r'\s+(?:öğrenciyim|öğretmenim|mühendisim|doktorum|'
                    r'iyiyim|hazırım|geldim|gittim|çalışıyorum)\b',
                    after,
                    re.I,
                ):
                    start = end

        # Önce geçersiz aralıklar, ardından eşik altındaki
        # model tahminleri değerlendirme dışı bırakılır.
        if start >= end:
            decision = 'Reddedildi: isim içermeyen aralık / tanıtım sözcüğü'

        elif score < threshold:
            decision = 'Reddedildi: eşik altı'

        else:
            # Eşik değerini geçen NER tahmini kişi tespiti
            # olarak kabul edilir. Güven puanı da saklanır.
            found.append(
                Entity(
                    start,
                    end,
                    'PERSON',
                    'Türkçe NER',
                    'Model tahmini; kullanıcı kontrolü gerekir',
                    score,
                )
            )

        # Tahminin işlenmiş hâli ve kabul/ret kararı
        # denetim kayıtlarına eklenir.
        row.update(
            {
                'İşlenen metin': (text[start:end] if start < end else ''),
                'Karar': decision,
            }
        )

        audit.append(row)

    # Önceden bulunan isimlerin aynı metindeki ekli veya
    # apostroflu tekrarları da tespit listesine dahil edilir.
    found.extend(find_person_repeats(text, found))

    # Kişi tespitleri ve model kararlarının denetim kayıtları döndürülür.
    return found, audit


def detect_entities(text, predictions=None, threshold=0.50, protective=True, selected=None):
    """Uygulama ve değerlendirme için ortak hibrit tespit akışı."""

    # Kullanıcının seçtiği kişisel bilgi türleri belirlenir.
    # Seçim yapılmadıysa sistemde tanımlı tüm etiketler kullanılır.
    # None tüm türleri seçer; boş bir seçim açıkça hiçbir türün istenmediğini belirtir.
    selected_labels = set(LABELS if selected is None else selected)

    # Kişi adı tespiti seçilmişse NER modelinin tahminleri gereklidir.
    # Boş tahmin listesi geçerli bir model sonucudur; None ise modelin çalışmadığını belirtir.
    if 'PERSON' in selected_labels and predictions is None:
        raise ValueError('Kişi tespiti için model tahmini gerekli.')

    # Telefon, e-posta, TC ve IBAN gibi bilgiler mevcut
    # kural tabanlı tespit mekanizmasıyla aranır.
    # Kişi tespiti bu aşamada ayrı tutulur.
    found = [entity for entity in detect_rules(text, protective) if entity.label != 'PERSON']

    audit = []

    # PERSON seçiliyse bağlam kuralları ve NER modelinin
    # tahminleri kullanılarak kişi tespitleri de eklenir.
    if 'PERSON' in selected_labels:
        people, audit = detect_people(text, predictions, threshold)
        found.extend(people)

    # Tüm tespitler birleştirilir, çakışan karakter aralıkları
    # düzenlenir ve yalnızca seçili bilgi türleri döndürülür.
    return resolve(found, len(text), selected_labels), audit
