"""Panelde ve SQL dosyasında aynı sorgular kullanılır."""
import sqlite3,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
db=sqlite3.connect(root/'Database.sqlite')
Q=[]
def q(name,goal,tech,sql,group='Analiz'):
    Q.append(dict(n=len(Q)+1,name=name,goal=goal,tech=tech,sql=sql.strip(),group=group))
period="""date(giris) BETWEEN :ilk AND :son
 AND (:sube=0 OR otopark_id=:sube)"""
q('Katlara göre doluluk','Hangi katın kapasitesi dolmak üzere?','VIEW, COUNT, GROUP BY',"""
SELECT otopark, kat, kapasite, dolu, bos, oran AS "doluluk %"
FROM v_doluluk
ORDER BY oran DESC, otopark, kat""")
q('En sık gelen 10 araç','Dönem içinde en çok giriş yapan araçları bulur.','COUNT, GROUP BY, LIMIT',f"""
SELECT plaka, COUNT(*) ziyaret, SUM(dakika) AS "süre (dk)"
FROM v_islem WHERE {period}
GROUP BY plaka ORDER BY ziyaret DESC, plaka LIMIT 10""")
q('Kat ortalamasını aşan parklar','Uzun kalan araçları aynı kattaki tamamlanmış tüm oturumlarla karşılaştırır.','Correlated Subquery, AVG',f"""
WITH ort AS MATERIALIZED (
 SELECT otopark_id,kat,AVG(dakika) ortalama FROM v_sure
 GROUP BY otopark_id,kat
)
SELECT plaka, otopark, kat, giris, dakika
FROM v_islem x WHERE {period}
 AND dakika > (SELECT s.ortalama FROM ort s
               WHERE s.otopark_id=x.otopark_id AND s.kat=x.kat)
ORDER BY dakika DESC, giris""")
q('Giriş yapmamış araçlar','Hiç kullanılmamış araç kayıtlarını tespit eder.','LEFT JOIN, IS NULL',"""
SELECT a.plaka, t.ad AS tür FROM arac a
INNER JOIN arac_turu t ON t.id=a.tur_id
LEFT JOIN park p ON p.arac_id=a.id
WHERE p.id IS NULL ORDER BY a.plaka""")
q('Aylık tahsilat değişimi','Giriş ayına göre tahsilatı ve önceki aya kıyasla değişimi hesaplar.','CTE, LAG, SUM',f"""
WITH aylik AS (
 SELECT substr(giris,1,7) ay, SUM(ucret) toplam
 FROM v_islem WHERE odeme_id IS NOT NULL AND {period}
 GROUP BY ay
), seri AS (
 SELECT *, LAG(toplam) OVER(ORDER BY ay) onceki FROM aylik
)
SELECT ay, toplam, onceki,
 ROUND(100.0*(toplam-onceki)/NULLIF(onceki,0),1) AS "değişim %"
FROM seri ORDER BY ay""")
q('Her otoparkta ilk üç yer','En çok kullanılan üç yeri otopark bazında sıralar.','ROW_NUMBER, PARTITION BY',f"""
WITH sira AS (
 SELECT otopark,kod,COUNT(*) adet,
 ROW_NUMBER() OVER(PARTITION BY otopark ORDER BY COUNT(*) DESC,kod) no
 FROM v_islem WHERE {period} GROUP BY otopark,kod
)
SELECT * FROM sira WHERE no<=3 ORDER BY otopark,no""")
q('Bekleyen tahsilatlar','Çıkışı yapılmış, ücretli ve ödenmemiş parkları listeler.','LEFT JOIN, WHERE',f"""
SELECT i.id,plaka,otopark,cikis,ucret
FROM v_islem i LEFT JOIN odeme d ON d.park_id=i.id
WHERE d.id IS NULL AND ucret>0 AND {period}
ORDER BY ucret DESC,i.id""")
q('Abone kullanım payı','Her otoparkta abonelerin girişler içindeki oranını bulur.','CASE WHEN, GROUP BY',f"""
SELECT otopark, COUNT(*) toplam,
 SUM(CASE WHEN abone=1 THEN 1 ELSE 0 END) aboneli,
 ROUND(100.0*AVG(abone),1) AS "pay %"
FROM v_islem WHERE {period} GROUP BY otopark""")
q('Yoğun giriş saatleri','Seçilen eşiğe ulaşan saatleri belirler.','HAVING, COUNT',f"""
SELECT substr(giris,12,2) saat, COUNT(*) adet
FROM v_islem WHERE {period}
GROUP BY saat HAVING COUNT(*)>=:esik ORDER BY adet DESC,saat""")
q('Tekrar gelen ücretli araçlar','Abonesiz giriş sayısı eşiğe ulaşan araçları bulur.','HAVING, SUM, DISTINCT',f"""
SELECT plaka,COUNT(*) adet,COUNT(DISTINCT date(giris)) gun,
 SUM(CASE WHEN odeme_id IS NOT NULL THEN ucret ELSE 0 END) tahsilat
FROM v_islem WHERE abone=0 AND {period}
GROUP BY plaka HAVING COUNT(*)>=:esik ORDER BY adet DESC,plaka""")
q('Ortalamanın üstündeki yerler','Seçilen dönemde kullanılan yerlerin ortalama giriş sayısını aşanları bulur.','Subquery, AVG',f"""
WITH sayim AS (SELECT kod,COUNT(*) adet FROM v_islem
 WHERE {period} GROUP BY kod)
SELECT kod,adet FROM sayim
WHERE adet>(SELECT AVG(adet) FROM sayim)
ORDER BY adet DESC,kod""")
q('En uzun parklar','Her araç türünün en uzun tamamlanmış parklarını bulur.','Correlated Subquery, MAX, INNER JOIN',"""
WITH rekor AS MATERIALIZED (
 SELECT b.tur_id,MAX(s.dakika) en_uzun FROM v_sure s
 INNER JOIN arac b ON b.id=s.arac_id GROUP BY b.tur_id
)
SELECT t.ad, i.plaka, i.giris, i.dakika FROM v_islem i
INNER JOIN arac a ON a.id=i.arac_id
INNER JOIN arac_turu t ON t.id=a.tur_id
WHERE i.dakika=(SELECT r.en_uzun FROM rekor r WHERE r.tur_id=a.tur_id)
ORDER BY t.ad,i.giris""")
q('İki otoparkı da kullananlar','Kampüs ve Çarşı girişleri olan plakaları bulur.','DISTINCT, IN, Subquery',"""
SELECT DISTINCT plaka FROM v_sure WHERE otopark_id=1
 AND arac_id IN (SELECT arac_id FROM v_sure WHERE otopark_id=2)
ORDER BY plaka""")
q('Tarife karşılaştırması','Ücretli oturumların süre ve fiyat aralığını karşılaştırır.','INNER JOIN, MIN, MAX, AVG',f"""
SELECT t.ad,COUNT(*) adet,MIN(ucret) en_az,MAX(ucret) en_cok,
 ROUND(AVG(dakika),1) ort_dk,ROUND(AVG(ucret),2) ort_tl
FROM v_islem i INNER JOIN tarife t ON i.tarife_id=t.id
WHERE ucret>0 AND {period} GROUP BY t.id,t.ad""")
q('Görevli iş yükü','Giriş yapan personelin işlem sayısını ve farklı araç sayısını karşılaştırır.','LEFT JOIN, COUNT DISTINCT',"""
SELECT g.kod,g.vardiya,COUNT(p.id) giris_sayisi,
 COUNT(DISTINCT p.arac_id) farkli_arac, COUNT(DISTINCT y.kat_id) kat_sayisi
FROM personel g LEFT JOIN park p ON p.personel_id=g.id
LEFT JOIN yer y ON y.id=p.yer_id
GROUP BY g.id,g.kod,g.vardiya ORDER BY giris_sayisi DESC,g.kod""")
q('Giriş ve çıkış arama','Plaka parçası, dönem ve duruma göre hareketleri getirir.','LIKE, BETWEEN, CASE WHEN',f"""
SELECT id, plaka, otopark, kod, giris, cikis, ucret,
 CASE WHEN cikis IS NULL THEN 'İçeride' WHEN abone THEN 'Abone'
 WHEN odeme_id IS NULL THEN 'Bekliyor' ELSE 'Ödendi' END durum
FROM v_islem WHERE {period}
 AND plaka LIKE '%' || :ara || '%'
 AND (:durum='Tümü' OR durum=:durum) ORDER BY giris DESC,id DESC""")
