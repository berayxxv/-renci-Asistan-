# 6 Kişilik Ekip İş Bölümü ve Sunum Rehberi

Projedeki tüm kodlar sade Python (sözlükler, listeler, temel döngüler ve açık fonksiyonlar) kullanılarak **[main.py](main.py)** dosyasında 6 ayrı bölüm halinde birleştirilmiştir. Git geçmişinde de her bölüm ilgili ekip üyesinin adıyla commit edilmiştir.

## Ekip Üyeleri ve `main.py` Bölüm Haritası

| Ekip Üyesi | `main.py` Bölümü | Sorumlu Olduğu Yapılar |
| :--- | :--- | :--- |
| **Beray** | **Bölüm 1** — Veritabanı & Müfredatlar | `MUFREDAT_LISTESI`, `MUFREDATLAR`, `tr_kucuk()`, `Veritabani` |
| **Ali** | **Bölüm 2** — Gazi Not & Final Motoru | `GAZI_NOT_TABLOSU`, `puandan_harf_notu()`, `kosullu_gecti_mi()`, `dersi_hesapla()`, `ortalama_hesapla()`, `donem_ozetleri()`, `sene_sonu_ozetleri()`, `gano_hesapla()`, `final_hedefi_hesapla()` |
| **Azra** | **Bölüm 3** — Sesli Komut & Ayrıştırıcı | `sayilari_rakama_cevir()`, `agirliklari_dengele()`, `komut_coz()`, `SesDinleyici` |
| **Yağmur** | **Bölüm 4** — Günlük Planlayıcı | `tarihi_yaz()`, `gunluk_gorevleri_filtrele()`, `gunluk_ilerleme()`, `PlanlayiciEkrani` |
| **Selen** | **Bölüm 5** — Dersler & Final Ekranı | `DerslerEkrani` (kalem satırları, sesli giriş bağlantısı, final hedefleri) |
| **Fatma** | **Bölüm 6** — Tema, Genel Bakış & Ana Pencere | `TEMA`, `GenelBakisEkrani`, `GaziAsistanUygulamasi`, `baslat()`, `test_main.py` |

---

## Sunumda Hoca Sorarsa Kim Neyi Nasıl Anlatacak?

1. **Beray (Bölüm 1 — Veritabanı ve Hazır Müfredatlar):**
   - *"Tüm dönem, ders, sınav kalemi ve görev kayıtlarını Python'ın yerleşik `sqlite3` modülüyle `Veritabani` sınıfında topladım. Verileri karmaşık sınıflar yerine doğrudan okunabilir sözlük (`dict`) ve liste (`list`) olarak döndürdüm. `MUFREDATLAR` içinde Gazi EEM (%100/%30), Makina ve Endüstri Mühendisliği için 8 dönemlik (240 AKTS) şablonları tanımladım."*

2. **Ali (Bölüm 2 — Gazi Not Sistemi ve Hesaplamalar):**
   - *"`GAZI_NOT_TABLOSU` listesinde Gazi Üniversitesi'nin `AA` (4.00) – `FF` (0.00) aralığını tanımladım; `puandan_harf_notu()` ile 40 altı doğrudan `FF` kuralını, `kosullu_gecti_mi()` ile `DC`/`DD` için `2.00` barajını kontrol ettim. `ortalama_hesapla()`, `donem_ozetleri()`, `sene_sonu_ozetleri()`, `gano_hesapla()` ve `final_hedefi_hesapla()` fonksiyonlarıyla tüm kredi ağırlıklı hesapları yazdım."*

3. **Azra (Bölüm 3 — Türkçe Sesli Komut ve Ayrıştırıcı):**
   - *"Karmaşık regex ifadeleri yerine kelime kelime ilerleyen sade bir ayrıştırıcı yazdım. `sayilari_rakama_cevir()` 'iki quiz otuz beş' gibi ifadeleri sayıya çevirir; `komut_coz()` cümlenin planlayıcı görevi mi, sınav yapısı mı yoksa not girişi mi olduğunu belirler. `SesDinleyici` sınıfı ise `arka_planda_dinle()` içinde ayrı bir iş parçacığı (`threading.Thread`) başlatarak arayüzü dondurmadan mikrofondan Türkçe ses algılar."*

