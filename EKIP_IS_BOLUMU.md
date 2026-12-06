# 6 Kişilik Ekip İş Bölümü ve Sunum Rehberi

Proje, 6 ekip üyesinin her birinin bağımsız bir modülden sorumlu olduğu ve Git geçmişinin de her üyenin kendi adıyla commit edildiği bir yapıda hazırlanmıştır.

## Ekip Üyeleri ve Dosya Haritası

| Ekip Üyesi | Sorumlu Olduğu Modül | Dosyalar |
| :--- | :--- | :--- |
| **Beray** | Veri Modelleri, SQLite & Müfredat Şablonları | `storage/__init__.py`, `storage/models.py`, `storage/database.py`, `storage/curricula.py`, `requirements.txt`, `.gitignore` |
| **Ali** | Gazi Not Kuralları & Ortalama Motoru | `core/__init__.py`, `core/gazi_rules.py`, `core/calculator.py` |
| **Azra** | Türkçe Sesli Komut & Ayrıştırıcı | `voice/__init__.py`, `voice/command_parser.py`, `voice/speech_engine.py` |
| **Yağmur** | Günlük Planlayıcı Servisi & Ekranı | `planner/__init__.py`, `planner/planner_service.py`, `planner/planner_view.py` |
| **Selen** | Dersler, Sesli Giriş & Final Hedef Ekranı | `ui/__init__.py`, `ui/courses_view.py` |
| **Fatma** | Tema, Genel Bakış (Dashboard) & Ana Uygulama | `ui/theme.py`, `ui/dashboard_view.py`, `ui/app.py`, `main.py`, `tests/test_app.py`, `.vscode/settings.json` |

---

## Sunumda Hoca Sorarsa Kim Neyi Nasıl Anlatacak?

1. **Beray (Veritabanı ve Veri Modelleri):**
   - *"Uygulamadaki tüm dönem, ders, sınav/quiz kalemleri ve günlük görevleri Python'ın yerleşik `sqlite3` modülüyle kalıcı olarak sakladım. `storage/models.py` içinde veri sınıflarını, `storage/curricula.py` içinde Gazi EEM (%100/%30), Makina ve Endüstri Mühendisliği 240 AKTS müfredat profillerini ve `DatabaseManager` içinde yabancı anahtar (`ON DELETE CASCADE`) ile veri bütünlüğünü sağladım."*

2. **Ali (Gazi Not Sistemi ve Hesaplama Motoru):**
   - *"Gazi Üniversitesi yönetmeliğine göre `AA` (4.00) – `FF` (0.00) harf notu tablosunu `core/gazi_rules.py` içinde tanımladım; 40 altı doğrudan `FF`, `DC`/`DD` için `2.00` koşullu geçer kuralını ekledim. `core/calculator.py` içinde kredi ağırlıklı **DNO**, Güz+Bahar birleşik **Sene Sonu**, **GANO** ve ara notlara göre finalden alınması gereken minimum puanı (`calculate_required_final`) hesapladım."*

3. **Azra (Sesli Komut ve Doğal Dil Ayrıştırıcı):**
   - *"Kullanıcının '2 quiz 1 vize 1 final var' veya 'vize 70 quiz 1 85' gibi Türkçe cümlelerini `voice/command_parser.py` içinde sayı kelimeleri ve yüzde kalıplarıyla ayrıştırdım; eksik ağırlıkları otomatik %100'e dengeledim. `voice/speech_engine.py` içinde ise `sounddevice` ve `SpeechRecognition` (`tr-TR`) kullanarak arayüzü dondurmayan arka plan iş parçacığı (thread) ile mikrofon kaydı aldım."*

4. **Yağmur (Günlük Planlayıcı):**
   - *"`planner/planner_service.py` içinde tarihe göre görev listeleme, `Tümü / Bekleyen / Tamamlanan` filtreleme ve günlük tamamlanma oranı hesaplama servislerini yazdım. `planner/planner_view.py` ile tarih gezinme (`◀`, `Bugün`, `▶`), hızlı görev ekleme ve ilerleme çubuğu ekranını geliştirdim."*

5. **Selen (Dersler & Final Hedef Ekranı):**
   - *"`ui/courses_view.py` içinde dönem ve ders yönetimini, Azra'nın sesli komut motorunu bağlayan mikrofon/metin giriş çubuğunu, sınav/quiz satır editörünü (%100 ağırlık kontrolüyle) ve Ali'nin motorunu kullanan `DD`–`AA` Final Hedef kartlarını oluşturdum."*

6. **Fatma (Tema, Genel Bakış ve Entegrasyon):**
   - *"`ui/theme.py` ile göz yormayan Koyu/Açık mod uyumlu Gazi laciverti & arduvaz renk paletini belirledim. `ui/dashboard_view.py` içinde DNO, Sene Sonu, GANO ve bugünkü görev özet kartlarını topladım; `ui/app.py` ve `main.py` ile 6 modülü tek pencerede birbirine bağladım."*
