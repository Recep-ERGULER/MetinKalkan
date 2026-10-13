import math
import re

from detector import Entity, normalize_person


WORD = r"[^\W\d_]+(?:['’][^\W\d_]+)?"

# Ad: Ahmet Yılmaz / AdSoyad: AhmetYılmaz gibi açık alanlar.
FIELD = re.compile(
    rf"\b(?:ad\s*soyad[ıi]?|isim\s*soyisim|adım\s*soyadım|adım|ismim|ad|isim)"
    rf"[ \t]*[:=][ \t]*(?P<name>{WORD}(?:[ \t]+{WORD}){{0,3}})"
    r"(?=[ \t]*(?:$|[\r\n.,;!?]))",
    re.I,
)

# Ben Ahmet Yılmaz. / Adım Ahmet. gibi tanıtımlar.
INTRO = re.compile(
    rf"(?<!\w)(?P<cue>Ben|Adım|İsmim)[ \t]+"
    rf"(?P<name>{WORD}(?:[ \t]+{WORD}){{0,3}})"
    r"(?=[ \t]*(?:$|[\r\n.,;!?]))",
    re.I,
)


def fold(value):
    """Türkçe I/İ dönüşümünü dikkate al."""
    return value.translate(
        str.maketrans({"I": "ı", "İ": "i"})
    ).lower()


# İsim sözlüğü değildir.
# Tanıtım kalıbına benzeyen yaygın normal cümleleri elemek içindir.
NON_NAMES = set(
    "ben sen o biz siz onlar bana sana bize size bugün yarın dün "
    "şimdi burada orada çok bir bu şu öğrenciyim öğretmenim "
    "mühendisim doktorum geldim gittim iyiyim hazırım mutluyum "
    "yorgunum çalışıyorum bilmiyorum merhaba teşekkürler".split()
)
def find_person_repeats(text, entities):
    """Tespit edilmiş isimlerin kesmeyle ek alan tekrarlarını bulur."""
    known = set()

    for entity in entities:
        if entity.label != "PERSON":
            continue

        value = text[entity.start:entity.end]

        for token in re.findall(r"[^\W\d_]+", value):
            key = fold(token)

            if len(key) >= 2 and key not in NON_NAMES:
                known.add(key)

    pattern = re.compile(
        r"(?<![\w@./+\-])"
        r"(?P<name>[^\W\d_]+)['’]"
        r"(?P<suffix>[^\W\d_]+)"
        r"(?![\w@])"
    )

    suffixes = {
        "ın", "in", "un", "ün",
        "nın", "nin", "nun", "nün",
        "a", "e", "ya", "ye",
        "ı", "i", "u", "ü",
        "yı", "yi", "yu", "yü",
        "da", "de", "ta", "te",
        "dan", "den", "tan", "ten",
        "la", "le", "yla", "yle",
    }

    repeats = []

    for match in pattern.finditer(text):
        if fold(match["name"]) not in known:
            continue

        if fold(match["suffix"]) not in suffixes:
            continue

        start, end = match.span("name")

        # Zaten tespit edilmiş alanı tekrar ekleme.
        if any(
            start < entity.end and end > entity.start
            for entity in entities
        ):
            continue

        repeats.append(
            Entity(
                start,
                end,
                "PERSON",
                "Metin içi tekrar",
                "Aynı metindeki kişi tespitine dayanan "
                "ekli tekrar; kontrol gerekir",
            )
        )

    return repeats

def find_explicit_person_fields(text):
    name = r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){0,3}"

    patterns = [
        # İmza bölümüne yalnızca “çğr öztrk” yazılmış.
        # Adını “berk yılmaz” olarak yazmış.
        rf'\b(?:imza\s+bölüm(?:üne|ünde)|ad(?:ı|ını)|ism(?:i|ini))'
        rf'(?:\s+yalnızca)?\s*[:=]?\s*[“"]'
        rf'(?P<name>{name})[”"]',

        # “slm kr” imzasıyla göndermiş.
        rf'[“"](?P<name>{name})[”"]\s+imzasıyla\b',

        # Adı bir satırda ..., diğerinde ise ... olarak yazılmış.
        rf'\badı\b[^\n.!?;]{{0,160}}?\bdiğerinde\s+ise\s+'
        rf'(?P<name>{name})(?=\s+olarak\s+yaz)',
    ]

    result = []
    seen = set()

    for pattern in patterns:
        for match in re.finditer(pattern, text, re.I):
            start, end = match.span("name")

            if (start, end) in seen:
                continue

            seen.add((start, end))

            result.append(
                Entity(
                    start,
                    end,
                    "PERSON",
                    "Açık isim/imza bağlamı",
                    "Yazım hatalı olabilen alan değeri; "
                    "kişi kimliği doğrulanmaz",
                )
            )

    return result


