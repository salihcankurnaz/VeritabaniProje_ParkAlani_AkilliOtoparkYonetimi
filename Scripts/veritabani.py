"""Her senaryoyu geçici kopyada çalıştırır. Teslim yedeğini değiştirmez."""
import sqlite3,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
d=sqlite3.connect(':memory:')
sqlite3.connect(root/'Database.sqlite').backup(d)
d.execute('PRAGMA foreign_keys=ON')
results=[]
def check(name,expect,actual):
    results.append([name,str(expect),str(actual),'Başarılı' if expect==actual else 'Başarısız'])
    assert expect==actual,(name,expect,actual)
def reject(name,sql,part):
    d.execute('SAVEPOINT trial')
    try:
        d.execute(sql)
        reason='Kabul edildi'
    except sqlite3.IntegrityError as e:reason=str(e)
    finally:d.execute('ROLLBACK TO trial');d.execute('RELEASE trial')
    check(name,part,part if part in reason else reason)
reject('Aynı plaka',"INSERT INTO arac(tur_id,plaka) VALUES(1,'DEMO001')",'UNIQUE')
reject('Plakasız araç',"INSERT INTO arac(tur_id) VALUES(1)",'NOT NULL')
reject('Geçersiz tür',"INSERT INTO arac(tur_id,plaka) VALUES(99,'TEST001')",'FOREIGN KEY')
reject('Negatif fiyat',"INSERT INTO tarife VALUES(10,'Ek',-1,10)",'CHECK')
reject('Çıkış girişten erken',"INSERT INTO park VALUES(9000,200,3,1,1,'2026-12-29 10:00','2026-12-29 09:00')",'CHECK')
reject('Geçersiz gün',"INSERT INTO park VALUES(9000,200,3,1,1,'2027-02-30 10:00',NULL)",'CHECK')
reject('Aynı yer',"INSERT INTO park VALUES(9000,200,1,1,1,'2026-12-29 10:00',NULL)",'bu saatlerde dolu')
reject('Aynı araç',"INSERT INTO park VALUES(9000,51,3,1,1,'2026-12-29 10:00',NULL)",'bu saatlerde dolu')
reject('Dolu yer kapatma','UPDATE yer SET aktif=0 WHERE id=1','Dolu yer kapatılamaz')
reject('Yer silme','DELETE FROM yer WHERE id=1','FOREIGN KEY')
reject('Çifte ödeme',"INSERT INTO odeme SELECT 6000,park_id,1,zaman FROM odeme WHERE id=1",'UNIQUE')
reject('Çıkışsız ödeme',"INSERT INTO odeme VALUES(6000,1638,1,'2026-12-29 18:00')",'Ödeme için')
reject('Çakışan abonelik',"INSERT INTO abonelik VALUES(56,1,2,'2026-12-01','2026-12-03')",'çakışıyor')
reject('Tarife geçmişi','UPDATE tarife SET saatlik=50 WHERE id=1','Kullanılmış tarife')
reject('Ödenmiş oturum','UPDATE park SET tarife_id=2 WHERE id=(SELECT park_id FROM odeme WHERE id=1)','Tahsil edilmiş')
check('Bütünlük','ok',d.execute('pragma integrity_check').fetchone()[0])
check('Bozuk bağlantı',0,len(d.execute('pragma foreign_key_check').fetchall()))
for filename in ['Database.sqlite','TumKodlar.sql']:
    other=sqlite3.connect(':memory:')
    if filename.endswith('.sqlite'):
        with sqlite3.connect(root/filename) as backup:
            backup.backup(other)
    else:
        other.executescript((root/filename).read_text(encoding='utf8'))
    for t, in d.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        sql='SELECT * FROM '+t+' ORDER BY id'
        assert d.execute(sql).fetchall()==other.execute(sql).fetchall()
    check(filename,12,other.execute("select count(*) from sqlite_master where type='table'").fetchone()[0])
print(len(results),'test tamamlandı.')
print(json.dumps(results, ensure_ascii=False))
