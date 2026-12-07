"""Türkçe kişisel bilgi adaylarını bulur ve maskeler."""

from dataclasses import dataclass, replace
import re
import unicodedata


LABELS = {
    "PERSON": "AD SOYAD",
    "PHONE": "TELEFON",
    "EMAIL": "E-POSTA",
    "TC": "TC KİMLİK",
    "IBAN": "IBAN",
}

# Özel bilgi yalnızca kullanıcı seçimiyle eklenir; otomatik sınıf değildir.
MASK_LABELS = {**LABELS, "CUSTOM": "ÖZEL BİLGİ"}

PRIORITY = {
    "CUSTOM": 0,
    "EMAIL": 5,
    "IBAN": 4,
    "TC": 3,
    "PHONE": 2,
    "PERSON": 1,
}

# Kesme işaretinden sonraki her sözcük ek değildir (örn. O'Connor).
PERSON_SUFFIXES = frozenset({
    "ın", "in", "un", "ün", "nın", "nin", "nun", "nün",
    "a", "e", "ya", "ye", "ı", "i", "u", "ü",
    "yı", "yi", "yu", "yü", "nı", "ni", "nu", "nü",
    "da", "de", "ta", "te", "dan", "den", "tan", "ten",
    "la", "le", "yla", "yle",
    "dır", "dir", "dur", "dür", "tır", "tir", "tur", "tür",
})

APOSTROPHES = "'’ʼ＇"
PERSON_LETTER = rf"[^\W\d_{APOSTROPHES}]"
PERSON_WORD = rf"{PERSON_LETTER}+(?:[{APOSTROPHES}]{PERSON_LETTER}+)*"
PERSON_ENDING = re.compile(
    rf"[{APOSTROPHES}](?P<ending>[A-Za-zÇĞİÖŞÜçğıöşü]+)$"
)


def strip_person_suffix(value):
    """Yalnızca son apostroftaki Türkçe eki ayırır; adın içini korur."""
    suffix = PERSON_ENDING.search(value)
    if suffix and suffix["ending"].translate(
        str.maketrans({"I": "ı", "İ": "i"})
    ).lower() in PERSON_SUFFIXES:
        return value[:suffix.start()]
    return value


# Konumlar özgün metinde [start, end) aralığıdır; bitiş karakteri kapsama dahil değildir.
@dataclass(frozen=True)
class Entity:
    start: int
    end: int
    label: str
    source: str
    note: str = ""
    score: float | None = None


def normalized(text):
    """Arama metnini normalize eder; orijinal konumları korur."""
    chars = []
    # Normalizasyonda genişleyen karakterler de özgün karakterin konumuna bağlanır.
    positions = []

    for i, char in enumerate(text):
        if unicodedata.category(char) == "Cf":
            continue

        for c in unicodedata.normalize("NFKC", char):
            if c.isdecimal():
                c = str(unicodedata.decimal(c))
            elif c in "‐‑‒–—−":
                c = "-"
            elif c.isspace() and c not in "\n\r":
                c = " "

            chars.append(c)
            positions.append(i)

    return "".join(chars), positions


def digits(value):
    return "".join(c for c in value if c in "0123456789")


def complete_number_end(value, digit_count):
    """Tam adayın sonunu bul; bitişik uzun sayıların içinden parça alma."""
    count = 0
    for index, char in enumerate(value):
        if char in "0123456789":
            count += 1
            if count == digit_count:
                end = index + 1
                if end == len(value) or value[end] in " \t":
                    return end
                return None
    return None


def incomplete_number_end(value, after, expected_digits, validator):
    """Eksik adaydan sonra açık yıl/tutar bağlamıyla yazılan sayıyı ayırır."""
    if validator(value):
        return None
    tail = re.search(r"[ \t]+(?P<number>[0-9]{3,})$", value)
    if not tail:
        return None
    prefix = value[:tail.start()]
    if not 2 <= len(digits(prefix)) < expected_digits:
        return None
    year = (
        re.fullmatch(r"(?:19|20)[0-9]{2}", tail['number'])
        and re.match(r"^[ \t]+yıl(?:ı|ında|ına|ından|ları|larında)?\b", after, re.I)
    )
    # Toplam hane tam aday uzunluğuna denk gelse de bitişik yazılmış eksik
    # adaydan sonra boşlukla ayrılan tutar ayrı sayıdır ("1234567 3200 TL").
    # Gruplanmış yazımlar ("TR00 0000 ... 00 TL") tam aday olarak kalır.
    contiguous_prefix = re.fullmatch(r"(?:TR[ \t-]*)?[0-9]+", prefix, re.I)
    amount = (
        (len(digits(value)) != expected_digits or contiguous_prefix)
        and re.match(r"^[ \t]*(?:(?:TL|lira|EUR|USD)\b|₺)", after, re.I)
    )
    return tail.start() if year or amount else None


