"""Basit sentetik başlangıç verisi. Akademik bağımsız test yerine geçmez."""
import argparse
import json
import random
import re
from pathlib import Path

# Şablon aileleri ve ad havuzları bölümler arasında ayrıdır.
TEMPLATES = {
 'train': ['Ben {PERSON}. Mailim {EMAIL}; telefonum {PHONE}.', 'Başvuran: {PERSON}\nİletişim: {EMAIL}', 'Lütfen {PERSON} ile {PHONE} üzerinden görüşün.', 'Kimlik no: {TC}. Ödeme hesabı: {IBAN}.', 'Teslimat için {PHONE} numarasını arayın.', 'E-posta adresimi {EMAIL} olarak güncelleyin.'],
 'dev': ['Geri dönüş bekleyen {PERSON}, {EMAIL} adresini bıraktı.', 'Kayıt formunda TC: {TC}; IBAN: {IBAN}; tel: {PHONE}.'],
 'test': ['İtirazı gönderen {PERSON}; yanıtların {EMAIL} adresine iletilmesini rica ediyor.', 'İade talebi / iletişim {PHONE} / TCKN: {TC} / hesap {IBAN}.']}
NAMES={'train':['Ahmet Yılmaz','Ayşe Karaca','Mehmet Demir','Zeynep Kaya'], 'dev':['Selin Aydın','Emre Koç'], 'test':['Deniz Aksoy','Ece Arslan']}
NEGATIVES={'train':['Bugün toplantı yapılacak.', 'Ürün stokta yok.'], 'dev':['Sipariş numaram 12345678901.', 'Saat 15.30 uygun.'], 'test':['Deniz bugün çok dalgalı.', 'Adres bilgisi ayrıca gönderilecek.']}


def generate(count=3000, seed=42):
    rng=random.Random(seed)
    result=[]
    sizes={'train':int(count*.7),'dev':int(count*.15)}
    sizes['test']=count-sum(sizes.values())
    for split,size in sizes.items():
        for i in range(size):
            # Rakamlar rastgele test girdileridir, gerçek hat/hesap olmadığı garanti edilemez.
            values={'PERSON':rng.choice(NAMES[split]), 'EMAIL':f'{split}.ornek{i}@example.com', 'PHONE':f'0555 {rng.randrange(100,1000)} {rng.randrange(10,100)} {rng.randrange(10,100)}', 'TC':'12345678901', 'IBAN':'TR00 0000 0000 0000 0000 0000 00'}
            if i%5==0:
                template=rng.choice(NEGATIVES[split]); family='negative'
            else:
                family=rng.randrange(len(TEMPLATES[split])); template=TEMPLATES[split][family]
            chunks=[]; entities=[]; pos=0; end=0
            for m in re.finditer(r'\{([A-Z]+)\}',template):
                literal=template[end:m.start()]; chunks.append(literal); pos+=len(literal)
                label=m.group(1); value=values[label]; chunks.append(value)
                entities.append({'start':pos,'end':pos+len(value),'label':label}); pos+=len(value); end=m.end()
            chunks.append(template[end:])
            result.append({'id':f'{split}-{i:05}', 'split':split,'template_family':f'{split}-{family}','synthetic':True,'text':''.join(chunks),'entities':entities})
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--count',type=int,default=3000); parser.add_argument('--output',default='data/sentetik_baslangic.jsonl'); args=parser.parse_args()
    if args.count<20: parser.error('En az 20 örnek üretin.')
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text('\n'.join(json.dumps(row,ensure_ascii=False) for row in generate(args.count))+'\n',encoding='utf-8')
    print(f'{args.count} sentetik başlangıç örneği yazıldı: {output}')
