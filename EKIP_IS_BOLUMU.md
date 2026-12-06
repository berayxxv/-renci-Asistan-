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


---

## Sunumda Gelebilecek Olası Teknik Sorular ve Cevapları

### 1. Beray — Veritabanı & Müfredat (`storage/`)
- **Soru 1: Neden SQLite seçtiniz ve veri bütünlüğünü nasıl korudunuz?**
  - *Cevap:* SQLite Python'ın standart kütüphanesinde (`sqlite3`) yerleşik geldiği için harici veritabanı sunucusu gerektirmez. `DatabaseManager._connect()` içinde `PRAGMA foreign_keys = ON` açtık ve tablolarda `ON DELETE CASCADE` kullandık; böylece bir dönem veya ders silindiğinde ona bağlı sınav kalemleri de otomatik temizlenir.
- **Soru 2: Bölüm müfredatı değiştirildiğinde günlük planlayıcı görevleri neden silinmiyor?**
  - *Cevap:* `load_curriculum_profile()` fonksiyonu yalnızca `terms` tablosunu temizleyip (cascade ile `courses` ve `exam_components` güncellenir) yeni müfredatı yükler; `planner_tasks` tablosundaki `course_id` alanı ise `ON DELETE SET NULL` olarak tanımlandığı için planlayıcı görevleri korunur.
- **Soru 3: Hazır müfredatlar (`CURRICULA`) nasıl yapılandırıldı?**
  - *Cevap:* `storage/curricula.py` içinde Özelleştirilmiş profilin yanında Gazi EEM (%100 İng.), Gazi EEM (%30 İng.), Gazi Makina ve Gazi Endüstri Mühendisliği için 8 dönem × 30 AKTS = 240 AKTS şablonları tanımlandı.

### 2. Ali — Gazi Not Sistemi & Ortalama Motoru (`core/`)
- **Soru 1: Gazi Üniversitesi'nin koşullu geçer ve doğrudan kalma kurallarını nasıl kodladınız?**
  - *Cevap:* `core/gazi_rules.py` içinde `GAZI_GRADE_SCALE` tablosuyla `AA` (4.00) – `FF` (0.00) sınırlarını tanımladık; 40 ve altı doğrudan `FF` olur (`FD` alt sınırı 41). `is_conditional_passed()` fonksiyonu ise `DC`/`DD` notları için referans ortalamanın en az `2.00` olmasını kontrol eder.
- **Soru 2: DNO, Sene Sonu Ortalaması ve GANO arasındaki farkı nasıl hesaplıyorsunuz?**
  - *Cevap:* `core/calculator.py` içinde tümü `calculate_gpa()` üzerinden ders kredisi ağırlıklı hesaplanır: `calculate_term_summaries()` dönem bazlı DNO'yu, `calculate_yearly_summaries()` `(year_number, academic_year)` anahtarıyla Güz ve Bahar'ı birleştirerek Sene Sonu Ortalamasını, `calculate_cumulative_gpa()` ise tüm tamamlanan dersler üzerinden GANO'yu üretir.
- **Soru 3: Finalde alınması gereken minimum puan nasıl bulunuyor?**
  - *Cevap:* `calculate_required_final()` final dışındaki girilmiş notların toplam katkısını (`earned_points`) hesaplar ve her hedef baraj (`DD=50` ... `AA=90` veya özel hedef) için `(hedef_puan - earned_points) / (final_ağırlığı / 100)` formülünü uygular; sonuca göre `Garanti` (≤ 0), `Ulaşılabilir` (≤ 75), `Zorlayıcı` (≤ 100) veya `İmkânsız` (> 100) etiketi atar.

### 3. Azra — Sesli Komut & Ayrıştırıcı (`voice/`)
- **Soru 1: Türkçe konuşmada "iki quiz bir vize" veya "vize 70 quiz 1 85" gibi komutları nasıl ayırt ediyorsunuz?**
  - *Cevap:* `voice/command_parser.py` içindeki `parse_voice_command()` önce Türkçe `İ/I` normalizasyonu yapıp `_parse_number_words()` ile yazı halindeki sayıları rakama çevirir. `var`, `yüzde`, `%` gibi yapı belirteçleri varsa yapı komutunu (`set_structure`), aksi halde not girişi kalıbını (`set_scores`) önceliklendirir.
- **Soru 2: Kullanıcı sınav ağırlıklarını söylemezse sistem ne yapıyor?**
  - *Cevap:* `_balance_weights()` eksik `Final` kalemini otomatik ekler ve belirtilmeyen ağırlıkları toplamı tam `%100` olacak şekilde (final 50, vize 30, quiz/ödev kalan pay oranında) dengeler.