def valid_tc(value):
    value = digits(normalized(value)[0])

    if not re.fullmatch(r"[1-9][0-9]{10}", value):
        return False

    n = list(map(int, value))

    tenth_valid = (
        7 * sum(n[:9:2]) - sum(n[1:8:2])
    ) % 10 == n[9]

    eleventh_valid = sum(n[:10]) % 10 == n[10]

    return tenth_valid and eleventh_valid


def valid_iban(value):
    value = re.sub(
        r"[\s-]", "", normalized(value)[0]
    ).upper()

    if not re.fullmatch(r"TR[0-9]{24}", value):
        return False

    moved = value[4:] + value[:4]
    number = "".join(
        str(ord(c) - 55) if c.isalpha() else c
        for c in moved
    )

    return int(number) % 97 == 1


NUMBERS = re.compile(
    r"(?<![0-9])(?:\+|\()?[0-9]"
    r"(?:[0-9 ()\t.\-]*[0-9])?(?![0-9])"
)

COMPLETE_PHONE = re.compile(
    r"(?<![0-9])"
    # "(0212) ..." yazımında açılış parantezini de kapsa; kapanış
    # parantezi yoksa parantezi metinde bırak.
    r"(?:(?:\+90|0090|90)[ .-]*|\((?=0[2-5][0-9]{2}\))0|0)?"
    r"\(?[2-5][0-9]{2}\)?"
    r"[ .-]*[0-9]{3}"
    r"[ .-]*[0-9]{2}"
    r"[ .-]*[0-9]{2}"
    r"(?![0-9])"
)

# Standart, @ çevresinde boşluk bulunan ve [at]/[dot]
# ya da (at)/(dot) ile yazılmış e-posta adayları.
EMAIL = re.compile(
    r"[\w!#$%&'*+/=?^`{|}~.-]+"
    r"[ \t]*(?:@|\[at\]|\(at\))[ \t]*[\w-]+"
    r"(?:"
    r"\.[\w-]+"
    r"|[ \t]*(?:\[dot\]|\(dot\))[ \t]*[\w-]+"
    r")+",
    re.UNICODE | re.I,
)

IBAN = re.compile(
    r"TR[ \t-]*[0-9](?:[0-9 \t-]*[0-9])?",
    re.I,
)

PHONE_PRE = re.compile(
    r"(?:telefon(?:um|unuz|u)?"
    r"|tel"
    r"|cep(?:\s+telefon(?:um|unuz|u)?)?"
    r"|gsm|whatsapp|irtibat|iletişim)"
    r"(?:\s*(?:numara(?:m|nız|sı)(?:ın|in)?|no(?:su)?))?"
    r"(?:\s+alanında)?"
    r"\s*(?:ise\s+)?"
    r"[:=/\-]?\s*$",
    re.I,
)

PHONE_POST = re.compile(
    r"^\s*(?:"
    r"numarasından\s*(?:ulaş\w*|ara\w*)"
    r"|numara(?:m|sı|nız)\b"
    r"|(?:['’]?(?:dan|den|tan|ten)\s*)?"
    r"(?:arayın|arayınız|ulaşabilirsiniz)\b"
    r")",
    re.I,
)

TC_PRE = re.compile(
    r"\b(?:t\.?\s*c\.?\s*(?:kimlik)?|tckn|kimlik)"
    r"(?:\s*(?:numara(?:mız|nız|sı|m)?(?:ın|in)?|no(?:su)?))?"
    r"(?:\s+(?:"
    r"alanında|alaninda|"
    r"hanesinde|"
    r"bölümünde|bolumunde|"
    r"kısmında|kisminda|"
    r"satırında|satirinda"
    r"))?"
    r"\s*(?:ise\s+)?[:=/\-]?\s*$",
    re.I,
)
TC_POST = re.compile(
    r"^\s*(?:tckn|kimlik\s*numara\w*)",
    re.I,
)