def panel(name,goal,tech,sql): q(name,goal,tech,sql,'Panel')
panel('Kapasite özeti','Açık kapasiteyi, dolu ve boş yerleri sayar.','COUNT, ROUND',"""
SELECT COUNT(*) kapasite,COUNT(park_id) dolu,COUNT(*)-COUNT(park_id) bos,
 coalesce(ROUND(100.0*COUNT(park_id)/NULLIF(COUNT(*),0),1),0) oran
FROM v_yer WHERE aktif=1 AND (:sube=0 OR otopark_id=:sube)""")
panel('Dönem özeti','Giriş sayısını ve tahsilatı hesaplar.','SUM, CASE WHEN',f"""
SELECT COUNT(*) girisler,coalesce(SUM(CASE WHEN odeme_id IS NOT NULL
 THEN ucret ELSE 0 END),0) tahsilat FROM v_islem WHERE {period}""")
panel('Günlük girişler','Giriş yapılan günlerdeki yoğunluğu gösterir.','GROUP BY',f"""
SELECT date(giris) gun, COUNT(*) adet FROM v_islem
WHERE {period} GROUP BY gun ORDER BY gun""")
panel('Ödeme dağılımı','Tahsilat adetlerini ödeme yöntemine ayırır.','GROUP BY',f"""
SELECT yontem,COUNT(*) adet FROM v_islem
WHERE odeme_id IS NOT NULL AND {period} GROUP BY yontem ORDER BY adet DESC""")
panel('Saatlik girişler','Giriş saatlerini karşılaştırır.','GROUP BY',f"""
SELECT substr(giris,12,2) saat,COUNT(*) adet FROM v_islem
WHERE {period} GROUP BY saat ORDER BY saat""")
panel('Park süresi dağılımı','Çıkışı olan parkları saat dilimlerine ayırır.','CASE WHEN, GROUP BY',f"""
SELECT CASE WHEN dakika<=60 THEN '0–1' WHEN dakika<=120 THEN '1–2'
 WHEN dakika<=180 THEN '2–3' WHEN dakika<=240 THEN '3–4' ELSE '4+' END saat,
 COUNT(*) adet FROM v_islem WHERE cikis IS NOT NULL AND {period}
 GROUP BY saat ORDER BY saat""")
