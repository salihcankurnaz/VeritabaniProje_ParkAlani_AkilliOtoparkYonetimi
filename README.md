# Akıllı Otopark Yönetimi ve Doluluk Analizi

Örnek dönemde sabah 08.00–08.59 arasında toplam 243 giriş kaydedildi. Peki şu anda kaç araç içeride? **Park Alanı**, giriş sayısını, anlık doluluğu ve tahsilatı ayrı hesaplayan bir veritabanı ders projesidir.

[Proje raporu](Project_Report.pdf) · [ER diyagramı](ER_Diagram.pdf) · [Tüm SQL komutları](TumKodlar.sql)

![Doluluk ve dönem göstergeleri](SourceCode/Screenshots/01-panel.png)

## Çalıştırma

1. **SourceCode** klasöründeki **index.html** dosyasını güncel bir masaüstü tarayıcısında açın. GitHub kaynak görünümünde dosya kod olarak gösterilir. Çevrimdışı kullanım için dosyanın kendisi yeterlidir.
2. **Park planı** üzerinden boş ve dolu yerleri inceleyin. Boş bir yer giriş formunu, dolu yer ilgili oturumu açar.
3. **Giriş ve çıkış** ekranında plakaya göre arama yapın. Çıkıştan sonra ücretli kayıtlar için **Tahsil et** işlemi kullanılabilir.
4. **SQL ve raporlar** bölümünden bir sorgu seçin. **Sorguyu çalıştır** ile sonuçları görüntüleyin ve **CSV indir** ile tüm satırları alın.

Çalışan sürümün kurulumu için paket yöneticisi, sunucu, Python veya ayrıca SQLite gerekmez. SQLite motoru, başlangıç verisi ve grafik kütüphanesi HTML dosyasına gömülüdür. JavaScript ve WebAssembly kullanılabilir olmalıdır. Çevrimdışı sürüm Linux üzerinde Chromium 133 ile sınandı.

Uygulama, tarayıcı izin veriyorsa değişiklikleri yerel olarak saklar. Tarayıcı verileri silinirse veya dosya farklı konumda açılırsa bu kopya görünmeyebilir. **Yedek indir** güncel SQLite dosyasını dışa aktarır. **Örneği geri yükle** mevcut yerel değişiklikleri siler. Tek kullanıcı için tasarlanan bu sürümde diğer cihazlara veri gönderilmez.

## Grup üyeleri

| Grup üyesi | Adı ve soyadı | Çalışma planı |
|---|---|---|
| 1 | Emir Atasoy [gizlendi] | Şema, veri hazırlama, SQL ve bütünlük testleri |
| 2 | Salih Can Kurnaz [gizlendi] | Web arayüzü, grafikler, rapor ve tarayıcı testleri |

## Örnek veride ilk sonuçlar

| Ölçüm | Değer | Hesaplama |
|---|---:|---|
| Kapasite | 48 | Kullanıma açık yerler |
| Dolu yer | 30 | Çıkışı boş olan parklar |
| Doluluk | %62,5 | 30 / 48 × 100 |
| Giriş | 1.638 | Filtreye uyan park başlangıçları |
| Tahsilat | 140.815 TL | Ödeme kaydı olan parkların ücretleri |
| Bekleyen ücret | 7.610 TL | Çıkışı yapılmış 76 ücretli park |

Tarih filtresi giriş zamanına uygulanır. Kapasite ve kat doluluğu mevcut durumu gösterir. Örnek veri 1 Ekim ile 28 Aralık 2026 arasındadır. Aralık verileri ayın tamamını kapsamaz.

## Veritabanı ve ekranlar

- Veritabanında **12 tablo** ve 12 dış anahtar vardır. Araç ile otopark arasındaki çoktan çoğa ilişkiyi abonelik tablosu kurar. Tek ödeme kuralı benzersiz park anahtarıyla korunur.
- **4 görünüm** yer durumunu, süreyi, ücreti ve kat doluluğunu hesaplar. 12 tetikleyici, zaman çakışmaları ve ödeme tutarlılığı gibi kuralları denetler.
- **43 hazır sorgu** analizleri, gösterge panelini ve kayıt listelerini kapsar. Her sorgunun kodu ve amacı panelde bulunur. Kullanıcı girişleri parametre olarak bağlanır.
- **12 yönetim formu** kayıt ekleme, arama, güncelleme ve silme işlemlerini destekler. Bir kayda bağlı hareket varsa dış anahtar denetimi silmeyi engeller.