IBAN_PRE = re.compile(
    r"iban"
    r"(?:\s*(?:numara(?:m|sı|nız)|no))?"
    r"\s*[:=/\-]?\s*$",
    re.I,
)

# Bu bağlamlarda sayıyı sırf telefon/kimlik biçimine
# benzediği için maskeleme.
NON_PII_PRE = re.compile(
    r"\b(?:başvuru|sipariş|ürün(?:\s+seri)?"
    r"|seri|kayıt|dosya|takip|referans|fatura)"
    r"\s*(?:numara(?:m|mız|nız|sı)?"
    r"|no(?:su)?|kod(?:um|umuz|unuz|u)?)"
    r"\s*[:=/\-]?\s*$",
    re.I,
)

# Harf-rakam karışıklığı içerebilen telefon adayı.
OCR_NUMBER = re.compile(
    r"(?<!\w)(?:\+|\()?[0-9OoIıl]"
    r"(?:[0-9OoIıl ()\t.\-]*[0-9OoIıl])?"
    r"(?!\w)"
)

OCR_MAP = str.maketrans({
    "O": "0",
    "o": "0",
    "I": "1",
    "ı": "1",
    "l": "1",
})

NAME_FIELD = re.compile(
    r"(?:\b(?:ad\s*soyad[ıi]?"
    r"|isim\s*soyisim|adım\s*soyadım))"
    r"\s*[:=]\s*"
    r"([^\W\d_]+(?:[ \t]+[^\W\d_]+){0,3})"
    r"(?=\s*(?:"
    r"$|[\n\r,;.!]"
    r"|(?:telefon|tel|e-?posta|mail|iban|tckn|tc)\s*[:=]"
    r"))",
    re.I,
)


def phone_shape(raw):
    d = digits(raw)

    if raw.startswith("+"):
        if not d.startswith("90"):
            return False, False
        local = d[2:]
    elif d.startswith("0090"):
        local = d[4:]
    elif d.startswith("90") and len(d) in (11, 12, 13):
        local = d[2:]
    elif d.startswith("0"):
        local = d[1:]
    else:
        local = d

    exact = len(local) == 10 and local[0] in "2345"
    candidate = len(local) in (9, 10, 11)

    return exact, candidate


INCOMPLETE_PHONE_START = re.compile(
    r"^(?:0[2-5][0-9]{2}|[2-5][0-9]{2}|\+90|0090|90)(?![0-9])"
)


def incomplete_phone_prefix(raw):
    """Açık bağlamdaki eksik telefonu sonraki sayı grubundan ayırır."""
    for gap in reversed(list(re.finditer(r"[ \t]+", raw))):
        if gap.start() > 40:
            continue
        prefix = raw[:gap.start()].translate(OCR_MAP)
        if not INCOMPLETE_PHONE_START.match(prefix):
            continue
        exact, candidate = phone_shape(prefix)
        if candidate and not exact:
            return gap.start()
    return None


NUMBER_WORD = (
    r"(?:sıfır|sifir|bir|iki|üç|uc|dört|dort|beş|bes|altı|alti|"
    r"yedi|sekiz|dokuz|on|yirmi|otuz|kırk|kirk|elli|altmış|altmis|"
    r"yetmiş|yetmis|seksen|doksan|yüz|yuz)"
)

# En az üç sayı sözcüğü; boşluk veya virgülle ayrılabilir.
WRITTEN_NUMBERS = re.compile(
    rf"(?<!\w){NUMBER_WORD}(?!\w)"
    rf"(?:[ \t]+(?:,[ \t]*)?{NUMBER_WORD}(?!\w)"
    rf"|[ \t]*,[ \t]*{NUMBER_WORD}(?!\w)){{2,}}",
    re.I,
)

WRITTEN_PHONE_PRE = re.compile(
    r"\b(?:telefon(?:um|unuz|u)?|tel|gsm"
    r"|cep(?:\s+telefon(?:um|unuz|u)?)?)"
    r"(?:\s*(?:numara(?:m|mız|nız|sı)?|no(?:su)?))?"
    r"(?:\s+alanında)?"
    r"(?:\s+(?:ise|şöyle))?"
    r"\s*[:=/\-]?\s*[\"“]?\s*$"
    r"|\bnumaram\s*[:=/\-]?\s*[\"“]?\s*$",
    re.I,
)

