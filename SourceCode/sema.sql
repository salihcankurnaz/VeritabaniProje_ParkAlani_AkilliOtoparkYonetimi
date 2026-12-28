PRAGMA foreign_keys=ON;
CREATE TABLE otopark(
 id INTEGER PRIMARY KEY, ad TEXT NOT NULL UNIQUE CHECK(trim(ad)<>''), semt TEXT NOT NULL CHECK(trim(semt)<>''));
CREATE TABLE kat(
 id INTEGER PRIMARY KEY, otopark_id INTEGER NOT NULL REFERENCES otopark, ad TEXT NOT NULL CHECK(trim(ad)<>''),
 UNIQUE(otopark_id,ad));
CREATE TABLE yer_turu(id INTEGER PRIMARY KEY, ad TEXT NOT NULL UNIQUE CHECK(trim(ad)<>''));
CREATE TABLE yer(
 id INTEGER PRIMARY KEY, kat_id INTEGER NOT NULL REFERENCES kat, tur_id INTEGER NOT NULL REFERENCES yer_turu,
 kod TEXT NOT NULL UNIQUE CHECK(trim(kod)<>''), aktif INTEGER NOT NULL DEFAULT 1 CHECK(aktif IN (0,1)));
CREATE TABLE arac_turu(id INTEGER PRIMARY KEY, ad TEXT NOT NULL UNIQUE CHECK(trim(ad)<>''));
CREATE TABLE arac(
 id INTEGER PRIMARY KEY, tur_id INTEGER NOT NULL REFERENCES arac_turu,
 plaka TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK(length(plaka) BETWEEN 5 AND 12 AND plaka NOT GLOB '*[^A-Z0-9]*'));
CREATE TABLE tarife(
 id INTEGER PRIMARY KEY, ad TEXT NOT NULL UNIQUE CHECK(trim(ad)<>''),
 saatlik INTEGER NOT NULL CHECK(typeof(saatlik)='integer' AND saatlik BETWEEN 1 AND 10000),
 tavan INTEGER NOT NULL CHECK(typeof(tavan)='integer' AND tavan>=saatlik));
CREATE TABLE personel(id INTEGER PRIMARY KEY, kod TEXT NOT NULL UNIQUE CHECK(trim(kod)<>''), vardiya TEXT NOT NULL CHECK(vardiya IN ('Sabah','Akşam','Gece')));
CREATE TABLE abonelik(
 id INTEGER PRIMARY KEY, arac_id INTEGER NOT NULL REFERENCES arac, otopark_id INTEGER NOT NULL REFERENCES otopark,
 baslangic TEXT NOT NULL, bitis TEXT NOT NULL,
 CHECK(date(baslangic,'+0 days') IS baslangic AND date(bitis,'+0 days') IS bitis AND baslangic<=bitis),
 UNIQUE(arac_id,otopark_id,baslangic));
CREATE TABLE park(
 id INTEGER PRIMARY KEY, arac_id INTEGER NOT NULL REFERENCES arac, yer_id INTEGER NOT NULL REFERENCES yer,
 tarife_id INTEGER NOT NULL REFERENCES tarife, personel_id INTEGER NOT NULL REFERENCES personel,
 giris TEXT NOT NULL CHECK(strftime('%Y-%m-%d %H:%M',giris,'+0 minutes') IS giris),
 cikis TEXT CHECK(cikis IS NULL OR (strftime('%Y-%m-%d %H:%M',cikis,'+0 minutes') IS cikis AND cikis>giris)));
CREATE TABLE yontem(id INTEGER PRIMARY KEY, ad TEXT NOT NULL UNIQUE CHECK(trim(ad)<>''));
CREATE TABLE odeme(
 id INTEGER PRIMARY KEY, park_id INTEGER NOT NULL UNIQUE REFERENCES park, yontem_id INTEGER NOT NULL REFERENCES yontem,
 zaman TEXT NOT NULL CHECK(strftime('%Y-%m-%d %H:%M',zaman,'+0 minutes') IS zaman));
CREATE INDEX ix_yer_saat ON park(yer_id,giris,cikis);
CREATE INDEX ix_arac_saat ON park(arac_id,giris,cikis);
CREATE INDEX ix_giris ON park(giris);