def detect_people(text, predictions, threshold=0.50):
    found = find_explicit_person_fields(text)
    audit = []
    introductions = []

    def add_context(match, note):
        start, end = normalize_person(
            text, *match.span("name")
        )

        found.append(
            Entity(
                start,
                end,
                "PERSON",
                "Bağlam kuralı",
                note,
            )
        )

    # Açık isim alanlarında küçük harfle yazılmış isimler de kabul edilir.
    fields = list(FIELD.finditer(text))

    for match in fields:
        add_context(
            match,
            "Açık isim alanı; kullanıcı kontrolü gerekir",
        )

    for match in INTRO.finditer(text):
        if any(
            field.start() <= match.start() < field.end()
            for field in fields
        ):
            continue

        words = match["name"].split()
        bases = [
            re.split("['’]", word)[0]
            for word in words
        ]

        if any(fold(word) in NON_NAMES for word in bases):
            continue

        # Serbest tanıtım cümlesinde büyük harf bir destekleyici ipucudur.
            
        explicit_name = fold(match["cue"]) in {"adım", "ismim"}

        if not explicit_name and not all(
         word[0].isupper() for word in bases
        ):
            continue

        add_context(
            match,
            "Tanıtım ifadesindeki isim adayı; kesinlik garantisi yok",
        )
        introductions.append(match)

    for item in predictions:
        label = str(item.get("entity_group", "")).upper()

        if label not in {"PER", "PERSON"}:
            continue

        start = int(item["start"])
        end = int(item["end"])
        score = float(item["score"])

        if (
            not 0 <= start < end <= len(text)
            or not math.isfinite(score)
        ):
            raise ValueError(
                "Model geçersiz kişi aralığı veya puanı döndürdü."
            )

        row = {
            "Ham metin": text[start:end],
            "Başlangıç": start,
            "Bitiş": end,
            "Puan": round(score, 4),
        }

        start, end = normalize_person(text, start, end)
        decision = "Kabul"

        in_field = any(
            field.start("name") <= start < field.end("name")
            for field in fields
        )

        if not in_field:
            # Model "Ben Ahmet" işaretlediyse "Ben" kısmını çıkar.
            # Yalnızca "Ben" işaretlediyse bu model adayını reddet.
            # İsim kısmını yukarıdaki bağlam kuralı ayrıca yakalar.
            for match in introductions:
                if (
                    match.start("cue")
                    <= start
                    < match.start("name")
                ):
                    start = match.start("name")
                    decision = "Tanıtım sözcüğü aralıktan çıkarıldı"
                    break

            # "Ben öğrenciyim" gibi açık zamir kullanımları.
            # "Ad: Ben" veya "Ben geldi" otomatik olarak elenmez.
            if start < end and fold(text[start:end]) == "ben":
                after = text[end:]

                if re.match(
                    r"\s+(?:öğrenciyim|öğretmenim|mühendisim|doktorum|"
                    r"iyiyim|hazırım|geldim|gittim|çalışıyorum)\b",
                    after,
                    re.I,
                ):
                    start = end

        if start >= end:
            decision = "Reddedildi: tanıtım sözcüğü / zamir"

        elif score < threshold:
            decision = "Reddedildi: eşik altı"

        else:
            found.append(
                Entity(
                    start,
                    end,
                    "PERSON",
                    "Türkçe NER",
                    "Model tahmini; kullanıcı kontrolü gerekir",
                    score,
                )
            )

        row.update(
            {
                "İşlenen metin": (
                    text[start:end] if start < end else ""
                ),
                "Karar": decision,
            }
        )
        audit.append(row)

    found.extend(find_person_repeats(text, found))
    return found, audit