WRITTEN_PHONE_POST = re.compile(
    r"^[ \t]*(?:numarasından|numarasıyla)"
    r"[ \t]+(?:ulaş\w*|ara\w*)\b",
    re.I,
)

WRITTEN_OTHER_PRE = re.compile(
    r"\b(?:sıra|öğrenci|oda|masa|koltuk|bilet)"
    r"\s+numara(?:m|sı)?\s*[:=]?\s*$",
    re.I,
)


def detect_rules(text, protective=True):
    clean, positions = normalized(text)
    found = []
    reserved = []

    def add(start, end, label, note, source="Kural"):
        if start < end:
            found.append(
                Entity(
                    start=positions[start],
                    end=positions[end - 1] + 1,
                    label=label,
                    source=source,
                    note=note,
                )
            )

    def context(start, end):
        before = re.split(
            r"[\n\r;!?]",
            clean[max(0, start - 70):start],
        )[-1]

        after = re.split(
            r"[\n\r;!?]",
            clean[end:end + 70],
        )[0]

        return before, after

    # 1. E-posta adayları.
    for match in EMAIL.finditer(clean):
        raw = match.group()
        value = raw.strip(".")

        canonical = re.sub(
            r"\[at\]|\(at\)", "@", value, flags=re.I
        )
        canonical = re.sub(
            r"\[dot\]|\(dot\)", ".", canonical, flags=re.I
        )
        canonical = re.sub(r"[ \t]+", "", canonical)

        if not value or not re.search(
            r"\.[^\W\d_]{2,}$", canonical
        ):
            continue

        start = match.start() + len(raw) - len(raw.lstrip("."))
        end = start + len(value)

        add(
            start,
            end,
            "EMAIL",
            "E-posta adayı; boşluklu ve [at]/[dot] yazımları desteklenir",
        )
        reserved.append((start, end))

    # Açık e-posta alanında eksik alan adı.
    for match in re.finditer(r"[\w.+-]+@[\w.-]+", clean):
        before, _ = context(match.start(), match.end())

        email_context = re.search(
            r"(?:e-?posta(?:m)?|e-?mail(?:im)?|mail(?:im)?)"
            r"\s*[:=]\s*$",
            before,
            re.I,
        )

        if email_context:
            end = (
                match.end()
                - len(match.group())
                + len(match.group().rstrip("."))
            )

            overlapping = any(
                match.start() < b and end > a
                for a, b in reserved
            )

            if not overlapping:
                add(
                    match.start(), end, "EMAIL",
                    "Açık e-posta alanında şüpheli adres",
                )
                reserved.append((match.start(), end))

    # 2. IBAN adayları.
    for match in IBAN.finditer(clean):
        # TR sonrasındaki 24 rakamdan sonra gelen ayrı sayıyı koru.
        _, after = context(match.start(), match.end())
        cutoff = incomplete_number_end(match.group(), after, 24, valid_iban)
        cutoff = cutoff or complete_number_end(match.group(), 24)
        end = match.start() + cutoff if cutoff else match.end()
        candidate = clean[match.start():end]
        before, after = context(match.start(), end)
        count = len(digits(candidate))
        ok = valid_iban(candidate)
        plausible = 23 <= count <= 25
        explicit_candidate = bool(
            IBAN_PRE.search(before)
            or re.search(
                r"""^[ \t]*["”']?[ \t]*(?:numaralı[ \t]+)?iban\b""",
                after,
                re.I,
            )
        )

        if ok or (
            protective and (plausible or explicit_candidate)
        ):
            add(
                match.start(),
                end,
                "IBAN",
                "Kontrol basamakları uygun"
                if ok else "Şüpheli TR IBAN adayı",
            )
            reserved.append((match.start(), end))

    # Telefon bağlamında yazıyla belirtilen numaralar.
    for match in WRITTEN_NUMBERS.finditer(clean):
        start, end = match.span()

        if any(
            start < b and end > a
            for a, b in reserved
        ):
            continue

        before, after = context(start, end)
        nearby = before.rstrip(' \t"“”')

        # Başvuru, kimlik, sıra vb. numaralarını telefon sayma.
        if (
            NON_PII_PRE.search(nearby)
            or TC_PRE.search(nearby)
            or WRITTEN_OTHER_PRE.search(nearby)
        ):
            continue

        phone_context = (
            WRITTEN_PHONE_PRE.search(before)
            or WRITTEN_PHONE_POST.search(after)
        )

        if not phone_context:
            continue

        # Açık miktar/birim ifadelerini koru.
        if re.match(
            r"^[ \t]*(?:TL|lira|adet|kişi|yıl|yaş|metre)\b",
            after,
            re.I,
        ):
            continue

        add(
            start,
            end,
            "PHONE",
            "Telefon bağlamında yazıyla belirtilmiş sayı adayı",
            "Bağlam kuralı",
        )

        reserved.append((start, end))

    # 3. Harf-rakam karışıklığı: telefon biçimi ve bağlamı birlikte değerlendir.
    for match in OCR_NUMBER.finditer(clean):
        raw = match.group()
        if not any(c in "OoIıl" for c in raw):
            continue
        corrected = raw.translate(OCR_MAP)
        complete = list(COMPLETE_PHONE.finditer(corrected))
        if complete:
            spans = [
                (match.start() + piece.start(), match.start() + piece.end())
                for piece in complete
            ]
        else:
            before, _ = context(match.start(), match.end())
            cutoff = (
                incomplete_phone_prefix(raw)
                if PHONE_PRE.search(before) else None
            )
            spans = (
                [(match.start(), match.start() + cutoff)]
                if cutoff else [match.span()]
            )

        for start, end in spans:
            candidate_raw = clean[start:end]
            if (
                not any(c in "OoIıl" for c in candidate_raw)
                or sum(c.isdigit() for c in candidate_raw) < 3
                or any(start < b and end > a for a, b in reserved)
            ):
                continue

            before, after = context(start, end)
            candidate_corrected = candidate_raw.translate(OCR_MAP)
            exact, candidate = phone_shape(candidate_corrected)
            # Telefon veya kod etiketinden sonra açılmış tırnakları ayır.
            nearby = before.rstrip(" \t\"“”‘’")
            phone_context = bool(
                PHONE_PRE.search(nearby) or PHONE_POST.search(after)
            )
            code_context = bool(
                NON_PII_PRE.search(nearby)
                or re.search(
                    r"\bkod(?:u|um)?\s*[:=/\-]?\s*$",
                    nearby,
                    re.I,
                )
            )
            strong_shape = (
                exact
                and candidate_corrected.startswith(("0", "+90", "90"))
            )

            if (phone_context and candidate) or (strong_shape and not code_context):
                add(
                    start,
                    end,
                    "PHONE",
                    "O/0 ve I/ı/l/1 dönüşümü sonrası telefon adayı",
                    "Bağlam kuralı",
                )
                reserved.append((start, end))

    # Kısmen gizlenmiş değerleri önce bütün olarak ayır. Sıkı modda
    # doğrulanamayan kimlikleri atla, fakat açık rakamlarını yeniden yorumlama.
    partial = re.compile(
        r"(?<![\w*])(?:\+?[0-9*]+)(?:[ \t-]+[0-9*]+)*(?![\w*])"
    )

    for match in partial.finditer(clean):
        raw = match.group()
        compact = re.sub(r"[ \t-]", "", raw)

        if "*" not in compact or not any(c.isdigit() for c in compact):
            continue

        start, end = match.span()

        if any(start < b and end > a for a, b in reserved):
            continue

        before, after = context(start, end)

        nearby = re.sub(
            r"\s+(?:yalnızca|sadece)\s*$",
            "",
            before,
            flags=re.I,
        ).rstrip(' \t"“”')

        reserved.append((start, end))

        if NON_PII_PRE.search(nearby):
            continue

        if TC_PRE.search(nearby):
            if protective and len(compact) == 11:
                add(
                    start,
                    end,
                    "TC",
                    "Kimlik bağlamında kısmen gizlenmiş aday",
                )

        elif PHONE_PRE.search(nearby) or PHONE_POST.search(after):
            # Yıldızlar bilinmeyen rakamlardır; bir numara yeniden oluşturulmaz.
            shape, _ = phone_shape(compact.replace("*", "0"))

            if shape:
                add(
                    start,
                    end,
                    "PHONE",
                    "Telefon bağlamında kısmen gizlenmiş aday",
                )

    # Bulunan alanları sayısal aramadan çıkar.
    # Konumların değişmemesi için aynı uzunlukta karakter kullan.
    numeric_text = list(clean)

    for start, end in reserved:
        numeric_text[start:end] = "X" * (end - start)

    numeric_text = "".join(numeric_text)
    number_matches = []

    number_chunks = list(NUMBERS.finditer(numeric_text))
    for whole in number_chunks:
        # Kimlik adayını telefon parçalarına ayırmadan önce sınırlandır.
        # Kalan sayı grupları da bağımsız olarak taranmaya devam eder.
        before, after = context(whole.start(), whole.end())
        cutoff = None
        if TC_PRE.search(before):
            cutoff = incomplete_number_end(whole.group(), after, 11, valid_tc)
        cutoff = cutoff or complete_number_end(whole.group(), 11)
        if cutoff and (
            TC_PRE.search(before) or TC_POST.search(after)
            or (
                valid_tc(whole.group()[:cutoff])
                and not NON_PII_PRE.search(before)
                and not PHONE_PRE.search(before)
                and not PHONE_POST.search(after)
            )
        ):
            end = whole.start() + cutoff
            number_matches.extend(NUMBERS.finditer(numeric_text, whole.start(), end))
            number_chunks.extend(NUMBERS.finditer(numeric_text, end, whole.end()))
            continue
        pieces = list(COMPLETE_PHONE.finditer(
            clean, whole.start(), whole.end()
        ))
        if not pieces:
            before, _ = context(whole.start(), whole.end())
            cutoff = (
                incomplete_phone_prefix(whole.group())
                if PHONE_PRE.search(before) else None
            )
            if cutoff:
                number_matches.extend(NUMBERS.finditer(
                    numeric_text, whole.start(), whole.start() + cutoff,
                ))
                number_matches.extend(NUMBERS.finditer(
                    numeric_text, whole.start() + cutoff, whole.end(),
                ))
            else:
                number_matches.append(whole)
            continue

        cursor = whole.start()
        for piece in pieces:
            number_matches.extend(
                NUMBERS.finditer(numeric_text, cursor, piece.start())
            )
            number_matches.append(piece)
            cursor = piece.end()
        number_matches.extend(
            NUMBERS.finditer(numeric_text, cursor, whole.end())
        )

    # 4. Telefon, kimlik ve sıradan kayıt numarası ayrımı.
    for match in number_matches:
        if any(
            match.start() < end and match.end() > start
            for start, end in reserved
        ):
            continue

        raw = match.group()
        d = digits(raw)
        before, after = context(match.start(), match.end())

        tc_context = bool(
            TC_PRE.search(before) or TC_POST.search(after)
        )
        phone_context = bool(
            PHONE_PRE.search(before) or PHONE_POST.search(after)
        )

        if tc_context:
            if valid_tc(d) or protective:
                add(
                    match.start(),
                    match.end(),
                    "TC",
                    "Kimlik bağlamı; kontrol basamağı/sayı adayı",
                )
            continue

        exact, candidate = phone_shape(raw)

        if phone_context and candidate:
            add(
                match.start(),
                match.end(),
                "PHONE",
                "Telefon bağlamı; eksik/fazla hane içerebilir",
                "Bağlam kuralı",
            )

        elif NON_PII_PRE.search(before):
            continue

        elif valid_tc(d):
            add(
                match.start(),
                match.end(),
                "TC",
                "Kontrol basamakları uygun; kimlik sahipliği doğrulanmaz",
            )

        elif exact:
            add(
                match.start(),
                match.end(),
                "PHONE",
                "Türkiye telefon biçimi; hat sahipliği doğrulanmaz",
            )

    # Diğer kodlarla uyumluluk için açık isim alanı kuralı.
    for match in NAME_FIELD.finditer(clean):
        add(
            match.start(1),
            match.end(1),
            "PERSON",
            "Açık ad-soyad alanı",
            "Bağlam kuralı",
        )

    return found