-- V1. Açık oturumla eşleştirilen her bir park yeri.
CREATE VIEW v_yer AS
SELECT y.id,y.kod,k.ad kat,o.ad otopark,o.id otopark_id,t.ad tur,y.aktif,p.id park_id,a.plaka,p.giris,
 CASE WHEN y.aktif=0 THEN 'Kapalı' WHEN p.id IS NULL THEN 'Boş' ELSE 'Dolu' END durum
FROM yer y JOIN kat k ON k.id=y.kat_id JOIN otopark o ON o.id=k.otopark_id
JOIN yer_turu t ON t.id=y.tur_id LEFT JOIN park p ON p.yer_id=y.id AND p.cikis IS NULL
LEFT JOIN arac a ON a.id=p.arac_id;
-- V2. Dakika ve giriş günündeki abonelik hakkı.
CREATE VIEW v_sure AS
SELECT p.*,a.plaka,y.kod,k.otopark_id,o.ad otopark,k.ad kat,
 CAST(round((julianday(cikis)-julianday(giris))*1440) AS INTEGER) dakika,
 EXISTS(SELECT 1 FROM abonelik b WHERE b.arac_id=p.arac_id AND b.otopark_id=k.otopark_id
 AND date(p.giris) BETWEEN b.baslangic AND b.bitis) abone
FROM park p JOIN arac a ON p.arac_id=a.id JOIN yer y ON p.yer_id=y.id
JOIN kat k ON y.kat_id=k.id JOIN otopark o ON k.otopark_id=o.id;
-- V3. Başlanan her saat için ücret, oturum tavanı ve ödeme bilgisi.
CREATE VIEW v_islem AS
SELECT s.*,CASE WHEN s.cikis IS NULL THEN NULL WHEN abone=1 THEN 0
 ELSE min(t.tavan,((dakika+59)/60)*t.saatlik) END ucret,
 d.zaman,d.id odeme_id,m.ad yontem
FROM v_sure s JOIN tarife t ON t.id=s.tarife_id LEFT JOIN odeme d ON d.park_id=s.id
LEFT JOIN yontem m ON d.yontem_id=m.id;
-- V4. Hizmete açık kapasite ve anlık doluluk.
CREATE VIEW v_doluluk AS
SELECT otopark,kat,COUNT(*) kapasite,COUNT(park_id) dolu,COUNT(*)-COUNT(park_id) bos,
 ROUND(100.0*COUNT(park_id)/COUNT(*),1) oran FROM v_yer WHERE aktif=1 GROUP BY otopark,kat;

CREATE TRIGGER yer_kapat BEFORE UPDATE ON yer BEGIN
 SELECT CASE WHEN NEW.aktif=0 AND EXISTS(SELECT 1 FROM park WHERE yer_id=OLD.id AND cikis IS NULL)
 THEN RAISE(ABORT,'Dolu yer kapatılamaz.') END;
 SELECT CASE WHEN NEW.kat_id<>OLD.kat_id AND EXISTS(SELECT 1 FROM park WHERE yer_id=OLD.id)
 THEN RAISE(ABORT,'Geçmişi olan yer taşınamaz.') END;
END;
CREATE TRIGGER kat_tasi BEFORE UPDATE OF otopark_id ON kat WHEN NEW.otopark_id<>OLD.otopark_id
 AND EXISTS(SELECT 1 FROM yer WHERE kat_id=OLD.id) BEGIN SELECT RAISE(ABORT,'Önce kattaki yerleri taşıyın.'); END;
CREATE TRIGGER fiyat_koru BEFORE UPDATE ON tarife WHEN EXISTS(SELECT 1 FROM park WHERE tarife_id=OLD.id)
 AND (NEW.saatlik<>OLD.saatlik OR NEW.tavan<>OLD.tavan) BEGIN SELECT RAISE(ABORT,'Kullanılmış tarife için yeni sürüm açın.'); END;
CREATE TRIGGER tahsil_koru BEFORE UPDATE ON park WHEN EXISTS(SELECT 1 FROM odeme WHERE park_id=OLD.id)
 BEGIN SELECT RAISE(ABORT,'Tahsil edilmiş oturum değiştirilemez.'); END;