4. **Yağmur (Bölüm 4 — Günlük Planlayıcı):**
   - *"`gunluk_gorevleri_filtrele()` ve `gunluk_ilerleme()` yardımcı fonksiyonlarıyla tarihe göre `Tümü / Bekleyen / Tamamlanan` filtrelemesini ve günlük tamamlanma oranını hesapladım. `PlanlayiciEkrani` içinde tarih değiştirme (`◀`, `Bugün`, `▶`), hızlı görev ekleme ve ilerleme çubuğu arayüzünü kurdum."*

5. **Selen (Bölüm 5 — Dersler & Final Hedef Ekranı):**
   - *"`DerslerEkrani` içinde dönem/ders ekleme, düzenleme ve silme işlemlerini, Azra'nın `SesDinleyici` ve `komut_coz()` yapısına bağlanan ses/metin giriş çubuğunu, ağırlık toplamını canlı `%100` kontrol eden sınav kalemi satırlarını ve Ali'nin `final_hedefi_hesapla()` çıktısını gösteren `DD`–`AA` hedef kartlarını oluşturdum."*

6. **Fatma (Bölüm 6 — Tema, Genel Bakış ve Entegrasyon):**
   - *"`TEMA` sözlüğünde koyu/açık mod uyumlu renk ikililerini belirledim. `GenelBakisEkrani` ile DNO, Sene Sonu, GANO ve bugünkü görev özetini tek ekranda topladım; `GaziAsistanUygulamasi` ile yan menüyü, bölüm müfredat seçicisini ve tüm ekranların `her_seyi_yenile()` senkronizasyonunu sağladım."*

---

## Sunumda Gelebilecek Olası Teknik Sorular ve Cevapları

### Beray (Bölüm 1)
- **Soru:** Neden SQLite seçtiniz ve müfredat değişince görevler neden silinmiyor?
  - *Cevap:* SQLite Python ile hazır gelir, ek kurulum gerektirmez. `mufredat_yukle()` sadece `terms` tablosunu temizler (`ON DELETE CASCADE` ile dersler/sınavlar yenilenir), `planner_tasks` tablosundaki `course_id` ise `ON DELETE SET NULL` olduğu için günlük görevler korunur.

### Ali (Bölüm 2)
- **Soru:** Finalden kaç almam gerektiğini hangi formülle buluyorsunuz?
  - *Cevap:* Final dışındaki girilmiş notların katkısı `toplanan` olarak hesaplanır. Her harf barajı (`alt_puan`) için `(alt_puan - toplanan) / (final_agirlik / 100)` işlemi yapılır; sonuç ≤ 0 ise `Garanti`, > 100 ise `İmkânsız` gösterilir.

### Azra (Bölüm 3)
- **Soru:** Mikrofon veya internet yoksa sesli komut kısmı hata verip programı kapatır mı?
  - *Cevap:* Hayır. `mikrofon_hazir_mi()` önce cihazı kontrol eder, hata olursa kullanıcıya durum etiketinde Türkçe uyarı yazar. Kullanıcı aynı giriş kutusuna metin yazıp `Uygula` dediğinde birebir aynı `komut_coz()` fonksiyonu çalışır.

### Yağmur (Bölüm 4)
- **Soru:** Görevlerin tarihleri veritabanında nasıl tutuluyor?
  - *Cevap:* ISO formatında (`YYYY-MM-DD`) metin olarak tutulur; bu sayede `WHERE task_date = ?` sorguları hızlı ve sıralanabilir olur.

### Selen (Bölüm 5)
- **Soru:** Ses dinleme arka planda çalışırken arayüzü nasıl güvenle güncelliyorsunuz?
  - *Cevap:* Tkinter arayüzü sadece ana iş parçacığından güncellenebilir; bu yüzden `self.after(0, ...)` ile sonucu ana döngüye aktararak `komut_kutusu` ve ekranı güvenle yeniliyoruz.

### Fatma (Bölüm 6)
- **Soru:** Tüm kodları neden sadeleştirip tek dosyada topladınız?
  - *Cevap:* Öğrenci ekibi olarak her fonksiyonun kolayca okunabilmesi, ağır `dataclass`/generic tip yapıları olmadan temel `dict`/`list` mantığıyla anlatılabilmesi ve tüm projenin tek bir `main.py` dosyası üzerinden incelenip çalıştırılabilmesi için sadeleştirildi.
