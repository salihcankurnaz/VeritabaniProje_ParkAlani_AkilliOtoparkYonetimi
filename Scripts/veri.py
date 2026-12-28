"""Kurgusal Ekim-Aralık 2026 örneği. Python 3.10+ ve SQLite."""
from pathlib import Path
from datetime import datetime, timedelta
import csv, random, sqlite3, json, sys
root=Path(__file__).resolve().parents[1]
data=root/'Data'
tables='otopark kat yer_turu yer arac_turu arac tarife personel abonelik park yontem odeme'.split()

def generate():
    r=random.Random(907)
    cars=range(1,201)
    rows={
        'otopark':[(1,'Kampüs','Merkez'),(2,'Çarşı','İskele')],
        'kat':[(i,(i+1)//2,'Zemin' if i%2 else '1. Kat') for i in range(1,5)],
        'yer_turu':[(1,'Standart'),(2,'Erişilebilir'),(3,'Şarj')],
        'yer':[(i,(i-1)//12+1,2 if i%12==1 else 3 if i%12==0 else 1,
                'ABCD'[(i-1)//12]+f'{(i-1)%12+1:02}',1) for i in range(1,49)],
        'arac_turu':[(1,'Otomobil'),(2,'Motosiklet'),(3,'Hafif ticari')],
        'arac':[(i,r.choice([1,1,1,1,2,3]),f'DEMO{i:03}') for i in cars],
        'tarife':[(1,'Normal',35,160),(2,'İndirimli',20,100),(3,'Etkinlik',45,180)],
        'personel':[(i,f'G{i:02}',('Sabah','Akşam','Gece')[(i-1)%3]) for i in range(1,10)],
        'abonelik':[(i,i,1+(i%2),'2026-10-01','2026-12-31') for i in range(1,31)]+[(31,1,1,'2026-12-01','2026-12-31')],
        'park':[], 'yontem':[(1,'Banka kartı'),(2,'Nakit'),(3,'Mobil')], 'odeme':[]}
    def fmt(dt): return dt.strftime('%Y-%m-%d %H:%M')
    def add(a,y,dt,end):
        i=len(rows['park'])+1
        shift=1 if dt.hour<15 else 2
        rows['park'].append((i,a,y,r.choice([1,1,1,1,2,3]),shift+r.choice([0,3,6]),fmt(dt),fmt(end) if end else ''))
        if end and not any(a==c and (y-1)//24+1==o and b<=fmt(dt)[:10]<=e for _,c,o,b,e in rows['abonelik']) and i%19:
            rows['odeme'].append((len(rows['odeme'])+1,i,r.choice([1,1,1,2,2,3]),fmt(end+timedelta(minutes=2))))
    for day in range(88):
        dt=datetime(2026,10,1)+timedelta(days=day)
        n=r.randint(10,16) if dt.weekday()>4 else r.randint(18,24)
        ys=r.sample(range(1,25),int(n*.6))+r.sample(range(25,49),n-int(n*.6))
        for a,y in zip(r.sample(range(1,191),n),ys):
            start=dt+timedelta(hours=r.choice([7,8,8,9,9,10,11,12,13,14,15,16,17,18]),minutes=r.randrange(60))
            add(a,y,start,start+timedelta(minutes=r.randint(10,290)))
    for i,y in enumerate([1,2,4,5,6,8,9,11,12,13,15,16,18,21,22,23,25,26,29,31,35,36,37,38,39,40,41,44,46,47]):
        add(i+51,y,datetime(2026,12,28,7)+timedelta(minutes=r.randrange(420)),None)
    for table,records in rows.items():
        with (data/(table+'.csv')).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f)
            w.writerow([col[1] for col in db.execute('PRAGMA table_info('+table+')')])
            w.writerows(records)
            if table=='arac':
                w.writerows([records[0],(201,1,''),(202,99,'DEMO202')])

def load():
    rejected=[]
    for t in tables:
        info=list(db.execute('PRAGMA table_info('+t+')'))
        with (data/(t+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f)
            if next(reader)!=[c[1] for c in info]: raise ValueError(t+' başlıkları uyumsuz')
            for n,row in enumerate(reader,2):
                try:
                    if len(row)!=len(info) or not row[0].strip(): raise ValueError('Alan sayısı veya anahtar hatalı')
                    values=[x.strip() or None for x in row]
                    if t=='arac' and values[2]: values[2]=values[2].upper()
                    db.execute('INSERT INTO '+t+' VALUES('+','.join('?'*len(row))+')',values)
                except (sqlite3.IntegrityError,ValueError) as error:
                    rejected.append([t,n,str(error)])
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    db.commit()
    (data/'ret.json').write_text(json.dumps(rejected,indent=2,ensure_ascii=False),encoding='utf8')
    print('Reddedilenler',rejected)

if __name__=='__main__':
    db=sqlite3.connect(':memory:')
    db.executescript((root/'SourceCode/sema.sql').read_text(encoding='utf8'))
    if '--uret' in sys.argv: generate()
    load()
    counts={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in tables}
    print(counts,sum(counts.values()))
    path=root/'Database.sqlite'
    if path.exists() and '--yenile' not in sys.argv: sys.exit('Yedek korundu. Yenilemek için --yenile kullanın.')
    with sqlite3.connect(path) as out: db.backup(out)