CREATE TRIGGER park_INSERT BEFORE INSERT ON park BEGIN
 SELECT CASE WHEN (SELECT aktif FROM yer WHERE id=NEW.yer_id)=0 THEN RAISE(ABORT,'Yer kullanıma kapalı.') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM park WHERE  (arac_id=NEW.arac_id OR yer_id=NEW.yer_id)
 AND giris<coalesce(NEW.cikis,'9999-12-31 23:59') AND (cikis IS NULL OR cikis>NEW.giris))
 THEN RAISE(ABORT,'Araç veya yer bu saatlerde dolu.') END;
END;
CREATE TRIGGER odeme_INSERT BEFORE INSERT ON odeme BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM v_islem WHERE id=NEW.park_id AND ucret>0 AND cikis<=NEW.zaman)
 THEN RAISE(ABORT,'Ödeme için ücretli ve tamamlanmış bir oturum seçin, zamanı kontrol edin.') END;
END;
CREATE TRIGGER abonelik_INSERT BEFORE INSERT ON abonelik BEGIN
 SELECT CASE WHEN EXISTS(SELECT 1 FROM abonelik WHERE  arac_id=NEW.arac_id AND otopark_id=NEW.otopark_id
 AND baslangic<=NEW.bitis AND bitis>=NEW.baslangic) THEN RAISE(ABORT,'Abonelik tarihleri çakışıyor.') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM v_islem WHERE arac_id=NEW.arac_id AND otopark_id=NEW.otopark_id
 AND date(giris) BETWEEN NEW.baslangic AND NEW.bitis AND odeme_id IS NOT NULL)
 THEN RAISE(ABORT,'Tahsil edilmiş oturuma geriye dönük abonelik eklenemez.') END;
END;

CREATE TRIGGER park_UPDATE BEFORE UPDATE ON park BEGIN
 SELECT CASE WHEN (SELECT aktif FROM yer WHERE id=NEW.yer_id)=0 THEN RAISE(ABORT,'Yer kullanıma kapalı.') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM park WHERE id<>OLD.id AND (arac_id=NEW.arac_id OR yer_id=NEW.yer_id)
 AND giris<coalesce(NEW.cikis,'9999-12-31 23:59') AND (cikis IS NULL OR cikis>NEW.giris))
 THEN RAISE(ABORT,'Araç veya yer bu saatlerde dolu.') END;
END;
CREATE TRIGGER odeme_UPDATE BEFORE UPDATE ON odeme BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM v_islem WHERE id=NEW.park_id AND ucret>0 AND cikis<=NEW.zaman)
 THEN RAISE(ABORT,'Ödeme için ücretli ve tamamlanmış bir oturum seçin, zamanı kontrol edin.') END;
END;
CREATE TRIGGER abonelik_UPDATE BEFORE UPDATE ON abonelik BEGIN
 SELECT CASE WHEN EXISTS(SELECT 1 FROM abonelik WHERE id<>OLD.id AND arac_id=NEW.arac_id AND otopark_id=NEW.otopark_id
 AND baslangic<=NEW.bitis AND bitis>=NEW.baslangic) THEN RAISE(ABORT,'Abonelik tarihleri çakışıyor.') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM v_islem WHERE arac_id=NEW.arac_id AND otopark_id=NEW.otopark_id
 AND date(giris) BETWEEN NEW.baslangic AND NEW.bitis AND odeme_id IS NOT NULL)
 THEN RAISE(ABORT,'Tahsil edilmiş oturuma geriye dönük abonelik eklenemez.') END;
END;
CREATE TRIGGER gecmis_UPDATE BEFORE UPDATE ON abonelik WHEN EXISTS(SELECT 1 FROM v_sure
 WHERE arac_id=OLD.arac_id AND otopark_id=OLD.otopark_id AND date(giris) BETWEEN OLD.baslangic AND OLD.bitis)
 BEGIN SELECT RAISE(ABORT,'Kullanılmış abonelik korunuyor.'); END;
CREATE TRIGGER gecmis_DELETE BEFORE DELETE ON abonelik WHEN EXISTS(SELECT 1 FROM v_sure
 WHERE arac_id=OLD.arac_id AND otopark_id=OLD.otopark_id AND date(giris) BETWEEN OLD.baslangic AND OLD.bitis)
 BEGIN SELECT RAISE(ABORT,'Kullanılmış abonelik korunuyor.'); END;