def normalize_person(text, start, end):
    while start < end and text[start].isspace():
        start += 1

    while end > start and (
        text[end - 1].isspace()
        or text[end - 1] in ".,;:!?"
    ):
        end -= 1

    if start >= end:
        return start, start
    prediction_start = start

    def letter(char):
        category = unicodedata.category(char)
        return char not in APOSTROPHES and (
            char.isalpha()
            or category.startswith("M")
            or category == "Cf"
        )

    if not any(letter(char) for char in text[start:end]):
        return start, start

    def name_character(index):
        if text[index] in APOSTROPHES:
            # Çevreleyen tırnakları değil, yalnızca sözcük içini birleştir.
            return (
                0 < index < len(text) - 1
                and letter(text[index - 1])
                and letter(text[index + 1])
            )
        return letter(text[index])

    while (
        start > 0
        and start < len(text)
        and name_character(start - 1)
        and name_character(start)
    ):
        start -= 1

    while (
        0 < end < len(text)
        and name_character(end - 1)
        and name_character(end)
    ):
        end += 1

    end = start + len(strip_person_suffix(text[start:end]))
    if prediction_start >= end:
        # Model yalnızca eki işaretlediyse bunu isim kanıtı sayma.
        return prediction_start, prediction_start

    return start, end


def from_ner(text, predictions, threshold=0.50):
    result = []

    for item in predictions:
        label = item.get("entity_group", "").upper()

        if label not in {"PER", "PERSON"}:
            continue

        score = float(item["score"])
        start = int(item["start"])
        end = int(item["end"])

        if score < threshold:
            continue

        if not 0 <= start < end <= len(text):
            continue

        start, end = normalize_person(text, start, end)

        if start < end:
            result.append(
                Entity(
                    start=start,
                    end=end,
                    label="PERSON",
                    source="Türkçe NER",
                    note="Model tahmini; doğruluk garantisi değildir",
                    score=score,
                )
            )

    return result


