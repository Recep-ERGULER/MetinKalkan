"""Basit sentetik başlangıç verisi. Akademik bağımsız test yerine geçmez."""

import argparse
import json
import random
import re
from pathlib import Path

from ..config import DATA_DIR

# Şablon aileleri ve ad havuzları bölümler arasında ayrıdır.
TEMPLATES = {
    'train': [
        'Ben {PERSON}. Mailim {EMAIL}; telefonum {PHONE}.',
        'Başvuran: {PERSON}\nİletişim: {EMAIL}',
        'Lütfen {PERSON} ile {PHONE} üzerinden görüşün.',
        'Kimlik no: {TC}. Ödeme hesabı: {IBAN}.',
        'Teslimat için {PHONE} numarasını arayın.',
        'E-posta adresimi {EMAIL} olarak güncelleyin.',
    ],
    'dev': [
        'Geri dönüş bekleyen {PERSON}, {EMAIL} adresini bıraktı.',
        'Kayıt formunda TC: {TC}; IBAN: {IBAN}; tel: {PHONE}.',
    ],
    'test': [
        'İtirazı gönderen {PERSON}; yanıtların {EMAIL} adresine iletilmesini rica ediyor.',
        'İade talebi / iletişim {PHONE} / TCKN: {TC} / hesap {IBAN}.',
    ],
}
NAMES = {
    'train': ['Ahmet Yılmaz', 'Ayşe Karaca', 'Mehmet Demir', 'Zeynep Kaya'],
    'dev': ['Selin Aydın', 'Emre Koç'],
    'test': ['Deniz Aksoy', 'Ece Arslan'],
}
NEGATIVES = {
    'train': ['Bugün toplantı yapılacak.', 'Ürün stokta yok.'],
    'dev': ['Sipariş numaram 12345678901.', 'Saat 15.30 uygun.'],
    'test': ['Deniz bugün çok dalgalı.', 'Adres bilgisi ayrıca gönderilecek.'],
}

# Şablon veya üretim mantığı değiştiğinde raporların kaynağını ayırt etmek için sürüm tutulur.
DATASET_VERSION = 2

TEMPLATES['train'] += [
    'Ad Soyad: {PERSON}. {PERSON} tekrar aradı.',
    "{PERSON}'ın dosyasını {EMAIL} adresine gönderin.",
    'TC: {TC} 2026 yılında kaydedildi. IBAN: {IBAN} 1500 TL için yazıldı.',
    'Telefon: {PHONE}\nAlternatif iletişim: {EMAIL}',
]
TEMPLATES['dev'] += [
    'Adı: {PERSON}. Daha sonra {PERSON} mesaj bıraktı.',
    "Not: {PERSON}'ın başvurusu onaylandı; e-posta: {EMAIL}.",
    'Kimlik: {TC} 2025 yılında kontrol edildi.',
    'IBAN: {IBAN} 2500 TL iade için belirtildi.',
    'Telefon: {PHONE} 2024 yılında güncellendi.',
    'Görüşme için {PERSON} ile iletişim kurun: {PHONE}.',
    'Yeni adresim {EMAIL}; eski adres yerine bunu kullanın.',
    'Hesap bilgisi: {IBAN}. Kimlik numarası: {TC}.',
]
TEMPLATES['test'] += [
    'Ad: {PERSON}. Görüşmeye {PERSON} katıldı.',
    "Ekte {PERSON}'ın raporu var. Yanıt adresi: {EMAIL}.",
    'TCKN: {TC} 2023 yılında sisteme eklendi.',
    'IBAN: {IBAN} 3200 TL ödeme için kullanılacak.',
    'Tel: {PHONE} 2022 yılında bildirildi.',
    'Randevu sahibi {PERSON}; ulaşılacak telefon: {PHONE}.',
    'Yazılı yanıtınızı {EMAIL} adresinden bekliyorum.',
    'Ödeme alıcısı {PERSON}. IBAN: {IBAN}; TC: {TC}.',
]
NAMES['train'] += ['Ali Çelik', 'Elif Şahin', 'Mustafa Arslan', 'Fatma Yıldız']
NAMES['dev'] += ['Burak Tekin', 'İrem Güneş', 'Cem Özkan', 'Derya Yalçın', 'Onur Erdem', 'Seda Taş']
NAMES['test'] += ['Özge Acar', 'Uğur Şen', 'İlker Doğan', 'Şule Eren', 'Gökçe Tunç', 'Oğuz Sezer']
NEGATIVES['train'] += [
    'Sipariş numarası: 5551234567.',
    'Fatura no: 12345678950.',
    'Toplam 1500 TL; teslimat 2026 yılında.',
]
NEGATIVES['dev'] += [
    'Referans kodu: 5559876543.',
    'Ürün seri no: 12345678950.',
    'Tutar 2500 TL, toplantı 09.45 saatinde.',
]
NEGATIVES['test'] += ['Takip numarası: 5557654321.', 'Dosya numarası: 12345678950.', 'Ödeme 3200 TL, tarih 28.10.2026.']