- **Soru 3: Mikrofon kaydı sırasında arayüz neden donmuyor ve mikrofon yoksa ne oluyor?**
  - *Cevap:* `VoiceListener.listen_async()` kaydı `daemon=True` olan ayrı bir `threading.Thread` içinde yapar; `sounddevice.RawInputStream` + `wave` ile sesi bellekte WAV'a çevirip `SpeechRecognition` (`tr-TR`) üzerinden çözer. Mikrofon veya internet yoksa kullanıcı aynı giriş kutusundan metin yazarak aynı ayrıştırıcıyı kullanabilir.

### 4. Yağmur — Günlük Planlayıcı (`planner/`)
- **Soru 1: İş mantığı ile arayüzü neden iki ayrı dosyaya ayırdınız?**
  - *Cevap:* `planner/planner_service.py` içindeki `PlannerService` yalnızca veri sorgulama, `Tümü / Bekleyen / Tamamlanan` filtreleme ve günlük ilerleme oranını hesaplar; bu sayede `PlannerFrame` arayüzünü açmadan da birim testlerle doğrudan test edilebilir.
- **Soru 2: Tarihler veritabanında nasıl tutuluyor ve gün geçişi nasıl çalışıyor?**
  - *Cevap:* Görev tarihleri `YYYY-MM-DD` (ISO-8601) metin formatında saklanır. `PlannerFrame` üzerindeki `◀`, `Bugün`, `▶` butonları `self.current_date` nesnesini `timedelta(days=±1)` ile kaydırıp `refresh()` çağırır.
- **Soru 3: Sesli komutla eklenen bir görev planlayıcıda nasıl görünüyor?**
  - *Cevap:* Sesli komut görev eklediğinde `on_data_changed` geri çağrısı tetiklenir ve ana uygulama `refresh_all()` ile hem `PlannerFrame.refresh()` hem `DashboardFrame.refresh()` metodunu güncelleyerek yeni görevi anında gösterir.

### 5. Selen — Dersler & Final Hedef Ekranı (`ui/courses_view.py`)
- **Soru 1: Arka plan ses iş parçacığından arayüzü güncellerken neden `self.after(0, ...)` kullandınız?**
  - *Cevap:* Tkinter / CustomTkinter arayüz bileşenleri yalnızca ana iş parçacığından (main thread) güvenle güncellenebilir. `voice_listener_run()` içindeki `on_success`, `on_error` ve `on_status` callback'lerini `self.after(0, ...)` ile ana döngüye aktararak çökme ve yarış durumlarını önledik.
- **Soru 2: Sınav ağırlıkları toplamı %100 olmazsa kullanıcıyı nasıl uyarıyorsunuz?**
  - *Cevap:* Her kalemin ağırlık kutusuna `<KeyRelease>` olayı bağlıdır; `_update_weight_indicator()` anlık toplamı hesaplar, 100 ise yeşil `(Tam)`, değilse turuncu `(100 olmalı)` uyarısı gösterir.
- **Soru 3: Hazır müfredat dersinin kredisini veya adını değiştirmek istersek ne yapılıyor?**
  - *Cevap:* Sol alt paneldeki **Düzenle** butonu `_open_edit_course_dialog()` penceresini açar ve `db.update_course()` ile ders kodu, adı ve AKTS kredisini günceller; değişiklik anında ortalamalara yansır.

### 6. Fatma — Tema, Genel Bakış & Ana Uygulama (`ui/` ve `main.py`)
- **Soru 1: Koyu ve Açık tema geçişi tüm bileşenlerde nasıl tek seferde çalışıyor?**
  - *Cevap:* `ui/theme.py` içindeki `THEME` sözlüğünde her renk `(acik_tema_rengi, koyu_tema_rengi)` ikilisi olarak tanımlandı. CustomTkinter `ctk.set_appearance_mode("light" | "dark")` çağrıldığında bu ikililerden ilgili rengi tüm ekranlarda otomatik uygular.
- **Soru 2: Genel Bakış (Dashboard), Dersler ve Planlayıcı arasındaki senkronizasyon nasıl sağlanıyor?**
  - *Cevap:* `GaziAssistantApp` tüm alt ekranlara `on_data_changed=self.refresh_all` callback'i geçirir. Bir derse not girildiğinde veya planlayıcıda bir görev işaretlendiğinde `refresh_all()` tüm sekmelerdeki DNO, Sene Sonu, GANO ve görev sayaçlarını yeniler.
- **Soru 3: Yan menüden bölüm müfredatı seçildiğinde neden onay penceresi çıkıyor?**
  - *Cevap:* `_confirm_load_curriculum()` kullanıcının yanlışlıkla mevcut dönem/ders notlarını ezmesini önlemek için onay ister; onaylandığında `db.load_curriculum_profile()` çalışır, seçim sıfırlanır ve kullanıcı doğrudan **Dersler & Notlar** ekranına yönlendirilir.