# Tür filtresi birleşimden önce uygulanır; seçilmeyen bir tür maske aralığını genişletemez.
def resolve(entities, text_length, selected=None):
    selected = set(
        MASK_LABELS if selected is None else selected
    )

    ordered = sorted(
        (
            entity
            for entity in entities
            if entity.label in selected
            and entity.label in MASK_LABELS
            and 0 <= entity.start < entity.end <= text_length
        ),
        key=lambda entity: (entity.start, entity.end),
    )

    result = []

    for entity in ordered:
        if not result or entity.start >= result[-1].end:
            result.append(entity)
            continue

        previous = result.pop()

        winner = max(
            (previous, entity),
            key=lambda item: (
                PRIORITY[item.label],
                item.end - item.start,
            ),
        )

        result.append(
            replace(
                winner,
                start=min(previous.start, entity.start),
                # Çakışan alanın kuyruğunda kişisel bilgi kalmaması için birleşimi kapsa.
                end=max(previous.end, entity.end),
            )
        )

    return result


def person_key(value):
    """Yazım varyantlarını eşleştirir; kısa adlardan kimlik çıkarımı yapmaz."""
    value = unicodedata.normalize("NFC", value)
    value = value.translate(str.maketrans({char: "'" for char in APOSTROPHES}))
    value = value.translate(str.maketrans({"I": "ı", "İ": "i"})).lower()
    return " ".join(value.split())


