"""Tam span + etiket eşleşmesiyle precision/recall/F1. Veri eğitmez."""
import argparse
import json
import time
from pathlib import Path
from detector import LABELS, detect_rules, from_ner, resolve

def metrics(tp, fp, fn):
    p=tp/(tp+fp) if tp+fp else 0.0
    r=tp/(tp+fn) if tp+fn else 0.0
    return {'precision':round(p,4),'recall':round(r,4),'f1':round(2*p*r/(p+r),4) if p+r else 0.0,'tp':tp,'fp':fp,'fn':fn,'support':tp+fn}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data',default='data/sentetik_baslangic.jsonl')
    parser.add_argument('--mode',choices=['rules','ner','hybrid'],default='rules')
    parser.add_argument('--split',choices=['train','dev','test','all'],default='test')
    parser.add_argument('--output',default='reports/evaluation.json')
    args=parser.parse_args()
    rows=[json.loads(l) for l in Path(args.data).read_text(encoding='utf-8').splitlines() if l.strip()]
    rows=[r for r in rows if args.split=='all' or r.get('split')==args.split]
    if not rows: parser.error('Seçilen bölümde örnek yok.')
    ner=None
    if args.mode!='rules':
        from ner_model import load_ner, predict
        ner=load_ner()
    stats={label:[0,0,0] for label in LABELS}; start=time.perf_counter()
    for row in rows:
        text=row['text']; gold={(e['start'],e['end'],e['label']) for e in row['entities']}
        if not all(0<=s<e<=len(text) and label in LABELS for s,e,label in gold):
            raise ValueError('Geçersiz altın etiket konumu veya sınıfı.')
        entities=detect_rules(text) if args.mode in ('rules','hybrid') else []
        if ner is not None: entities+=from_ner(text,predict(ner,text))
        pred={(e.start,e.end,e.label) for e in resolve(entities,len(text))}
        for label in LABELS:
            g={e for e in gold if e[2]==label}; p={e for e in pred if e[2]==label}
            for idx,value in enumerate([len(g&p),len(p-g),len(g-p)]): stats[label][idx]+=value
    sums=[sum(s[i] for s in stats.values()) for i in range(3)]
    report={'mode':args.mode,'split':args.split,'samples':len(rows),'seconds':round(time.perf_counter()-start,3),'matching':'exact_character_span_and_label','warning':'Basit sentetik veri sonuçları gerçek dünya başarısı değildir. NER modeli sadece PERSON kapsamındadır.','micro':metrics(*sums),'per_label':{k:metrics(*v) for k,v in stats.items()}}
    path=Path(args.output); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
