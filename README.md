# Gazi Öğrenci Asistanı

Gazi Üniversitesi öğrencileri için sade Python diliyle yazılmış ve **6 kişilik modüler iş bölümüyle tek dosyada (`main.py`) birleştirilmiş** masaüstü öğrenci asistanı uygulamasıdır.

## Özellikler
- **Gazi Üniversitesi Müfredat Seçici:** Sol menüden **Özelleştirilmiş**, **Gazi EEM (%100 İng.)**, **Gazi EEM (%30 İng.)**, **Gazi Makina Müh.** veya **Gazi Endüstri Müh.** (8 dönem, 240 AKTS) profillerini tek tıkla yükleyip düzenleyebilme.
- **Gazi Üniversitesi Not Sistemi:** Mutlak değerlendirme ölçeği (`AA`–`FF`), koşullu geçer (`DC`/`DD` için `2.00` barajı) ve 40 altı doğrudan `FF` kuralı.
- **Kapsamlı Ortalama Takibi:** Dönem Sonu (**DNO**), Güz + Bahar birleşik **Sene Sonu Ortalaması** ve Genel Ortalama (**GANO**).
- **Final Hedef Hesaplayıcı:** Girilen vize, quiz, ödev ve lab notlarına göre final sınavından her harf notu (`DD`–`AA`) veya özel puan hedefi için alınması gereken minimum notu hesaplar.
- **Sesli Komut & Metinle Hızlı Giriş:** Mikrofonla Türkçe olarak *"Veri Yapıları dersinde 2 quiz 1 vize 1 final var"* veya *"vize 70 quiz 1 85"* diyerek kalem ve not tanımlama (mikrofon yoksa aynı kutudan metinle de çalışır).
- **Günlük Planlayıcı:** Tarih bazlı yapılacaklar listesi, kategori/öncelik seçimi ve günlük ilerleme takibi.
- **Sakin ve Modern Arayüz:** Koyu ve Açık tema desteğiyle göz yormayan Gazi laciverti & arduvaz tasarımı.

## Kod Yapısı (Tek Dosya — `main.py`)
- **Bölüm 1 (Beray):** `MUFREDATLAR`, `Veritabani` (SQLite kayıt ve müfredat yükleme)
- **Bölüm 2 (Ali):** `GAZI_NOT_TABLOSU`, `dersi_hesapla()`, `ortalama_hesapla()`, `final_hedefi_hesapla()`
- **Bölüm 3 (Azra):** `sayilari_rakama_cevir()`, `komut_coz()`, `SesDinleyici`
- **Bölüm 4 (Yağmur):** `gunluk_gorevleri_filtrele()`, `gunluk_ilerleme()`, `PlanlayiciEkrani`
- **Bölüm 5 (Selen):** `DerslerEkrani`
- **Bölüm 6 (Fatma):** `TEMA`, `GenelBakisEkrani`, `GaziAsistanUygulamasi`, `baslat()`

## Kurulum ve Çalıştırma (VS Code)
1. Klasörü VS Code ile açın (`C:\python\gazi-ogrenci-asistani`).
2. Gerekirse bağımlılıkları kurmak için:
   ```powershell
   .\.venv\Scripts\pip.exe install -r requirements.txt
   ```
3. Uygulamayı başlatmak için:
   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```
4. Testleri çalıştırmak için:
   ```powershell
   .\.venv\Scripts\python.exe -m unittest test_main.py -v
   ```