![Kat ve yer durumu](SourceCode/Screenshots/02-plan.png)

![Her otoparkta en çok kullanılan üç yerin SQL sorgusu](SourceCode/Screenshots/05-siralama.png)

## Veriler ve kaynaklar

Veri kaynağı [üretim betiği](Scripts/veri.py) ve [12 CSV dosyasıdır](Data/). Dışarıdan kişisel veri alınmadı. DEMO kodları ve işletme kayıtları kurgusaldır. Tekrar üretim için sabit başlangıç değeri 907 kullanılır. [Hata günlüğü](Data/ret.json) bilerek eklenen üç geçersiz test satırını gösterir. Geçerli kayıt sayısı 3.368’dir.

| Teknoloji | Kullanım |
|---|---|
| HTML, CSS ve JavaScript | Formlar, sonuç tabloları, ısı haritası ve dışa aktarma |
| [SQLite](https://sqlite.org/foreignkeys.html) ve [sql.js 1.13.0](https://sql.js.org/) | İlişkisel veri, kısıtlar, sorgular ve yedekleme |
| [SQLite pencere fonksiyonları](https://www.sqlite.org/windowfunctions.html) | Aylık değişim ve tesis içi sıralama |
| [Chart.js 4.4.9](https://www.chartjs.org/docs/latest/) | Grafikler |
| [Python sqlite3](https://docs.python.org/3/library/sqlite3.html) | Veri hazırlama ve bağımsız testler |

Dağıtılan kütüphanelerin lisansları [sql.js](SourceCode/vendor/sqljs-LICENSE.txt) ve [Chart.js](SourceCode/vendor/chart-LICENSE.md) ile birlikte verildi.

## Dosya düzeni

| Konum | İçerik |
|---|---|
| [SourceCode/index.html](SourceCode/index.html) | Bağımsız web uygulaması |
| [SourceCode](SourceCode/) | Okunabilir kaynak kod, veritabanı şeması, sorgu kataloğu ve yerel kütüphaneler |
| [Database.sqlite](Database.sqlite) | Başlangıç verilerini içeren SQLite yedeği |
| [TumKodlar.sql](TumKodlar.sql) | Şema, veri, deneme işlemleri, form komutları, görünümler ve numaralı sorgular |
| [Scripts](Scripts/) | Veri üretimi, CSV aktarımı, sorgu kataloğu, paketleme ve test kodları |

## Geliştirme ve doğrulama

Aşağıdaki komutlar yalnızca kaynakları yeniden üretmek ve test etmek içindir. Proje kökünde Python 3.10+ ve SQLite 3.35+ ile çalışır. İlk komut mevcut CSV dosyalarını okuyup paket içindeki başlangıç yedeğini yeniler. Aynı örnek CSV dosyalarını yeniden üretmek için ilk komuta `--uret` eklenebilir.

```bash
python Scripts/veri.py --yenile
python Scripts/katalog.py
python Scripts/paketle.py
python Scripts/veritabani.py
```

[Veritabanı testi](Scripts/veritabani.py) kısıtları denetler ve SQLite yedeğini boş bir veritabanına geri yükler. Ayrıca TumKodlar.sql dosyasını başka bir boş veritabanında çalıştırıp tüm tablo içeriklerini karşılaştırır. 19 denetimin sonucu raporun 15. bölümündedir.

[Tarayıcı testi](Scripts/tarayici.py) için Python Playwright ve Chromium kullanılır. 43 sorgunun satır sayıları bağımsız SQLite sonuçlarıyla karşılaştırılır. Testler ve sonuçları raporun 14. bölümünde açıklanmıştır.

```bash
python -m pip install playwright
python -m playwright install chromium
python Scripts/tarayici.py
```

Ekran görüntülerini yenilemek için son komuta `--gorsel` eklenir. Testler teslimdeki kurgusal veri kümesine göre yazılmıştır.