panel('Gün ve saat yoğunluğu','Haftanın günlerine göre giriş saatlerini sayar.','strftime, GROUP BY',f"""
SELECT (CAST(strftime('%w',giris) AS INTEGER)+6)%7 gun,
 CAST(substr(giris,12,2) AS INTEGER) saat,COUNT(*) adet FROM v_islem
 WHERE {period} GROUP BY gun,saat ORDER BY gun,saat""")
panel('Park planı','Yerlerin anlık durumunu ve varsa plakayı getirir.','VIEW, ORDER BY',"""
SELECT * FROM v_yer WHERE (:sube=0 OR otopark_id=:sube) ORDER BY otopark_id,kat,kod""")
panel('Kat doluluk grafiği','Seçilen tesiste doluluk yüzdelerini karşılaştırır.','COUNT, GROUP BY',"""
SELECT otopark||' / '||kat bolum, ROUND(100.0*COUNT(park_id)/COUNT(*),1) oran
FROM v_yer WHERE aktif=1 AND (:sube=0 OR otopark_id=:sube)
GROUP BY otopark,kat ORDER BY otopark_id,kat""")
tables={}
for table,label in zip('park odeme arac abonelik yer kat otopark personel tarife arac_turu yer_turu yontem'.split(),
 'Park hareketleri|Ödemeler|Araçlar|Abonelikler|Park yerleri|Katlar|Otoparklar|Personel|Tarifeler|Araç türleri|Yer türleri|Ödeme yöntemleri'.split('|')):
    fields=[c[1] for c in db.execute('PRAGMA table_info('+table+')')][1:]
    targets={c[3]:c[2] for c in db.execute('PRAGMA foreign_key_list('+table+')')}
    expr=" || ' ' || ".join("coalesce("+c+",'')" for c in ['id']+fields)
    q(label+' listesi','Yönetim ekranındaki kayıtları arar.','LIKE, ORDER BY',f"""SELECT * FROM {table}
WHERE ({expr}) LIKE '%' || :ara || '%'
ORDER BY id DESC""",'Yönetim')
    tables[table]=dict(label=label,fields=fields,targets=targets,no=len(Q),
        insert=f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({', '.join(':'+x for x in fields)})",
        update=f"UPDATE {table} SET "+', '.join(x+'=:'+x for x in fields)+' WHERE id=:id',
        delete=f"DELETE FROM {table} WHERE id=:id")