def numbered_person_labels(text, entities, existing=None):
    """Önceki numaraları korur; eşleşme aynı ad metnine dayanır."""
    # Silinen veya seçimi kaldırılan adların numaralarını başka adlara yeniden verme.
    aliases = dict(existing or {})
    for entity in sorted(entities, key=lambda item: item.start):
        if entity.label == "PERSON" and 0 <= entity.start < entity.end <= len(text):
            key = person_key(text[entity.start:entity.end])
            if key not in aliases:
                aliases[key] = f"[KİŞİ_{len(aliases) + 1}]"
    return aliases


# Özgün metnin dilimlerini biriktir; değişen maske uzunlukları sonraki konumları kaydırmasın.
def mask(text, entities, person_aliases=None):
    parts = []
    last = 0

    for entity in resolve(entities, len(text)):
        replacement = "[" + MASK_LABELS[entity.label] + "]"
        # Numaralı etiketler yalnızca kişileri etkiler; diğer bilgi türlerinin maskesi sabittir.
        if entity.label == "PERSON" and person_aliases is not None:
            replacement = person_aliases.get(person_key(text[entity.start:entity.end]), replacement)
        parts.extend([
            text[last:entity.start],
            replacement,
        ])
        last = entity.end

    return "".join(parts) + text[last:]
