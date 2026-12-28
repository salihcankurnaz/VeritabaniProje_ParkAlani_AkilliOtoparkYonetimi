"""SQL koleksiyonunu ve çevrimdışı HTML dosyasını oluşturur."""
from pathlib import Path
import json, sqlite3, re, base64
root=Path(__file__).resolve().parents[1]
src=root/'SourceCode'
def read(f):return (src/f).read_text(encoding='utf8')
def b64(f):return base64.b64encode(f.read_bytes()).decode('ascii')
cat=json.loads(read('katalog.json'))
db=sqlite3.connect(root/'Database.sqlite')
sql=['-- Otopark | Boş bir SQLite dosyasında çalıştırın. UTF-8.',
     '-- SQLite dosyayı bağlantıda oluşturur. Örnek veriler ve geri alınan CRUD denemeleri dahildir.',
     read('sema.sql'),'BEGIN;']
for t in 'otopark kat yer_turu yer arac_turu arac tarife personel abonelik park yontem odeme'.split():
    sql.append('-- Veri aktarımı | '+t)
    for row in db.execute('SELECT * FROM '+t+' ORDER BY id'):
        sql.append('INSERT INTO '+t+' VALUES('+','.join(db.execute('SELECT quote(?)',(c,)).fetchone()[0] for c in row)+');')
sql.extend(['COMMIT;','-- Her ekleme, düzeltme ve silme örneği yalnızca deneme verisine uygulanır.','SAVEPOINT deneme;'])
demo={'arac_turu':('Bisiklet','Elektrikli bisiklet'),'yer_turu':('Kısa süre','Misafir'),'yontem':('Kupon','Kart puanı'),'arac':('TEST100','TEST101'),'otopark':('Kuzey','Güney'),'personel':('X90','X91')}
for n,(t,(a,b)) in enumerate(demo.items(),1):
    c=cat['tables'][t]
    v=dict(id=9999,ad=a,kod=a,plaka=a,tur_id=1,semt='Deneme',vardiya='Sabah')
    for op,title in zip(('insert','update','delete'),('örnek kayıt ekle','eklenen kaydı düzelt','deneme kaydını sil')):
        template=c[op]
        if op=='insert': template=template.replace(' (',' (id, ',1).replace('VALUES (','VALUES (:id, ')
        if op=='update':v.update(ad=b,kod=b,plaka=b)
        sql.extend([f'-- D{n}.{op} | {t} tablosuna ait {title}.',re.sub(r':(\w+)',lambda m:repr(v[m[1]]),template)+';'])
sql.append('ROLLBACK TO deneme; RELEASE deneme;')
for t,c in cat['tables'].items():
    for i,op in enumerate(['insert','update','delete'],1):
        sql.append(f"-- M{c['no']}.{i} | {c['label']} | Uygulamanın parametreli {op.upper()} şablonu\n-- "+c[op]+';')
for q in cat['queries']:
    sql.append(f"\n-- S{q['n']:02} | {q['name']} | {q['tech']}\n-- {q['goal']}")
    sql.append(re.sub(r':(ilk|son|ara|sube|durum|esik)\b',lambda m:repr(cat['params'][m[1]]),q['sql'])+';')
(root/'TumKodlar.sql').write_text('\n'.join(sql),encoding='utf8')
html=read('index.tpl')
for key,content in {'STIL':read('style.css'),'SQLJS':read('vendor/sql-wasm.js'),'CHART':read('vendor/chart.umd.js'),'WASM':b64(src/'vendor/sql-wasm.wasm'),'VERI':b64(root/'Database.sqlite'),'KATALOG':read('katalog.json'),'UYGULAMA':read('app.js')}.items():
    html=html.replace('@@'+key+'@@',content.replace('</script>','<\\/script>'))
(src/'index.html').write_text(html,encoding='utf8')