q('Seçili vardiyalarda girişler','Sabah ve akşam görevlilerinin girişlerini kod parçasına göre süzer.','INNER JOIN, LIKE, IN',f"""
SELECT g.kod,g.vardiya,COUNT(*) girisler
FROM personel g INNER JOIN v_islem i ON i.personel_id=g.id
WHERE g.vardiya IN ('Sabah','Akşam') AND g.kod LIKE '%'||:ara||'%'
 AND {period}
GROUP BY g.kod,g.vardiya HAVING COUNT(*)>=:esik ORDER BY girisler DESC""")
q('Kart veya mobil ödeme','Elektronik ödeme yapan araçları plaka parçasıyla arar.','DISTINCT, IN, Subquery',f"""
SELECT DISTINCT plaka,otopark FROM v_islem WHERE {period}
 AND plaka LIKE '%'||:ara||'%'
 AND id IN (SELECT d.park_id FROM odeme d
 INNER JOIN yontem m ON m.id=d.yontem_id WHERE m.ad IN ('Banka kartı','Mobil'))
ORDER BY plaka,otopark""")
q('Uzun süreli parklar','En az üç saat park eden otomobil ve hafif ticari araçları listeler.','IN, INNER JOIN, LIKE',f"""
SELECT i.plaka,t.ad,kod,dakika FROM v_islem i
INNER JOIN arac a ON i.arac_id=a.id INNER JOIN arac_turu t ON t.id=a.tur_id
WHERE t.ad IN ('Otomobil','Hafif ticari') AND dakika>=180
 AND i.plaka LIKE '%'||:ara||'%' AND {period}
ORDER BY dakika DESC,i.plaka""")
q('Hafta sonu kullanılan yerler','Cumartesi veya pazar günleri giriş yapılan yerleri listeler.','DISTINCT, IN, LIKE',f"""
SELECT DISTINCT otopark,kat,kod FROM v_sure
WHERE strftime('%w',giris) IN ('0','6') AND kod LIKE '%'||:ara||'%'
 AND {period} ORDER BY otopark,kat,kod""")
q('Banka kartı kullanmayanlar','Ödeme yaptığı halde hiç banka kartı kullanmamış araçları bulur.','NOT IN, Subquery',"""
SELECT DISTINCT plaka FROM v_islem WHERE odeme_id IS NOT NULL
 AND arac_id NOT IN (SELECT arac_id FROM v_islem WHERE yontem='Banka kartı')
ORDER BY plaka""")
q('Ortalama üstü tahsilatlar','Dönemin tahsilatlarını tüm ücretli ödemelerin ortalamasıyla karşılaştırır.','Subquery, AVG',f"""
SELECT id,plaka,kod,ucret FROM v_islem WHERE odeme_id IS NOT NULL
 AND ucret>(SELECT AVG(ucret) FROM v_islem WHERE odeme_id IS NOT NULL)
 AND {period} ORDER BY ucret DESC,id""")
catalog=dict(queries=Q,tables=tables,params=dict(ilk='2026-10-01',son='2026-12-31',sube=0,esik=5,ara='',durum='Tümü'))
(root/'SourceCode/katalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf8')
for item in Q:
    rows=db.execute(item['sql'],catalog['params']).fetchall()
    print(item['n'],item['name'],len(rows),rows[:1])