def identity_values(rng):
    """Kontrol basamakları doğru/bozuk, rastgele kurmaca adaylar üretir."""
    n = [rng.randrange(1, 10)] + [rng.randrange(10) for _ in range(8)]
    n.append((7 * sum(n[::2]) - sum(n[1::2])) % 10)
    n.append(sum(n) % 10)
    # Geçersiz örnekte yalnızca son basamağı değiştirerek biçimi geçerli adayla aynı tut.
    tc_valid = rng.choice((True, False))
    if not tc_valid:
        n[-1] = (n[-1] + 1) % 10
    tc = ''.join(map(str, n))
    if rng.choice((True, False)):
        tc = ' '.join((tc[:3], tc[3:6], tc[6:9], tc[9:]))

    bban = ''.join(str(rng.randrange(10)) for _ in range(22))
    # TR harflerinin sayısal karşılığı ve sıfır kontrol basamaklarıyla MOD-97 hesabı yapılır.
    check = 98 - int(bban + '292700') % 97
    iban = f'TR{check:02}{bban}'
    iban_valid = rng.choice((True, False))
    if not iban_valid:
        iban = iban[:-1] + str((int(iban[-1]) + 1) % 10)
    if rng.choice((True, False)):
        iban = ' '.join(iban[i : i + 4] for i in range(0, len(iban), 4))
    # Bu doğrulama bilgisi gerçek kimlik veya hesap varlığını değil kontrol basamağını belirtir.
    return tc, iban, {'TC': tc_valid, 'IBAN': iban_valid}


def contact_values(rng, split, index):
    area = rng.choice(('555', '532', '212', '312'))
    number = f'{rng.randrange(100, 1000)}{rng.randrange(1000, 10000)}'
    phone = rng.choice(
        (
            f'0{area} {number[:3]} {number[3:5]} {number[5:]}',
            f'+90 ({area}) {number[:3]}-{number[3:]}',
            f'0090 {area} {number}',
            f'0{area}{number}',
        )
    )
    user = f'{split}.ornek{index}'
    email = rng.choice(
        (
            f'{user}@example.com',
            f'{user}+bildirim@example.com',
            f'{user} [at] example [dot] com',
            f'{user} @ example.com',
        )
    )
    return phone, email


def generate(count=3000, seed=42):
    if not isinstance(count, int) or isinstance(count, bool) or count < 20:
        raise ValueError('En az 20 örnek üretin.')
    # Sabit seed kullanılarak her çalıştırmada aynı sentetik verilerin üretilmesi sağlanır.
    # Yerel üreteç, başka modüllerin rastgele sayı durumunu değiştirmeden tekrar üretim sağlar.
    rng = random.Random(seed)
    result = []

    # Veri kümesi %70 eğitim, %15 doğrulama ve %15 test olarak ayrılır.
    sizes = {'train': int(count * 0.7), 'dev': int(count * 0.15)}
    sizes['test'] = count - sum(sizes.values())

    # Her veri bölümüne ait örnekler birbirinden bağımsız olarak oluşturulur.
    for split, size in sizes.items():
        for i in range(size):
            # Kişisel bilgi alanları için sentetik örnek değerler hazırlanır.
            # Rakamlar rastgele test girdileridir, gerçek hat/hesap olmadığı garanti edilemez.
            tc, iban, checks = identity_values(rng)
            phone, email = contact_values(rng, split, i)
            values = {'PERSON': rng.choice(NAMES[split]), 'EMAIL': email, 'PHONE': phone, 'TC': tc, 'IBAN': iban}

            # Her 5 örnekten biri kişisel bilgi içermeyen negatif şablondan seçilir.
            # Diğer örneklerde kişisel bilgi alanları içeren şablonlar kullanılır.
            if i % 5 == 0:
                template = rng.choice(NEGATIVES[split])
                family = 'negative'
            else:
                family = rng.randrange(len(TEMPLATES[split]))
                template = TEMPLATES[split][family]

            # Metin oluşturulurken kişisel bilgilerin karakter konumları kaydedilir.
            # Konumları sonradan metin arayarak bulma; tekrar eden aynı değerler ayrı alanlardır.
            chunks = []
            entities = []
            pos = 0
            end = 0

            # Şablondaki {PERSON}, {PHONE} gibi alanlar gerçek örnek değerleriyle değiştirilir.
            for m in re.finditer(r'\{([A-Z]+)\}', template):
                literal = template[end : m.start()]
                chunks.append(literal)
                pos += len(literal)
                label = m.group(1)
                value = values[label]
                chunks.append(value)

                # Başlangıç, bitiş ve etiket bilgileri değerlendirme için saklanır.
                entities.append({'start': pos, 'end': pos + len(value), 'label': label, 'text': value})
                pos += len(value)
                end = m.end()

            # Şablonun son alanından sonra kalan metin eklenir.
            chunks.append(template[end:])

            # Oluşturulan metin ve doğru etiketler tek bir veri kaydında tutulur.
            result.append(
                {
                    'id': f'{split}-{i:05}',
                    'split': split,
                    'template_family': f'{split}-{family}',
                    'synthetic': True,
                    'text': ''.join(chunks),
                    'entities': entities,
                    'dataset_version': DATASET_VERSION,
                    'seed': seed,
                    'checksum_valid': {
                        label: checks[label] for label in checks if any(e['label'] == label for e in entities)
                    },
                }
            )

    return result


def main():
    """Komut satırı: sentetik veriyi JSONL olarak yazar."""
    parser = argparse.ArgumentParser(description='Sentetik değerlendirme verisi üretir.')
    parser.add_argument('--count', type=int, default=3000)
    parser.add_argument('--output', default=str(DATA_DIR / 'sentetik_baslangic.jsonl'))
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()

    # Çok küçük veri kümelerinin oluşturulması engellenir.
    if args.count < 20:
        parser.error('En az 20 örnek üretin.')

    # Çıktı klasörü hazırlanır ve veriler JSONL biçiminde UTF-8 olarak kaydedilir.
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = generate(args.count, args.seed)
    output.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    print(f'{args.count} sentetik başlangıç örneği yazıldı: {output}')


if __name__ == '__main__':
    main()
