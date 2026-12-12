"""
Gazi Üniversitesi Öğrenci Asistanı (Sadeleştirilmiş Tek Dosya Sürümü)

Ekip İş Bölümü ve Bölüm Haritası:
  - Bölüm 1 (Beray):  SQLite veritabanı işlemleri ve Gazi müfredat verileri
  - Bölüm 2 (Ali):    Gazi Üniversitesi not sistemi, DNO / Sene Sonu / GANO ve final hesaplayıcı
  - Bölüm 3 (Azra):   Türkçe sesli komut motoru ve cümle ayrıştırıcı
  - Bölüm 4 (Yağmur): Günlük planlayıcı yardımcı fonksiyonları ve arayüz ekranı
  - Bölüm 5 (Selen):  Dersler, sınav/quiz satırları, sesli giriş ve final hedef ekranı
  - Bölüm 6 (Fatma):  Renk teması, Genel Bakış (Dashboard) ve ana uygulama penceresi
"""

from datetime import date, timedelta
import io
from pathlib import Path
import sqlite3
import sys
import threading
import wave

try:
    import customtkinter as ctk
except ModuleNotFoundError:
    ctk = None

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    import sounddevice as sd
except Exception:
    sd = None

_BASE_FRAME = ctk.CTkFrame if ctk is not None else object
_BASE_APP = ctk.CTk if ctk is not None else object


# ==============================================================================
# BÖLÜM 1 — BERAY: VERİTABANI VE GAZİ MÜFREDAT VERİLERİ
# ==============================================================================

MUFREDAT_LISTESI = [
    ("custom", "Özelleştirilmiş"),
    ("eem_100", "Gazi EEM (%100 İng.)"),
    ("eem_30", "Gazi EEM (%30 İng.)"),
    ("makine", "Gazi Makina Müh."),
    ("endustri", "Gazi Endüstri Müh."),
]

MUFREDATLAR = {
    "custom": {
        "name": "Özelleştirilmiş",
        "description": "Kendi dönem, ders ve kredi yapınızı serbestçe oluşturun.",
        "terms": [
            (1, "Güz", "2025-2026", [
                ("DERS101", "Örnek Ders", 4.0),
            ]),
        ],
    },
    "eem_100": {
        "name": "Gazi EEM (%100 İng.)",
        "description": "Gazi Üniversitesi Mühendislik Fakültesi Elektrik-Elektronik Mühendisliği (%100 İngilizce) — 240 AKTS",
        "terms": [
            (1, "Güz", "2022-2023", [
                ("EEE101", "Intro. to Electrical-Electronics Eng.", 2.0),
                ("EEE103", "Computer Programming", 6.0),
                ("EEE105", "Material Science", 5.0),
                ("MATH101", "Mathematics I", 6.0),
                ("PHYS103", "Physics I", 6.0),
                ("ENG103", "English I", 3.0),
                ("HIST101", "Atatürk's Principles & History I", 2.0),
            ]),
            (1, "Bahar", "2022-2023", [
                ("MATH102", "Mathematics II", 6.0),
                ("PHYS104", "Physics II", 6.0),
                ("PHYS156", "Physics Laboratory", 2.0),
                ("CHEM104", "General Chemistry", 5.0),
                ("EEE102", "Linear Algebra", 6.0),
                ("ENG104", "English II", 3.0),
                ("HIST102", "Atatürk's Principles & History II", 2.0),
            ]),
            (2, "Güz", "2023-2024", [
                ("EEE201", "Engineering Mathematics", 6.0),
                ("EEE221", "Circuit Theory I", 7.0),
                ("EEE223", "Circuit Theory Laboratory I", 2.0),
                ("EEE231", "Logic Circuit Design", 5.0),
                ("EEE205", "Differential Equations", 5.0),
                ("ENG203", "Academic English I", 3.0),
                ("TUR101", "Turkish Language I", 2.0),
            ]),
            (2, "Bahar", "2023-2024", [
                ("EEE222", "Circuit Theory II", 6.0),
                ("EEE224", "Circuit Theory Laboratory II", 2.0),
                ("EEE232", "Electromagnetic Theory I", 6.0),
                ("EEE234", "Electronics I", 6.0),
                ("EEE236", "Probability & Random Variables", 5.0),
                ("ENG204", "Academic English II", 3.0),
                ("TUR102", "Turkish Language II", 2.0),
            ]),
            (3, "Güz", "2024-2025", [
                ("EEE301", "Seminar", 2.0),
                ("EEE321", "Signals and Systems", 6.0),
                ("EEE331", "Electromagnetic Waves", 5.0),
                ("EEE341", "Electronics II", 6.0),
                ("EEE343", "Electronics Laboratory", 3.0),
                ("EEE351", "Electromechanical Energy Conversion I", 6.0),
                ("EEE300", "Summer Practice I", 2.0),
            ]),
            (3, "Bahar", "2024-2025", [
                ("EEE361", "Control Systems", 6.0),
                ("EEE372", "Communication Systems", 6.0),
                ("EEE382", "Microprocessors", 6.0),
                ("EEE384", "Microprocessors Laboratory", 2.0),
                ("EEE352", "Power Systems Analysis", 5.0),
                ("EEE312", "Numerical Methods", 5.0),
            ]),
            (4, "Güz", "2025-2026", [
                ("EEE400", "Summer Practice II", 2.0),
                ("EEE421", "Engineering Design I", 6.0),
                ("EEE411", "Digital Signal Processing", 6.0),
                ("EEE431", "Technical Elective I", 5.0),
                ("EEE433", "Technical Elective II", 5.0),
                ("EEE441", "Non-Technical Elective I", 3.0),
                ("OHS401", "Occupational Health & Safety I", 3.0),
            ]),
            (4, "Bahar", "2025-2026", [
                ("EEE422", "Engineering Design II", 8.0),
                ("EEE432", "Technical Elective III", 5.0),
                ("EEE434", "Technical Elective IV", 5.0),
                ("EEE436", "Technical Elective V", 5.0),
                ("EEE442", "Non-Technical Elective II", 4.0),
                ("OHS402", "Occupational Health & Safety II", 3.0),
            ]),
        ],
    },
    "eem_30": {
        "name": "Gazi EEM (%30 İng.)",
        "description": "Gazi Üniversitesi Mühendislik Fakültesi Elektrik-Elektronik Mühendisliği (%30 İngilizce) — 240 AKTS",
        "terms": [
            (1, "Güz", "2022-2023", [
                ("EEE101", "Intro. to Electrical-Electronics Eng.", 2.0),
                ("EEE103", "Computer Programming", 6.0),
                ("EEE105", "Material Science", 5.0),
                ("MATH101", "Mathematics I", 6.0),
                ("FIZ103", "Fizik I", 6.0),
                ("ENG103", "İngilizce I", 3.0),
                ("TAR101", "Atatürk İlkeleri ve İnkılap Tarihi I", 2.0),
            ]),
            (1, "Bahar", "2022-2023", [
                ("MAT102", "Matematik II", 6.0),
                ("FIZ104", "Fizik II", 6.0),
                ("FIZ156", "Fizik Laboratuvarı", 2.0),
                ("KIM104", "Genel Kimya", 5.0),
                ("EEM102", "Lineer Cebir", 6.0),
                ("ENG104", "İngilizce II", 3.0),
                ("TAR102", "Atatürk İlkeleri ve İnkılap Tarihi II", 2.0),
            ]),
            (2, "Güz", "2023-2024", [
                ("EEE201", "Engineering Mathematics", 6.0),
                ("EEE221", "Circuit Theory I", 7.0),
                ("EEE223", "Circuit Theory Laboratory I", 2.0),
                ("EEM211", "Mantık Devre Tasarımı", 5.0),
                ("MAT201", "Diferansiyel Denklemler", 5.0),
                ("ENG203", "Akademik İngilizce I", 3.0),
                ("TUR101", "Türk Dili I", 2.0),
            ]),
            (2, "Bahar", "2023-2024", [
                ("EEM222", "Devre Teorisi II", 6.0),
                ("EEM224", "Devre Teorisi Laboratuvarı II", 2.0),
                ("EEE232", "Electromagnetic Theory I", 6.0),
                ("EEE234", "Electronics I", 6.0),
                ("EEM242", "Olasılık ve Rastlantı Değişkenleri", 5.0),
                ("ENG204", "Akademik İngilizce II", 3.0),
                ("TUR102", "Türk Dili II", 2.0),
            ]),
            (3, "Güz", "2024-2025", [
                ("EEE301", "Seminar", 2.0),
                ("EEM321", "İşaretler ve Sistemler", 6.0),
                ("EEM331", "Elektromanyetik Dalgalar", 5.0),
                ("EEM341", "Elektronik II", 6.0),
                ("EEM343", "Elektronik Laboratuvarı", 3.0),
                ("EEM351", "Elektromekanik Enerji Dönüşümü I", 6.0),
                ("EEM300", "Staj I", 2.0),
            ]),
            (3, "Bahar", "2024-2025", [
                ("EEE361", "Control Systems", 6.0),
                ("EEE372", "Communication Systems", 6.0),
                ("EEM382", "Mikroişlemciler", 6.0),
                ("EEM384", "Mikroişlemciler Laboratuvarı", 2.0),
                ("EEM352", "Güç Sistemleri Analizi", 5.0),
                ("EEM312", "Sayısal Yöntemler", 5.0),
            ]),
            (4, "Güz", "2025-2026", [
                ("EEM400", "Staj II", 2.0),
                ("EEE421", "Engineering Design I", 6.0),
                ("EEM411", "Sayısal İşaret İşleme", 6.0),
                ("EEM431", "Teknik Seçmeli I", 5.0),
                ("EEM433", "Teknik Seçmeli II", 5.0),
                ("EEM441", "Sosyal Seçmeli I", 3.0),
                ("ISG401", "İş Sağlığı ve Güvenliği I", 3.0),
            ]),
            (4, "Bahar", "2025-2026", [
                ("EEE422", "Engineering Design II", 8.0),
                ("EEM432", "Teknik Seçmeli III", 5.0),
                ("EEM434", "Teknik Seçmeli IV", 5.0),
                ("EEM436", "Teknik Seçmeli V", 5.0),
                ("EEM442", "Sosyal Seçmeli II", 4.0),
                ("ISG402", "İş Sağlığı ve Güvenliği II", 3.0),
            ]),
        ],
    },
    "makine": {
        "name": "Gazi Makina Müh.",
        "description": "Gazi Üniversitesi Mühendislik Fakültesi Makina Mühendisliği — 240 AKTS",
        "terms": [
            (1, "Güz", "2022-2023", [
                ("MATH101", "Matematik I", 6.0),
                ("FIZ103", "Fizik I", 6.0),
                ("KIM103", "Genel Kimya", 6.0),
                ("KIM151", "Kimya Laboratuvarı", 2.0),
                ("ME103", "Computer Aided Technical Drawing I", 5.0),
                ("ENG103", "İngilizce I", 3.0),
                ("TAR101", "Atatürk İlkeleri ve İnkılap Tarihi I", 2.0),
            ]),
            (1, "Bahar", "2022-2023", [
                ("MAT102", "Matematik II", 6.0),
                ("FIZ104", "Fizik II", 6.0),
                ("FIZ156", "Fizik Laboratuvarı", 2.0),
                ("ME104", "Computer Aided Technical Drawing II", 5.0),
                ("MM106", "Bilgisayar Programlama", 6.0),
                ("ENG104", "İngilizce II", 3.0),
                ("TAR102", "Atatürk İlkeleri ve İnkılap Tarihi II", 2.0),
            ]),
            (2, "Güz", "2023-2024", [
                ("MM201", "Statik", 6.0),
                ("ME203", "Thermodynamics I", 5.0),
                ("MM205", "Malzeme Bilimi", 5.0),
                ("MAT201", "Diferansiyel Denklemler", 5.0),
                ("MM207", "Lineer Cebir", 4.0),
                ("ENG203", "Akademik İngilizce I", 3.0),
                ("TUR101", "Türk Dili I", 2.0),
            ]),
            (2, "Bahar", "2023-2024", [
                ("MM202", "Dinamik", 5.0),
                ("MM204", "Mukavemet I", 6.0),
                ("ME206", "Thermodynamics II", 5.0),
                ("MM208", "İmal Usulleri", 5.0),
                ("MM210", "Mühendislik Matematiği", 4.0),
                ("ENG204", "Akademik İngilizce II", 3.0),
                ("TUR102", "Türk Dili II", 2.0),
            ]),
            (3, "Güz", "2024-2025", [
                ("ME301", "Fluid Mechanics I", 5.0),
                ("MM303", "Mukavemet II", 5.0),
                ("MM305", "Makina Elemanları I", 6.0),
                ("MM307", "Mekanizma Tekniği", 5.0),
                ("MM309", "Sayısal Analiz", 4.0),
                ("MM311", "Ölçme Tekniği", 3.0),
                ("MM300", "Staj I", 2.0),
            ]),
            (3, "Bahar", "2024-2025", [
                ("ME302", "Fluid Mechanics II", 5.0),
                ("ME304", "Heat Transfer", 6.0),
                ("MM306", "Makina Elemanları II", 6.0),
                ("MM308", "Makina Dinamiği", 5.0),
                ("MM310", "Otomatik Kontrol", 5.0),
                ("MM312", "Makina Mühendisliği Lab. I", 3.0),
            ]),
            (4, "Güz", "2025-2026", [
                ("MM400", "Staj II", 2.0),
                ("MM401", "Mühendislik Tasarımı I", 6.0),
                ("MM403", "Makina Mühendisliği Lab. II", 3.0),
                ("MM411", "İçten Yanmalı Motorlar", 5.0),
                ("MM421", "Teknik Seçmeli I", 5.0),
                ("MM423", "Teknik Seçmeli II", 6.0),
                ("ISG401", "İş Sağlığı ve Güvenliği I", 3.0),
            ]),
            (4, "Bahar", "2025-2026", [
                ("MM402", "Mühendislik Tasarımı II", 8.0),
                ("MM412", "Isıtma, Soğutma ve İklimlendirme", 5.0),
                ("MM422", "Teknik Seçmeli III", 5.0),
                ("MM424", "Teknik Seçmeli IV", 5.0),
                ("MM432", "Sosyal Seçmeli", 4.0),
                ("ISG402", "İş Sağlığı ve Güvenliği II", 3.0),
            ]),
        ],
    },
    "endustri": {
        "name": "Gazi Endüstri Müh.",
        "description": "Gazi Üniversitesi Mühendislik Fakültesi Endüstri Mühendisliği — 240 AKTS",
        "terms": [
            (1, "Güz", "2022-2023", [
                ("MATH101", "Calculus I", 6.0),
                ("FIZ103", "Fizik I", 6.0),
                ("KIM103", "Kimya", 6.0),
                ("KIM151", "Kimya Laboratuvarı", 2.0),
                ("ME103", "Computer Aided Technical Drawing", 5.0),
                ("ENG103", "İngilizce I", 3.0),
                ("TAR101", "Atatürk İlkeleri ve İnkılap Tarihi I", 2.0),
            ]),
            (1, "Bahar", "2022-2023", [
                ("MAT102", "Matematik II", 6.0),
                ("PHYS104", "Physics II", 6.0),
                ("FIZ156", "Fizik Laboratuvarı", 2.0),
                ("ENM104", "Bilgisayar Programlama I", 6.0),
                ("ENM106", "Endüstri Mühendisliğine Giriş", 5.0),
                ("ENG104", "İngilizce II", 3.0),
                ("TAR102", "Atatürk İlkeleri ve İnkılap Tarihi II", 2.0),
            ]),
            (2, "Güz", "2023-2024", [
                ("ENM201", "Bilgisayar Programlama II", 6.0),
                ("IE205", "Linear Algebra", 5.0),
                ("IE207", "Probability", 5.0),
                ("MAT201", "Diferansiyel Denklemler", 5.0),
                ("IE223", "Material Science", 4.0),
                ("ENG203", "Akademik İngilizce I", 3.0),
                ("TUR101", "Türk Dili I", 2.0),
            ]),
            (2, "Bahar", "2023-2024", [
                ("IE202", "Operations Research I", 6.0),
                ("ENM208", "Mühendislik İstatistiği", 5.0),
                ("IE226", "Cost Analysis", 5.0),
                ("IE224", "Manufacturing Process", 4.0),
                ("ENM210", "Mühendislik Ekonomisi", 5.0),
                ("ENG204", "Akademik İngilizce II", 3.0),
                ("TUR102", "Türk Dili II", 2.0),
            ]),
            (3, "Güz", "2024-2025", [
                ("ENM301", "Staj I", 2.0),
                ("IE303", "Operations Research II", 6.0),
                ("ENM305", "İş Etüdü ve Ergonomi", 5.0),
                ("ENM307", "Kalite Yönetimi ve İstatistiksel Proses Kontrol", 6.0),
                ("ENM309", "Veritabanı ve Bilgi Sistemleri", 6.0),
                ("ENM311", "Proje Yönetimi", 5.0),
            ]),
            (3, "Bahar", "2024-2025", [
                ("ENM312", "Üretim Planlama ve Stok Kontrolü", 5.0),
                ("ENM314", "Tesis Planlama", 5.0),
                ("ENM316", "Benzetim", 5.0),
                ("ENM318", "Sistem Analizi ve Tasarımı", 5.0),
                ("IE320", "Operations Research III", 5.0),
                ("ENM322", "İnsan Kaynakları Yönetimi", 5.0),
            ]),
            (4, "Güz", "2025-2026", [
                ("ENM401", "Staj II", 2.0),
                ("ENM403", "Sistem Tasarımı I", 6.0),
                ("ENM405", "Tedarik Zinciri Yönetimi", 6.0),
                ("ENM411", "Teknik Seçmeli I", 5.0),
                ("ENM413", "Teknik Seçmeli II", 5.0),
                ("ENM421", "Sosyal Seçmeli I", 3.0),
                ("ISG401", "İş Sağlığı ve Güvenliği I", 3.0),
            ]),
            (4, "Bahar", "2025-2026", [
                ("ENM404", "Sistem Tasarımı II", 8.0),
                ("ENM412", "Teknik Seçmeli III", 5.0),
                ("ENM414", "Teknik Seçmeli IV", 5.0),
                ("ENM416", "Teknik Seçmeli V", 5.0),
                ("ENM422", "Sosyal Seçmeli II", 4.0),
                ("ISG402", "İş Sağlığı ve Güvenliği II", 3.0),
            ]),
        ],
    },
}


def tr_kucuk(metin):
    """Türkçe İ ve I harflerini bozmadan küçük harfe çevirir."""
    return metin.replace("İ", "i").replace("I", "ı").lower().strip()


class Veritabani:
    """Tüm dönem, ders, sınav kalemi ve görev kayıtlarını SQLite ile yönetir."""

    def __init__(self, db_path=None):
        if db_path is None:
            klasor = Path(__file__).resolve().parent / "data"
            klasor.mkdir(parents=True, exist_ok=True)
            self.db_path = str(klasor / "gazi_assistant.db")
        else:
            Path(db_path).resolve().parent.mkdir(parents=True, exist_ok=True)
            self.db_path = str(db_path)
        self._tablolari_kur()

    def _baglan(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _tablolari_kur(self):
        conn = self._baglan()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS terms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year_number INTEGER NOT NULL,
                    semester_name TEXT NOT NULL,
                    academic_year TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS courses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    term_id INTEGER NOT NULL,
                    code TEXT NOT NULL,
                    name TEXT NOT NULL,
                    credits REAL NOT NULL,
                    FOREIGN KEY (term_id) REFERENCES terms(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS exam_components (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    course_id INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    weight REAL NOT NULL,
                    score REAL,
                    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS planner_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Ders',
                    priority TEXT NOT NULL DEFAULT 'Orta',
                    is_done INTEGER NOT NULL DEFAULT 0,
                    course_id INTEGER,
                    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    # ---- Ayarlar ve Hazır Müfredat ----

    def ayar_al(self, anahtar, varsayilan=None):
        conn = self._baglan()
        try:
            satir = conn.execute("SELECT value FROM settings WHERE key = ?", (anahtar,)).fetchone()
            return satir["value"] if satir is not None else varsayilan
        finally:
            conn.close()

    def ayar_kaydet(self, anahtar, deger):
        conn = self._baglan()
        try:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (anahtar, str(deger)),
            )
            conn.commit()
        finally:
            conn.close()

    def mufredat_yukle(self, profil_kodu):
        """Seçili bölüm müfredatını yükler (planlayıcı görevleri silinmez)."""
        if profil_kodu not in MUFREDATLAR:
            raise ValueError("Bilinmeyen müfredat profili: " + str(profil_kodu))

        profil = MUFREDATLAR[profil_kodu]
        conn = self._baglan()
        try:
            conn.execute("DELETE FROM terms")
            for sinif, donem_adi, yil_adi, ders_listesi in profil["terms"]:
                cur = conn.execute(
                    "INSERT INTO terms (year_number, semester_name, academic_year) VALUES (?, ?, ?)",
                    (int(sinif), donem_adi, yil_adi),
                )
                donem_id = cur.lastrowid
                for kod, ad, kredi in ders_listesi:
                    d_cur = conn.execute(
                        "INSERT INTO courses (term_id, code, name, credits) VALUES (?, ?, ?, ?)",
                        (donem_id, kod.strip().upper(), ad.strip(), float(kredi)),
                    )
                    ders_id = d_cur.lastrowid
                    conn.execute(
                        "INSERT INTO exam_components (course_id, kind, title, weight, score) VALUES (?, 'vize', 'Vize', 40.0, NULL)",
                        (ders_id,),
                    )
                    conn.execute(
                        "INSERT INTO exam_components (course_id, kind, title, weight, score) VALUES (?, 'final', 'Final', 60.0, NULL)",
                        (ders_id,),
                    )
            conn.execute(
                "INSERT INTO settings (key, value) VALUES ('active_curriculum', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (profil_kodu,),
            )
            conn.commit()
        finally:
            conn.close()

    # ---- Dönem İşlemleri ----

    def donemleri_getir(self):
        conn = self._baglan()
        try:
            satirlar = conn.execute(
                "SELECT id, year_number, semester_name, academic_year FROM terms ORDER BY year_number ASC, id ASC"
            ).fetchall()
            sonuc = []
            for r in satirlar:
                sonuc.append({
                    "id": r["id"],
                    "year_number": r["year_number"],
                    "semester_name": r["semester_name"],
                    "academic_year": r["academic_year"],
                    "label": f"{r['year_number']}. Sınıf {r['semester_name']} ({r['academic_year']})",
                })
            return sonuc
        finally:
            conn.close()

    def donem_ekle(self, sinif, donem_adi, akademik_yil):
        conn = self._baglan()
        try:
            cur = conn.execute(
                "INSERT INTO terms (year_number, semester_name, academic_year) VALUES (?, ?, ?)",
                (int(sinif), donem_adi.strip(), akademik_yil.strip()),
            )
            conn.commit()
            yeni_id = cur.lastrowid
        finally:
            conn.close()
        return {
            "id": yeni_id,
            "year_number": int(sinif),
            "semester_name": donem_adi.strip(),
            "academic_year": akademik_yil.strip(),
            "label": f"{int(sinif)}. Sınıf {donem_adi.strip()} ({akademik_yil.strip()})",
        }

    # ---- Ders ve Sınav Kalemi İşlemleri ----

    def _dersleri_doldur(self, conn, satirlar):
        dersler = []
        for r in satirlar:
            kalem_satirlari = conn.execute(
                "SELECT id, course_id, kind, title, weight, score FROM exam_components WHERE course_id = ? ORDER BY id ASC",
                (r["id"],),
            ).fetchall()
            kalemler = []
            for k in kalem_satirlari:
                kalemler.append({
                    "id": k["id"],
                    "course_id": k["course_id"],
                    "kind": k["kind"],
                    "title": k["title"],
                    "weight": float(k["weight"]),
                    "score": float(k["score"]) if k["score"] is not None else None,
                })
            dersler.append({
                "id": r["id"],
                "term_id": r["term_id"],
                "code": r["code"],
                "name": r["name"],
                "credits": float(r["credits"]),
                "components": kalemler,
            })
        return dersler

    def dersleri_getir(self, donem_id):
        conn = self._baglan()
        try:
            satirlar = conn.execute(
                "SELECT id, term_id, code, name, credits FROM courses WHERE term_id = ? ORDER BY id ASC",
                (donem_id,),
            ).fetchall()
            return self._dersleri_doldur(conn, satirlar)
        finally:
            conn.close()

    def tum_dersleri_getir(self):
        conn = self._baglan()
        try:
            satirlar = conn.execute(
                "SELECT id, term_id, code, name, credits FROM courses ORDER BY term_id ASC, id ASC"
            ).fetchall()
            return self._dersleri_doldur(conn, satirlar)
        finally:
            conn.close()

    def ders_getir(self, ders_id):
        conn = self._baglan()
        try:
            satirlar = conn.execute(
                "SELECT id, term_id, code, name, credits FROM courses WHERE id = ?",
                (ders_id,),
            ).fetchall()
            liste = self._dersleri_doldur(conn, satirlar)
            return liste[0] if liste else None
        finally:
            conn.close()

    def isimle_ders_bul(self, aranan):
        hedef = tr_kucuk(aranan)
        if not hedef:
            return None
        tum = self.tum_dersleri_getir()
        for ders in tum:
            if tr_kucuk(ders["name"]) == hedef or tr_kucuk(ders["code"]) == hedef:
                return ders
        for ders in tum:
            if hedef in tr_kucuk(ders["name"]) or tr_kucuk(ders["name"]) in hedef:
                return ders
        return None

    def ders_ekle(self, donem_id, kod, ad, kredi):
        conn = self._baglan()
        try:
            cur = conn.execute(
                "INSERT INTO courses (term_id, code, name, credits) VALUES (?, ?, ?, ?)",
                (donem_id, kod.strip().upper(), ad.strip(), float(kredi)),
            )
            conn.commit()
            yeni_id = cur.lastrowid
        finally:
            conn.close()
        return {
            "id": yeni_id,
            "term_id": donem_id,
            "code": kod.strip().upper(),
            "name": ad.strip(),
            "credits": float(kredi),
            "components": [],
        }

    def ders_guncelle(self, ders_id, kod, ad, kredi):
        conn = self._baglan()
        try:
            conn.execute(
                "UPDATE courses SET code = ?, name = ?, credits = ? WHERE id = ?",
                (kod.strip().upper(), ad.strip(), float(kredi), ders_id),
            )
            conn.commit()
        finally:
            conn.close()

    def ders_sil(self, ders_id):
        conn = self._baglan()
        try:
            conn.execute("DELETE FROM courses WHERE id = ?", (ders_id,))
            conn.commit()
        finally:
            conn.close()

    def bilesenleri_kaydet(self, ders_id, bilesenler):
        conn = self._baglan()
        try:
            conn.execute("DELETE FROM exam_components WHERE course_id = ?", (ders_id,))
            for b in bilesenler:
                puan = float(b["score"]) if b.get("score") is not None else None
                conn.execute(
                    "INSERT INTO exam_components (course_id, kind, title, weight, score) VALUES (?, ?, ?, ?, ?)",
                    (ders_id, b["kind"], b["title"].strip(), float(b["weight"]), puan),
                )
            conn.commit()
        finally:
            conn.close()

    def bilesen_puani_guncelle(self, bilesen_id, puan):
        conn = self._baglan()
        try:
            conn.execute(
                "UPDATE exam_components SET score = ? WHERE id = ?",
                (float(puan) if puan is not None else None, bilesen_id),
            )
            conn.commit()
        finally:
            conn.close()

    # ---- Planlayıcı Görev İşlemleri ----

    def gorevleri_getir(self, tarih_metin):
        conn = self._baglan()
        try:
            satirlar = conn.execute(
                "SELECT id, task_date, title, category, priority, is_done, course_id "
                "FROM planner_tasks WHERE task_date = ? ORDER BY is_done ASC, id ASC",
                (tarih_metin,),
            ).fetchall()
            sonuc = []
            for r in satirlar:
                sonuc.append({
                    "id": r["id"],
                    "task_date": r["task_date"],
                    "title": r["title"],
                    "category": r["category"],
                    "priority": r["priority"],
                    "is_done": bool(r["is_done"]),
                    "course_id": r["course_id"],
                })
            return sonuc
        finally:
            conn.close()

    def gorev_ekle(self, tarih_metin, baslik, kategori="Ders", oncelik="Orta", ders_id=None):
        conn = self._baglan()
        try:
            cur = conn.execute(
                "INSERT INTO planner_tasks (task_date, title, category, priority, is_done, course_id) VALUES (?, ?, ?, ?, 0, ?)",
                (tarih_metin, baslik.strip(), kategori, oncelik, ders_id),
            )
            conn.commit()
            yeni_id = cur.lastrowid
        finally:
            conn.close()
        return {
            "id": yeni_id,
            "task_date": tarih_metin,
            "title": baslik.strip(),
            "category": kategori,
            "priority": oncelik,
            "is_done": False,
            "course_id": ders_id,
        }

    def gorev_durumu_degistir(self, gorev_id, bitti_mi):
        conn = self._baglan()
        try:
            conn.execute(
                "UPDATE planner_tasks SET is_done = ? WHERE id = ?",
                (1 if bitti_mi else 0, gorev_id),
            )
            conn.commit()
        finally:
            conn.close()

    def gorev_sil(self, gorev_id):
        conn = self._baglan()
        try:
            conn.execute("DELETE FROM planner_tasks WHERE id = ?", (gorev_id,))
            conn.commit()
        finally:
            conn.close()

    # ---- İlk Açılış Örnek Verisi ----

    def ornek_veri_yukle(self):
        """Veritabanı boşsa örnek Gazi dönemleri ve görevleri ekler."""
        if self.ayar_al("active_curriculum") is None:
            self.ayar_kaydet("active_curriculum", "custom")
        if self.donemleri_getir():
            return

        d1 = self.donem_ekle(1, "Güz", "2024-2025")
        c1 = self.ders_ekle(d1["id"], "BM101", "Algoritmalar ve Programlama I", 5.0)
        self.bilesenleri_kaydet(c1["id"], [
            {"kind": "quiz", "title": "Quiz 1", "weight": 10, "score": 85},
            {"kind": "quiz", "title": "Quiz 2", "weight": 10, "score": 90},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 82},
            {"kind": "final", "title": "Final", "weight": 50, "score": 88},
        ])
        c2 = self.ders_ekle(d1["id"], "MAT101", "Matematik I", 5.0)
        self.bilesenleri_kaydet(c2["id"], [
            {"kind": "vize", "title": "Vize", "weight": 40, "score": 70},
            {"kind": "final", "title": "Final", "weight": 60, "score": 76},
        ])
        c3 = self.ders_ekle(d1["id"], "FIZ101", "Fizik I", 4.0)
        self.bilesenleri_kaydet(c3["id"], [
            {"kind": "lab", "title": "Lab", "weight": 20, "score": 85},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 62},
            {"kind": "final", "title": "Final", "weight": 50, "score": 68},
        ])

        d2 = self.donem_ekle(1, "Bahar", "2024-2025")
        c4 = self.ders_ekle(d2["id"], "BM102", "Algoritmalar ve Programlama II", 5.0)
        self.bilesenleri_kaydet(c4["id"], [
            {"kind": "quiz", "title": "Quiz 1", "weight": 15, "score": 90},
            {"kind": "vize", "title": "Vize", "weight": 35, "score": 84},
            {"kind": "final", "title": "Final", "weight": 50, "score": 92},
        ])
        c5 = self.ders_ekle(d2["id"], "MAT102", "Matematik II", 5.0)
        self.bilesenleri_kaydet(c5["id"], [
            {"kind": "vize", "title": "Vize", "weight": 40, "score": 58},
            {"kind": "final", "title": "Final", "weight": 60, "score": 64},
        ])
        c6 = self.ders_ekle(d2["id"], "BM104", "Ayrık Matematik", 4.0)
        self.bilesenleri_kaydet(c6["id"], [
            {"kind": "quiz", "title": "Quiz 1", "weight": 10, "score": 75},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 74},
            {"kind": "final", "title": "Final", "weight": 60, "score": 80},
        ])

        d3 = self.donem_ekle(2, "Güz", "2025-2026")
        c7 = self.ders_ekle(d3["id"], "BM201", "Veri Yapıları", 5.0)
        self.bilesenleri_kaydet(c7["id"], [
            {"kind": "quiz", "title": "Quiz 1", "weight": 10, "score": 80},
            {"kind": "quiz", "title": "Quiz 2", "weight": 10, "score": 70},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 65},
            {"kind": "final", "title": "Final", "weight": 50, "score": None},
        ])
        c8 = self.ders_ekle(d3["id"], "BM203", "Nesneye Yönelik Programlama", 4.0)
        self.bilesenleri_kaydet(c8["id"], [
            {"kind": "odev", "title": "Proje Ödevi", "weight": 20, "score": 90},
            {"kind": "vize", "title": "Vize", "weight": 30, "score": 74},
            {"kind": "final", "title": "Final", "weight": 50, "score": None},
        ])
        c9 = self.ders_ekle(d3["id"], "MAT201", "Lineer Cebir", 4.0)
        self.bilesenleri_kaydet(c9["id"], [
            {"kind": "vize", "title": "Vize", "weight": 40, "score": 52},
            {"kind": "final", "title": "Final", "weight": 60, "score": None},
        ])

        bugun = date.today()
        bugun_str = bugun.isoformat()
        yarin_str = (bugun + timedelta(days=1)).isoformat()
        self.gorev_ekle(bugun_str, "Veri Yapıları ağaçlar konusunu tekrar et", "Ders", "Yüksek", c7["id"])
        self.gorev_ekle(bugun_str, "NYP proje arayüz taslağını hazırla", "Ödev", "Orta", c8["id"])
        self.gorev_ekle(bugun_str, "Lineer Cebir matris soruları çöz", "Quiz", "Yüksek", c9["id"])
        g4 = self.gorev_ekle(bugun_str, "Gazi Öğrenci Bilgi Sistemi ders programını kontrol et", "Kişisel", "Düşük")
        self.gorev_durumu_degistir(g4["id"], True)
        self.gorev_ekle(yarin_str, "Veri Yapıları laboratuvar raporu teslimi", "Ödev", "Yüksek", c7["id"])


# ==============================================================================
# BÖLÜM 2 — ALİ: GAZİ NOT SİSTEMİ, ORTALAMALAR VE FİNAL HESAPLAYICI
# ==============================================================================

# (Harf, 4'lük Katsayı, Alt Puan, Üst Puan, Başarı Durumu)
GAZI_NOT_TABLOSU = [
    ("AA", 4.00, 90, 100, "Başarılı"),
    ("BA", 3.50, 80, 89, "Başarılı"),
    ("BB", 3.00, 70, 79, "Başarılı"),
    ("CB", 2.50, 65, 69, "Başarılı"),
    ("CC", 2.00, 60, 64, "Başarılı"),
    ("DC", 1.50, 55, 59, "Koşullu Geçer*"),
    ("DD", 1.00, 50, 54, "Koşullu Geçer*"),
    ("FD", 0.50, 41, 49, "Başarısız"),
    ("FF", 0.00, 0, 40, "Başarısız"),
]


def puandan_harf_notu(puan):
    """100 üzerinden puanı Gazi harf notu ve 4'lük katsayıya çevirir."""
    temiz = float(puan)
    if temiz < 0:
        temiz = 0.0
    if temiz > 100:
        temiz = 100.0
    temiz = round(temiz, 2)

    for harf, katsayi, alt, ust, durum in GAZI_NOT_TABLOSU:
        if temiz >= alt:
            return {
                "letter": harf,
                "point": katsayi,
                "min_score": alt,
                "max_score": ust,
                "status": durum,
            }
    return {"letter": "FF", "point": 0.0, "min_score": 0, "max_score": 40, "status": "Başarısız"}


def kosullu_gecti_mi(harf, ortalama):
    """DC ve DD notları için 2.00 ortalama şartını kontrol eder."""
    kod = harf.strip().upper()
    if kod in ("AA", "BA", "BB", "CB", "CC"):
        return True
    if kod in ("DC", "DD"):
        return float(ortalama) >= 2.00
    return False


def dersi_hesapla(ders):
    """Bir dersin ağırlıklı puanını, harf notunu ve bitip bitmediğini hesaplar."""
    kalemler = ders.get("components", [])
    toplam_agirlik = 0.0
    girilen_agirlik = 0.0
    toplanan_puan = 0.0
    hepsi_girildi = len(kalemler) > 0

    for k in kalemler:
        toplam_agirlik += k["weight"]
        if k["score"] is not None:
            girilen_agirlik += k["weight"]
            toplanan_puan += (k["score"] * k["weight"]) / 100.0
        else:
            hepsi_girildi = False

    tamamlandi = hepsi_girildi and abs(toplam_agirlik - 100.0) <= 0.01
    mevcut_ort = round((toplanan_puan / girilen_agirlik) * 100.0, 2) if girilen_agirlik > 0 else None

    if tamamlandi:
        final_puan = round(toplanan_puan, 2)
        bilgi = puandan_harf_notu(final_puan)
        harf = bilgi["letter"]
        katsayi = bilgi["point"]
        durum = bilgi["status"]
    else:
        final_puan = None
        harf = "-"
        katsayi = None
        durum = "Devam Ediyor"

    return {
        "course_id": ders["id"],
        "total_weight": round(toplam_agirlik, 2),
        "entered_weight": round(girilen_agirlik, 2),
        "earned_points": round(toplanan_puan, 2),
        "is_complete": tamamlandi,
        "current_average": mevcut_ort,
        "final_score": final_puan,
        "letter": harf,
        "point": katsayi,
        "status": durum,
    }


def ortalama_hesapla(dersler):
    """Verilen ders listesi için kredi ağırlıklı ortalama (4.00 üzerinden) hesaplar."""
    toplam_puan = 0.0
    toplam_kredi = 0.0
    tamamlanan = 0

    for ders in dersler:
        sonuc = dersi_hesapla(ders)
        if sonuc["is_complete"] and sonuc["point"] is not None and ders["credits"] > 0:
            toplam_puan += sonuc["point"] * ders["credits"]
            toplam_kredi += ders["credits"]
            tamamlanan += 1

    ort = round(toplam_puan / toplam_kredi, 2) if toplam_kredi > 0 else 0.0
    return {
        "gpa": ort,
        "total_credits": round(toplam_kredi, 2),
        "completed_courses": tamamlanan,
        "total_courses": len(dersler),
    }


def donem_ozetleri(donemler, tum_dersler):
    """Her dönem için DNO özet listesini döndürür."""
    ozetler = []
    for donem in donemler:
        donem_dersleri = [d for d in tum_dersler if d["term_id"] == donem["id"]]
        hesap = ortalama_hesapla(donem_dersleri)
        ozetler.append({
            "term": donem,
            "label": donem["label"],
            "gpa": hesap["gpa"],
            "total_credits": hesap["total_credits"],
            "completed_courses": hesap["completed_courses"],
            "total_courses": hesap["total_courses"],
        })
    return ozetler


def sene_sonu_ozetleri(donemler, tum_dersler):
    """Aynı sınıfın Güz ve Bahar dönemlerini birleştirerek Sene Sonu ortalaması üretir."""
    donem_sozlugu = {}
    gruplar = {}
    for donem in donemler:
        donem_sozlugu[donem["id"]] = donem
        anahtar = (donem["year_number"], donem["academic_year"])
        if anahtar not in gruplar:
            gruplar[anahtar] = []

    for ders in tum_dersler:
        donem = donem_sozlugu.get(ders["term_id"])
        if donem is not None:
            anahtar = (donem["year_number"], donem["academic_year"])
            gruplar[anahtar].append(ders)

    ozetler = []
    for (sinif, yil), ders_listesi in sorted(gruplar.items()):
        hesap = ortalama_hesapla(ders_listesi)
        ozetler.append({
            "year_number": sinif,
            "academic_year": yil,
            "label": f"{sinif}. Sınıf Sene Sonu ({yil})",
            "gpa": hesap["gpa"],
            "total_credits": hesap["total_credits"],
            "completed_courses": hesap["completed_courses"],
            "total_courses": hesap["total_courses"],
        })
    return ozetler


def gano_hesapla(tum_dersler):
    """Tüm tamamlanan dersler üzerinden GANO hesaplar."""
    return ortalama_hesapla(tum_dersler)


def _final_durumu_sinifla(gereken):
    if gereken <= 0:
        return "Garanti"
    if gereken <= 75:
        return "Ulaşılabilir"
    if gereken <= 100:
        return "Zorlayıcı"
    return "İmkânsız"


def final_hedefi_hesapla(bilesenler, ozel_hedef=None):
    """Vize ve quiz notlarına göre finalden kaç alınması gerektiğini hesaplar."""
    final_agirlik = 0.0
    toplanan = 0.0
    eksik_ara_agirlik = 0.0

    for k in bilesenler:
        if k["kind"] == "final":
            final_agirlik += k["weight"]
        else:
            if k["score"] is not None:
                toplanan += (k["score"] * k["weight"]) / 100.0
            else:
                eksik_ara_agirlik += k["weight"]

    if final_agirlik <= 0:
        return {
            "has_final": False,
            "final_weight": 0.0,
            "earned_points": round(toplanan, 2),
            "missing_non_final_weight": round(eksik_ara_agirlik, 2),
            "targets": [],
            "custom_result": None,
        }

    katsayi = final_agirlik / 100.0
    hedefler = []
    # DD'den AA'ya sirala (en dusuk gecme notundan en yuksege)
    gecer_notlar = [satir for satir in GAZI_NOT_TABLOSU if satir[0] in ("DD", "DC", "CC", "CB", "BB", "BA", "AA")]
    gecer_notlar.reverse()

    for harf, puan_katsayi, alt_puan, _ust, _durum in gecer_notlar:
        ham_gereken = (alt_puan - toplanan) / katsayi
        gereken = 0.0 if ham_gereken <= 0 else round(ham_gereken, 2)
        hedefler.append({
            "letter": harf,
            "point": puan_katsayi,
            "min_total": alt_puan,
            "required_final": gereken,
            "status": _final_durumu_sinifla(ham_gereken),
        })

    ozel_sonuc = None
    if ozel_hedef is not None:
        hedef_sayi = float(ozel_hedef)
        ham_ozel = (hedef_sayi - toplanan) / katsayi
        gereken_ozel = 0.0 if ham_ozel <= 0 else round(ham_ozel, 2)
        harf_bilgi = puandan_harf_notu(hedef_sayi)
        ozel_sonuc = {
            "target_score": round(hedef_sayi, 2),
            "letter": harf_bilgi["letter"],
            "required_final": gereken_ozel,
            "status": _final_durumu_sinifla(ham_ozel),
        }

    return {
        "has_final": True,
        "final_weight": round(final_agirlik, 2),
        "earned_points": round(toplanan, 2),
        "missing_non_final_weight": round(eksik_ara_agirlik, 2),
        "targets": hedefler,
        "custom_result": ozel_sonuc,
    }


# ==============================================================================
# BÖLÜM 3 — AZRA: TÜRKÇE SESLİ KOMUT MOTORU VE AYRIŞTIRICI
# ==============================================================================

BIRLER = {
    "sıfır": 0, "sifir": 0, "bir": 1, "tek": 1, "iki": 2, "çift": 2, "cift": 2,
    "üç": 3, "uc": 3, "dört": 4, "dort": 4, "beş": 5, "bes": 5,
    "altı": 6, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
}
ONLAR = {
    "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "kirk": 40,
    "elli": 50, "altmış": 60, "altmis": 60, "yetmiş": 70, "yetmis": 70,
    "seksen": 80, "doksan": 90,
}
SIRALAMA = {
    "birinci": 1, "ilk": 1, "1.": 1,
    "ikinci": 2, "2.": 2,
    "üçüncü": 3, "ucuncu": 3, "3.": 3,
    "dördüncü": 4, "dorduncu": 4, "4.": 4,
    "beşinci": 5, "besinci": 5, "5.": 5,
}
TUR_ESANLAM = {
    "quiz": "quiz", "kuiz": "quiz",
    "vize": "vize", "arasinav": "vize",
    "ödev": "odev", "odev": "odev", "proje": "odev",
    "lab": "lab", "laboratuvar": "lab",
    "final": "final",
}
TUR_ETIKET = {
    "quiz": "Quiz", "vize": "Vize", "odev": "Ödev", "lab": "Lab", "final": "Final",
}


def _sayi_mi(kelime):
    try:
        float(kelime.replace(",", "."))
        return True
    except ValueError:
        return False


def sayilari_rakama_cevir(metin):
    """'iki quiz otuz beş' gibi Türkçe sayı kelimelerini rakama çevirir."""
    temiz = tr_kucuk(metin).replace("%", " yüzde ").replace(":", " ").replace("=", " ")
    temiz = temiz.replace("kısa sınav", "quiz").replace("kisa sinav", "quiz")
    temiz = temiz.replace("ara sınav", "vize").replace("ara sinav", "vize")

    ham_kelimeler = temiz.split()
    kelimeler = []
    i = 0
    while i < len(ham_kelimeler):
        k = ham_kelimeler[i].strip(",;!?")
        if k in SIRALAMA:
            kelimeler.append(f"#{SIRALAMA[k]}")
            i += 1
        elif k in ("yüz", "yuz"):
            kelimeler.append("100")
            i += 1
        elif k in ONLAR:
            deger = ONLAR[k]
            if i + 1 < len(ham_kelimeler):
                sonraki = ham_kelimeler[i + 1].strip(",;!?")
                if sonraki in BIRLER:
                    deger += BIRLER[sonraki]
                    i += 2
                    kelimeler.append(str(deger))
                    continue
            kelimeler.append(str(deger))
            i += 1
        elif k in BIRLER:
            kelimeler.append(str(BIRLER[k]))
            i += 1
        else:
            kelimeler.append(k.rstrip("."))
            i += 1
    return kelimeler


def agirliklari_dengele(kalemler):
    """Belirtilmeyen ağırlıkları toplamı tam %100 olacak şekilde dağıtır."""
    if not kalemler:
        return kalemler

    final_var = any(k["kind"] == "final" for k in kalemler)
    if not final_var:
        kalemler.append({"kind": "final", "title": "Final", "weight": None})

    sabit_toplam = sum(k["weight"] for k in kalemler if k["weight"] is not None)
    boslar = [k for k in kalemler if k["weight"] is None]
    if not boslar:
        return kalemler

    kalan = max(0.0, 100.0 - sabit_toplam)
    varsayilan = {"final": 50.0, "vize": 30.0, "quiz": 10.0, "odev": 15.0, "lab": 15.0}
    paylar = [varsayilan.get(k["kind"], 10.0) for k in boslar]
    pay_toplam = sum(paylar)

    dagitilan = 0.0
    for idx, kalem in enumerate(boslar):
        if idx == len(boslar) - 1:
            kalem["weight"] = round(kalan - dagitilan, 2)
        else:
            oran = round((paylar[idx] / pay_toplam) * kalan, 2)
            if abs(oran - round(oran)) < 0.05:
                oran = float(round(oran))
            kalem["weight"] = oran
            dagitilan += oran
    return kalemler


def _gorev_komutu_coz(ham_metin, kelimeler):
    ekle_var = any(k in kelimeler for k in ("ekle", "hatırlat", "hatirlat", "planla", "yaz"))
    gun_veya_gorev = any(
        k.startswith("bugün") or k.startswith("bugun") or k.startswith("yarın") or k.startswith("yarin")
        or k in ("görev", "gorev", "ödevini", "odevini", "planlayıcıya", "planlayiciya")
        for k in kelimeler
    )
    if not (ekle_var and gun_veya_gorev):
        return None

    hedef_tarih = date.today()
    for k in kelimeler:
        if k.startswith("yarın") or k.startswith("yarin"):
            hedef_tarih = date.today() + timedelta(days=1)
            break

    silinecekler = {
        "bugün", "bugüne", "bugun", "bugune", "yarın", "yarına", "yarin", "yarina",
        "planlayıcıya", "planlayiciya", "listeye", "görev", "gorev", "olarak",
        "ekle", "hatırlat", "hatirlat", "planla", "yaz",
    }
    kalanlar = [k for k in kelimeler if k not in silinecekler and not k.startswith("#")]
    if not kalanlar:
        return None

    baslik = " ".join(kalanlar)
    baslik = baslik[0].upper() + baslik[1:]
    return {
        "intent": "add_task",
        "raw_text": ham_metin,
        "course_name": None,
        "components": [],
        "score_updates": [],
        "task_title": baslik,
        "task_date": hedef_tarih.isoformat(),
        "summary": f"{hedef_tarih.isoformat()} tarihine görev eklendi: {baslik}",
    }


def _ders_adini_ayir(ham_metin, kelimeler):
    for ek in ("dersinde", "dersinin", "dersine", "dersi", "derste"):
        if ek in kelimeler:
            konum = kelimeler.index(ek)
            if konum > 0:
                ders_kelimeleri = kelimeler[:konum]
                # Orijinal metinden yaklasik ders adini koru
                orijinal_parca = " ".join(ham_metin.split()[:konum]).strip(" ,.-")
                return (orijinal_parca or " ".join(ders_kelimeleri).title()), kelimeler[konum + 1:]

    ilk_tur = -1
    for i, k in enumerate(kelimeler):
        if k in TUR_ESANLAM:
            ilk_tur = i
            break

    if ilk_tur > 0:
        on_kisim = kelimeler[:ilk_tur]
        if not any(_sayi_mi(x) or x.startswith("#") for x in on_kisim):
            if on_kisim[0] not in ("bu", "kaç", "kac", "toplam"):
                orijinal_parca = " ".join(ham_metin.split()[:ilk_tur]).strip(" ,.-")
                return (orijinal_parca or " ".join(on_kisim).title()), kelimeler[ilk_tur:]

    return None, kelimeler


def _yapi_komutu_coz(ham_metin, kelimeler, ders_adi):
    gruplar = []
    i = 0
    while i < len(kelimeler):
        k = kelimeler[i]
        adet = 1
        if _sayi_mi(k) and i + 1 < len(kelimeler):
            sonraki = kelimeler[i + 1]
            if sonraki in ("tane", "adet") and i + 2 < len(kelimeler) and kelimeler[i + 2] in TUR_ESANLAM:
                adet = int(float(k))
                i += 2
                k = kelimeler[i]
            elif sonraki in TUR_ESANLAM:
                adet = int(float(k))
                i += 1
                k = kelimeler[i]

        if k in TUR_ESANLAM:
            tur = TUR_ESANLAM[k]
            yuzde = None
            if i + 2 < len(kelimeler) and kelimeler[i + 1] in ("yüzde", "yuzde") and _sayi_mi(kelimeler[i + 2]):
                yuzde = float(kelimeler[i + 2].replace(",", "."))
                i += 2
            adet = max(1, min(adet, 10))
            gruplar.append((adet, tur, yuzde))
        i += 1

    if not gruplar:
        return None

    kalemler = []
    tur_sayilari = {}
    for adet, tur, _y in gruplar:
        tur_sayilari[tur] = tur_sayilari.get(tur, 0) + adet

    sayac = {}
    for adet, tur, yuzde in gruplar:
        tek_agirlik = round(yuzde / adet, 2) if yuzde is not None else None
        for _ in range(adet):
            sayac[tur] = sayac.get(tur, 0) + 1
            etiket = TUR_ETIKET[tur]
            baslik = f"{etiket} {sayac[tur]}" if tur_sayilari[tur] > 1 else etiket
            kalemler.append({"kind": tur, "title": baslik, "weight": tek_agirlik})

    dengeli = agirliklari_dengele(kalemler)
    parcalar = []
    for c in dengeli:
        w = int(c["weight"]) if float(c["weight"]).is_integer() else c["weight"]
        parcalar.append(f"{c['title']} (%{w})")
    on_ek = f"{ders_adi}: " if ders_adi else ""
    return {
        "intent": "set_structure",
        "raw_text": ham_metin,
        "course_name": ders_adi,
        "components": dengeli,
        "score_updates": [],
        "task_title": None,
        "task_date": None,
        "summary": on_ek + ", ".join(parcalar),
    }


def _not_komutu_coz(ham_metin, kelimeler, ders_adi):
    guncellemeler = []
    i = 0
    while i < len(kelimeler):
        k = kelimeler[i]
        # "#1 quiz 80" kalibi
        if k.startswith("#") and i + 1 < len(kelimeler) and kelimeler[i + 1] in TUR_ESANLAM:
            sira = int(k[1:])
            tur = TUR_ESANLAM[kelimeler[i + 1]]
            j = i + 2
            while j < len(kelimeler) and kelimeler[j] in ("notu", "puanı", "puani"):
                j += 1
            if j < len(kelimeler) and _sayi_mi(kelimeler[j]):
                puan = float(kelimeler[j].replace(",", "."))
                if 0 <= puan <= 100:
                    guncellemeler.append({"kind": tur, "index": sira, "score": puan})
                i = j + 1
                continue

        if k in TUR_ESANLAM:
            tur = TUR_ESANLAM[k]
            j = i + 1
            sira = 1
            if j < len(kelimeler) and kelimeler[j].startswith("#"):
                sira = int(kelimeler[j][1:])
                j += 1
            elif (
                j + 1 < len(kelimeler)
                and _sayi_mi(kelimeler[j])
                and _sayi_mi(kelimeler[j + 1])
                and float(kelimeler[j].replace(",", ".")) <= 10
            ):
                sira = int(float(kelimeler[j].replace(",", ".")))
                j += 1

            while j < len(kelimeler) and kelimeler[j] in ("notu", "puanı", "puani"):
                j += 1

            if j < len(kelimeler) and _sayi_mi(kelimeler[j]):
                puan = float(kelimeler[j].replace(",", "."))
                if 0 <= puan <= 100:
                    guncellemeler.append({"kind": tur, "index": sira, "score": puan})
                i = j + 1
                continue
        i += 1

    if not guncellemeler:
        return None

    aciklama = ", ".join(f"{TUR_ETIKET[u['kind']]} {u['index']}: {u['score']}" for u in guncellemeler)
    on_ek = f"{ders_adi} - " if ders_adi else ""
    return {
        "intent": "set_scores",
        "raw_text": ham_metin,
        "course_name": ders_adi,
        "components": [],
        "score_updates": guncellemeler,
        "task_title": None,
        "task_date": None,
        "summary": f"{on_ek}Not güncellendi ({aciklama})",
    }


def komut_coz(ham_metin):
    """Kullanıcının söylediği veya yazdığı Türkçe komutu çözümler."""
    metin = (ham_metin or "").strip()
    if not metin:
        return {
            "intent": "unknown", "raw_text": "", "course_name": None,
            "components": [], "score_updates": [], "task_title": None,
            "task_date": None, "summary": "Boş komut algılandı.",
        }

    kelimeler = sayilari_rakama_cevir(metin)

    gorev = _gorev_komutu_coz(metin, kelimeler)
    if gorev is not None:
        return gorev

    ders_adi, govde = _ders_adini_ayir(metin, kelimeler)
    yapi_ipucu = any(k in ("var", "olacak", "yüzde", "yuzde", "tane", "adet") for k in govde)

    if yapi_ipucu:
        yapi = _yapi_komutu_coz(metin, govde, ders_adi)
        if yapi is not None:
            return yapi

    not_sonucu = _not_komutu_coz(metin, govde, ders_adi)
    if not_sonucu is not None:
        return not_sonucu

    yapi = _yapi_komutu_coz(metin, govde, ders_adi)
    if yapi is not None:
        return yapi

    return {
        "intent": "unknown",
        "raw_text": metin,
        "course_name": ders_adi,
        "components": [],
        "score_updates": [],
        "task_title": None,
        "task_date": None,
        "summary": "Komut anlaşılamadı. Örnek: '2 quiz 1 vize 1 final var' veya 'vize 70 quiz 1 85'.",
    }


class SesDinleyici:
    """Arka planda mikrofondan Türkçe ses kaydı alıp metne çeviren sınıf."""

    def mikrofon_hazir_mi(self):
        if sr is None:
            return False, "SpeechRecognition paketi yüklü değil."
        if sd is None:
            return False, "sounddevice ses sürücüsü bulunamadı (metin girişini kullanabilirsiniz)."
        try:
            cihazlar = sd.query_devices()
            if not any(c.get("max_input_channels", 0) > 0 for c in cihazlar):
                return False, "Aktif mikrofon cihazı algılanmadı."
        except Exception:
            return False, "Mikrofon cihazları sorgulanamadı."
        return True, "Mikrofon hazır."

    def tek_sefer_dinle(self, sure_sn=5.0, ornek_hizi=16000):
        if sr is None:
            raise RuntimeError("SpeechRecognition kütüphanesi yüklü değil.")

        taniyici = sr.Recognizer()
        if sd is not None:
            parcalar = []

            def _kayit(indata, frames, time_info, status):
                parcalar.append(bytes(indata))

            try:
                with sd.RawInputStream(
                    samplerate=ornek_hizi, channels=1, dtype="int16", blocksize=1024, callback=_kayit
                ):
                    sd.sleep(int(sure_sn * 1000))
            except Exception as hata:
                raise RuntimeError(f"Mikrofon kaydı başlatılamadı: {hata}") from hata

            ham_ses = b"".join(parcalar)[: int(sure_sn * ornek_hizi) * 2]
            if not ham_ses:
                raise RuntimeError("Mikrofondan ses verisi alınamadı.")

            bellek = io.BytesIO()
            with wave.open(bellek, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(ornek_hizi)
                wf.writeframes(ham_ses)

            with sr.AudioFile(io.BytesIO(bellek.getvalue())) as kaynak:
                ses = taniyici.record(kaynak)
        else:
            try:
                with sr.Microphone() as kaynak:
                    taniyici.adjust_for_ambient_noise(kaynak, duration=0.4)
                    ses = taniyici.listen(kaynak, timeout=sure_sn, phrase_time_limit=sure_sn)
            except Exception as hata:
                raise RuntimeError(f"Mikrofon erişimi başarısız: {hata}") from hata

        try:
            return taniyici.recognize_google(ses, language="tr-TR").strip()
        except sr.UnknownValueError as hata:
            raise RuntimeError("Ses anlaşılamadı, lütfen daha net tekrar edin.") from hata
        except sr.RequestError as hata:
            raise RuntimeError("Ses tanıma servisine bağlanılamadı (internet bağlantısını kontrol edin).") from hata

    def arka_planda_dinle(self, basarili_cb, hata_cb, durum_cb=None, sure_sn=5.0):
        def _is():
            try:
                if durum_cb:
                    durum_cb(f"Dinleniyor ({int(sure_sn)} sn)... Konuşabilirsiniz.")
                metin = self.tek_sefer_dinle(sure_sn=sure_sn)
                basarili_cb(metin)
            except Exception as hata:
                hata_cb(str(hata))

        t = threading.Thread(target=_is, daemon=True)
        t.start()


# ==============================================================================
# BÖLÜM 4 — YAĞMUR: GÜNLÜK PLANLAYICI EKRANI
# ==============================================================================

TURKCE_AYLAR = (
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)
TURKCE_GUNLER = (
    "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar",
)


def tarihi_yaz(gun):
    """Tarihi '6 Aralık 2026, Pazar' formatında metne çevirir."""
    return f"{gun.day} {TURKCE_AYLAR[gun.month]} {gun.year}, {TURKCE_GUNLER[gun.weekday()]}"


def gunluk_gorevleri_filtrele(db, gun, filtre="Tümü"):
    """Belirli günün görevlerini filtreye göre döndürür."""
    tarih_metni = gun.isoformat() if isinstance(gun, date) else str(gun)
    gorevler = db.gorevleri_getir(tarih_metni)
    if filtre == "Bekleyen":
        return [g for g in gorevler if not g["is_done"]]
    if filtre == "Tamamlanan":
        return [g for g in gorevler if g["is_done"]]
    return gorevler


def gunluk_ilerleme(db, gun):
    """Günün tamamlanan/toplam görev sayısını ve oranını döndürür."""
    tarih_metni = gun.isoformat() if isinstance(gun, date) else str(gun)
    gorevler = db.gorevleri_getir(tarih_metni)
    toplam = len(gorevler)
    biten = sum(1 for g in gorevler if g["is_done"])
    oran = (biten / toplam) if toplam > 0 else 0.0
    return {"completed": biten, "total": toplam, "ratio": round(oran, 3)}


class PlanlayiciEkrani(_BASE_FRAME):
    """Günlük yapılacaklar listesi ve ilerleme ekranı."""

    def __init__(self, master, db, tema, degisim_cb=None):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.tema = tema
        self.degisim_cb = degisim_cb
        self.aktif_gun = date.today()
        self.aktif_filtre = "Tümü"
        self._ekrani_kur()
        self.yenile()

    def _yazi(self, boyut, kalin=False):
        return ctk.CTkFont(
            family=self.tema["FONT_FAMILY"],
            size=boyut,
            weight="bold" if kalin else "normal",
        )

    def _ekrani_kur(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Üst başlık ve gün değiştirme butonları
        ust = ctk.CTkFrame(self, fg_color="transparent")
        ust.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ust.grid_columnconfigure(0, weight=1)

        baslik_kutusu = ctk.CTkFrame(ust, fg_color="transparent")
        baslik_kutusu.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            baslik_kutusu, text="Günlük Planlayıcı",
            font=self._yazi(22, True), text_color=self.tema["TEXT_PRIMARY"],
        ).pack(anchor="w")
        self.tarih_etiketi = ctk.CTkLabel(
            baslik_kutusu, text=tarihi_yaz(self.aktif_gun),
            font=self._yazi(13), text_color=self.tema["TEXT_SECONDARY"],
        )
        self.tarih_etiketi.pack(anchor="w", pady=(2, 0))

        butonlar = ctk.CTkFrame(ust, fg_color="transparent")
        butonlar.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            butonlar, text="◀", width=36, height=34,
            fg_color=self.tema["BG_CARD"], hover_color=self.tema["BG_CARD_ALT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            command=lambda: self._gun_kaydir(-1),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            butonlar, text="Bugün", width=76, height=34,
            fg_color=self.tema["ACCENT"], hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(13, True), command=self._bugune_git,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            butonlar, text="▶", width=36, height=34,
            fg_color=self.tema["BG_CARD"], hover_color=self.tema["BG_CARD_ALT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            command=lambda: self._gun_kaydir(1),
        ).pack(side="left")

        # İlerleme kartı
        ilerleme_karti = ctk.CTkFrame(
            self, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        ilerleme_karti.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        ilerleme_karti.grid_columnconfigure(0, weight=1)

        ust_satir = ctk.CTkFrame(ilerleme_karti, fg_color="transparent")
        ust_satir.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        ust_satir.grid_columnconfigure(0, weight=1)

        self.ilerleme_etiketi = ctk.CTkLabel(
            ust_satir, text="0 / 0 görev tamamlandı",
            font=self._yazi(13, True), text_color=self.tema["TEXT_PRIMARY"],
        )
        self.ilerleme_etiketi.grid(row=0, column=0, sticky="w")

        self.filtre_secici = ctk.CTkSegmentedButton(
            ust_satir, values=["Tümü", "Bekleyen", "Tamamlanan"],
            command=self._filtre_degisti,
            selected_color=self.tema["ACCENT"], selected_hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(12),
        )
        self.filtre_secici.set("Tümü")
        self.filtre_secici.grid(row=0, column=1, sticky="e")

        self.ilerleme_cubugu = ctk.CTkProgressBar(
            ilerleme_karti, height=8, progress_color=self.tema["ACCENT"],
        )
        self.ilerleme_cubugu.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.ilerleme_cubugu.set(0)

        # Hızlı görev ekleme alanı
        ekle_karti = ctk.CTkFrame(
            self, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        ekle_karti.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        ekle_karti.grid_columnconfigure(0, weight=1)

        self.gorev_kutusu = ctk.CTkEntry(
            ekle_karti,
            placeholder_text="Yeni görev ekle (örn. Veri Yapıları quiz tekrarı)...",
            height=38, fg_color=self.tema["BG_INPUT"], border_color=self.tema["BORDER"],
            font=self._yazi(13),
        )
        self.gorev_kutusu.grid(row=0, column=0, sticky="ew", padx=(14, 8), pady=12)
        self.gorev_kutusu.bind("<Return>", lambda _e: self._gorev_ekle())

        self.kategori_secici = ctk.CTkOptionMenu(
            ekle_karti, values=["Ders", "Sınav", "Quiz", "Ödev", "Kişisel"],
            width=105, height=38, fg_color=self.tema["BG_CARD_ALT"],
            button_color=self.tema["ACCENT"], text_color=self.tema["TEXT_PRIMARY"],
            font=self._yazi(12),
        )
        self.kategori_secici.set("Ders")
        self.kategori_secici.grid(row=0, column=1, padx=4, pady=12)

        self.oncelik_secici = ctk.CTkOptionMenu(
            ekle_karti, values=["Düşük", "Orta", "Yüksek"],
            width=96, height=38, fg_color=self.tema["BG_CARD_ALT"],
            button_color=self.tema["ACCENT"], text_color=self.tema["TEXT_PRIMARY"],
            font=self._yazi(12),
        )
        self.oncelik_secici.set("Orta")
        self.oncelik_secici.grid(row=0, column=2, padx=4, pady=12)

        ctk.CTkButton(
            ekle_karti, text="+ Ekle", width=84, height=38,
            fg_color=self.tema["ACCENT"], hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(13, True), command=self._gorev_ekle,
        ).grid(row=0, column=3, padx=(4, 14), pady=12)

        # Kaydırılabilir görev listesi
        self.liste_alani = ctk.CTkScrollableFrame(
            self, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        self.liste_alani.grid(row=3, column=0, sticky="nsew")
        self.liste_alani.grid_columnconfigure(0, weight=1)

    def _gun_kaydir(self, fark):
        self.aktif_gun = self.aktif_gun + timedelta(days=fark)
        self.yenile()

    def _bugune_git(self):
        self.aktif_gun = date.today()
        self.yenile()

    def _filtre_degisti(self, deger):
        self.aktif_filtre = deger
        self.yenile()

    def _gorev_ekle(self):
        baslik = self.gorev_kutusu.get().strip()
        if not baslik:
            return
        self.db.gorev_ekle(
            self.aktif_gun.isoformat(),
            baslik,
            self.kategori_secici.get(),
            self.oncelik_secici.get(),
        )
        self.gorev_kutusu.delete(0, "end")
        self.yenile()
        if self.degisim_cb:
            self.degisim_cb()

    def _gorev_isaretle(self, gorev_id, degisken):
        self.db.gorev_durumu_degistir(gorev_id, degisken.get())
        self.yenile()
        if self.degisim_cb:
            self.degisim_cb()

    def _gorev_sil(self, gorev_id):
        self.db.gorev_sil(gorev_id)
        self.yenile()
        if self.degisim_cb:
            self.degisim_cb()

    def yenile(self):
        self.tarih_etiketi.configure(text=tarihi_yaz(self.aktif_gun))
        ilerleme = gunluk_ilerleme(self.db, self.aktif_gun)
        self.ilerleme_etiketi.configure(text=f"{ilerleme['completed']} / {ilerleme['total']} görev tamamlandı")
        self.ilerleme_cubugu.set(ilerleme["ratio"])

        for w in self.liste_alani.winfo_children():
            w.destroy()

        gorevler = gunluk_gorevleri_filtrele(self.db, self.aktif_gun, self.aktif_filtre)
        if not gorevler:
            ctk.CTkLabel(
                self.liste_alani,
                text="Bu tarih ve filtre için kayıtlı görev bulunmuyor.",
                font=self._yazi(13), text_color=self.tema["TEXT_MUTED"],
            ).grid(row=0, column=0, pady=36)
            return

        for idx, g in enumerate(gorevler):
            satir = ctk.CTkFrame(self.liste_alani, fg_color=self.tema["BG_CARD_ALT"], corner_radius=10)
            satir.grid(row=idx, column=0, sticky="ew", padx=10, pady=5)
            satir.grid_columnconfigure(1, weight=1)

            var = ctk.BooleanVar(value=g["is_done"])
            ctk.CTkCheckBox(
                satir, text="", width=24, variable=var,
                checkbox_width=20, checkbox_height=20, fg_color=self.tema["ACCENT"],
                command=lambda gid=g["id"], v=var: self._gorev_isaretle(gid, v),
            ).grid(row=0, column=0, padx=(12, 6), pady=10)

            yazi_rengi = self.tema["TEXT_MUTED"] if g["is_done"] else self.tema["TEXT_PRIMARY"]
            ctk.CTkLabel(
                satir, text=g["title"], font=self._yazi(13), text_color=yazi_rengi, anchor="w",
            ).grid(row=0, column=1, sticky="ew", padx=4)

            ctk.CTkLabel(
                satir, text=g["category"], font=self._yazi(11),
                fg_color=self.tema["ACCENT_SOFT"], text_color=self.tema["TEXT_PRIMARY"],
                corner_radius=6, padx=8, pady=2,
            ).grid(row=0, column=2, padx=6)

            if g["priority"] == "Yüksek":
                renk, arka = self.tema["DANGER"], self.tema["DANGER_BG"]
            elif g["priority"] == "Düşük":
                renk, arka = self.tema["SUCCESS"], self.tema["SUCCESS_BG"]
            else:
                renk, arka = self.tema["WARNING"], self.tema["WARNING_BG"]

            ctk.CTkLabel(
                satir, text=g["priority"], font=self._yazi(11, True),
                fg_color=arka, text_color=renk, corner_radius=6, padx=8, pady=2,
            ).grid(row=0, column=3, padx=6)

            ctk.CTkButton(
                satir, text="Sil", width=46, height=28,
                fg_color="transparent", hover_color=self.tema["DANGER_BG"],
                text_color=self.tema["DANGER"], font=self._yazi(12),
                command=lambda gid=g["id"]: self._gorev_sil(gid),
            ).grid(row=0, column=4, padx=(4, 10))


# ==============================================================================
# BÖLÜM 5 — SELEN: DERSLER, NOT GİRİŞİ, SESLİ KOMUT VE FİNAL HEDEF EKRANI
# ==============================================================================

TUR_SECENEKLERI = {"quiz": "Quiz", "vize": "Vize", "odev": "Ödev", "lab": "Lab", "final": "Final"}
ETIKETTEN_TUR = {v: k for k, v in TUR_SECENEKLERI.items()}


class DerslerEkrani(_BASE_FRAME):
    """Dönem/ders yönetimi, sesli komut girişi ve final hedef hesaplama ekranı."""

    def __init__(self, master, db, ses_dinleyici, tema, degisim_cb=None):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.ses = ses_dinleyici
        self.tema = tema
        self.degisim_cb = degisim_cb

        self.donemler = []
        self.secili_donem_id = None
        self.secili_ders_id = None
        self.satirlar = []
        self._dinleniyor = False

        self._ekrani_kur()
        self.yenile()

    def _yazi(self, boyut, kalin=False):
        return ctk.CTkFont(
            family=self.tema["FONT_FAMILY"],
            size=boyut,
            weight="bold" if kalin else "normal",
        )

    def _ekrani_kur(self):
        self.grid_columnconfigure(0, weight=0, minsize=310)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- Sol Panel: Dönem ve Ders Listesi ----
        sol = ctk.CTkFrame(
            self, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        sol.grid_columnconfigure(0, weight=1)
        sol.grid_rowconfigure(2, weight=1)

        ust = ctk.CTkFrame(sol, fg_color="transparent")
        ust.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        ust.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            ust, text="Dönem & Dersler",
            font=self._yazi(16, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            ust, text="+ Dönem", width=74, height=28,
            fg_color=self.tema["BG_CARD_ALT"], hover_color=self.tema["ACCENT_SOFT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            font=self._yazi(12), command=self._donem_ekle_penceresi,
        ).grid(row=0, column=1, sticky="e")

        self.mufredat_etiketi = ctk.CTkLabel(
            ust, text="Müfredat: Özelleştirilmiş",
            font=self._yazi(11), text_color=self.tema["ACCENT"],
        )
        self.mufredat_etiketi.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 0))

        self.donem_secici = ctk.CTkOptionMenu(
            sol, values=["Dönem yok"], command=self._donem_secildi,
            fg_color=self.tema["BG_CARD_ALT"], button_color=self.tema["ACCENT"],
            text_color=self.tema["TEXT_PRIMARY"], font=self._yazi(12, True),
        )
        self.donem_secici.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.ders_listesi_kutusu = ctk.CTkScrollableFrame(sol, fg_color="transparent")
        self.ders_listesi_kutusu.grid(row=2, column=0, sticky="nsew", padx=6, pady=(0, 6))
        self.ders_listesi_kutusu.grid_columnconfigure(0, weight=1)

        alt_butonlar = ctk.CTkFrame(sol, fg_color="transparent")
        alt_butonlar.grid(row=3, column=0, sticky="ew", padx=12, pady=(4, 12))
        alt_butonlar.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            alt_butonlar, text="+ Ekle", height=34,
            fg_color=self.tema["ACCENT"], hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(12, True), command=self._ders_ekle_penceresi,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 3))

        ctk.CTkButton(
            alt_butonlar, text="Düzenle", height=34,
            fg_color=self.tema["BG_CARD_ALT"], hover_color=self.tema["ACCENT_SOFT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            font=self._yazi(12), command=self._ders_duzenle_penceresi,
        ).grid(row=0, column=1, sticky="ew", padx=3)

        ctk.CTkButton(
            alt_butonlar, text="Sil", height=34,
            fg_color="transparent", hover_color=self.tema["DANGER_BG"],
            border_width=1, border_color=self.tema["DANGER"],
            text_color=self.tema["DANGER"], font=self._yazi(12),
            command=self._secili_dersi_sil,
        ).grid(row=0, column=2, sticky="ew", padx=(3, 0))

        # ---- Sağ Panel: Ders Detayı, Sesli Komut ve Final Hesabı ----
        sag = ctk.CTkScrollableFrame(self, fg_color="transparent")
        sag.grid(row=0, column=1, sticky="nsew")
        sag.grid_columnconfigure(0, weight=1)

        baslik_karti = ctk.CTkFrame(
            sag, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        baslik_karti.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        baslik_karti.grid_columnconfigure(0, weight=1)

        self.ders_baslik_lbl = ctk.CTkLabel(
            baslik_karti, text="Ders Seçin",
            font=self._yazi(20, True), text_color=self.tema["TEXT_PRIMARY"],
        )
        self.ders_baslik_lbl.grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))

        self.ders_bilgi_lbl = ctk.CTkLabel(
            baslik_karti, text="",
            font=self._yazi(13), text_color=self.tema["TEXT_SECONDARY"],
        )
        self.ders_bilgi_lbl.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))

        self.ders_rozet_lbl = ctk.CTkLabel(
            baslik_karti, text="-", font=self._yazi(14, True),
            fg_color=self.tema["ACCENT_SOFT"], text_color=self.tema["TEXT_PRIMARY"],
            corner_radius=8, padx=12, pady=6,
        )
        self.ders_rozet_lbl.grid(row=0, column=1, rowspan=2, padx=16, pady=12)

        # Sesli komut ve hızlı giriş kartı
        ses_karti = ctk.CTkFrame(
            sag, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        ses_karti.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ses_karti.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            ses_karti, text="Sesli Komut / Hızlı Sınav & Not Girişi",
            font=self._yazi(14, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 6))

        self.ses_buton = ctk.CTkButton(
            ses_karti, text="Sesle Söyle (5 sn)", width=145, height=36,
            fg_color=self.tema["ACCENT"], hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(12, True), command=self._ses_dinlemeyi_baslat,
        )
        self.ses_buton.grid(row=1, column=0, padx=(16, 8), pady=(0, 6))

        self.komut_kutusu = ctk.CTkEntry(
            ses_karti,
            placeholder_text="Örn: 2 quiz 1 vize 1 final var  |  vize 70 quiz 1 85  |  bugüne fizik ödevini ekle",
            height=36, fg_color=self.tema["BG_INPUT"], border_color=self.tema["BORDER"],
            font=self._yazi(12),
        )
        self.komut_kutusu.grid(row=1, column=1, sticky="ew", padx=4, pady=(0, 6))
        self.komut_kutusu.bind("<Return>", lambda _e: self._komutu_uygula(self.komut_kutusu.get()))

        ctk.CTkButton(
            ses_karti, text="Uygula", width=84, height=36,
            fg_color=self.tema["BG_CARD_ALT"], hover_color=self.tema["ACCENT_SOFT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            font=self._yazi(12, True), command=lambda: self._komutu_uygula(self.komut_kutusu.get()),
        ).grid(row=1, column=2, padx=(4, 16), pady=(0, 6))

        self.ses_durum_lbl = ctk.CTkLabel(
            ses_karti,
            text="İpucu: Mikrofona konuşarak veya yazarak quiz/sınav sayısını ve notları hızla girebilirsiniz.",
            font=self._yazi(11), text_color=self.tema["TEXT_SECONDARY"], anchor="w",
        )
        self.ses_durum_lbl.grid(row=2, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 10))

        # Sınav/quiz kalemleri editörü
        kalem_karti = ctk.CTkFrame(
            sag, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        kalem_karti.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        kalem_karti.grid_columnconfigure(0, weight=1)

        kalem_ust = ctk.CTkFrame(kalem_karti, fg_color="transparent")
        kalem_ust.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        kalem_ust.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            kalem_ust, text="Sınav, Quiz ve Ödev Kalemleri",
            font=self._yazi(14, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        self.agirlik_durum_lbl = ctk.CTkLabel(
            kalem_ust, text="Toplam Ağırlık: %0",
            font=self._yazi(12, True), text_color=self.tema["TEXT_SECONDARY"],
        )
        self.agirlik_durum_lbl.grid(row=0, column=1, sticky="e")

        baslik_satiri = ctk.CTkFrame(kalem_karti, fg_color="transparent")
        baslik_satiri.grid(row=1, column=0, sticky="ew", padx=16, pady=2)
        baslik_satiri.grid_columnconfigure(1, weight=1)
        for idx, (metin, genislik) in enumerate([("Tür", 95), ("Ad", 160), ("Ağırlık (%)", 90), ("Puan (0-100)", 100), ("", 32)]):
            ctk.CTkLabel(
                baslik_satiri, text=metin, width=genislik if idx != 1 else 0,
                font=self._yazi(11, True), text_color=self.tema["TEXT_MUTED"], anchor="w",
            ).grid(row=0, column=idx, sticky="w" if idx != 1 else "ew", padx=4)

        self.kalem_satirlari_alani = ctk.CTkFrame(kalem_karti, fg_color="transparent")
        self.kalem_satirlari_alani.grid(row=2, column=0, sticky="ew", padx=16, pady=4)
        self.kalem_satirlari_alani.grid_columnconfigure(0, weight=1)

        kalem_butonlari = ctk.CTkFrame(kalem_karti, fg_color="transparent")
        kalem_butonlari.grid(row=3, column=0, sticky="ew", padx=16, pady=(6, 12))

        ctk.CTkButton(
            kalem_butonlari, text="+ Kalem Ekle", width=110, height=32,
            fg_color=self.tema["BG_CARD_ALT"], hover_color=self.tema["ACCENT_SOFT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            font=self._yazi(12), command=self._bos_satir_ekle,
        ).pack(side="left")

        ctk.CTkButton(
            kalem_butonlari, text="Notları Kaydet ve Hesapla", width=185, height=32,
            fg_color=self.tema["ACCENT"], hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(12, True), command=self._kalemleri_kaydet,
        ).pack(side="right")

        # Final hedef hesaplayıcı kartı
        hedef_karti = ctk.CTkFrame(
            sag, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        hedef_karti.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        hedef_karti.grid_columnconfigure(0, weight=1)

        hedef_ust = ctk.CTkFrame(hedef_karti, fg_color="transparent")
        hedef_ust.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        hedef_ust.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hedef_ust, text="Final Hedef Not Hesaplayıcı (Gazi Üniversitesi)",
            font=self._yazi(14, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        ozel_kutu = ctk.CTkFrame(hedef_ust, fg_color="transparent")
        ozel_kutu.grid(row=0, column=1, sticky="e")
        ctk.CTkLabel(
            ozel_kutu, text="Hedef Puan:", font=self._yazi(12), text_color=self.tema["TEXT_SECONDARY"],
        ).pack(side="left", padx=(0, 6))

        self.ozel_hedef_kutusu = ctk.CTkEntry(
            ozel_kutu, placeholder_text="ör. 75", width=68, height=28,
            fg_color=self.tema["BG_INPUT"], border_color=self.tema["BORDER"], font=self._yazi(12),
        )
        self.ozel_hedef_kutusu.pack(side="left")
        self.ozel_hedef_kutusu.bind("<KeyRelease>", lambda _e: self._final_hedeflerini_ciz())

        self.hedef_ozet_lbl = ctk.CTkLabel(
            hedef_karti, text="", font=self._yazi(12), text_color=self.tema["TEXT_SECONDARY"], anchor="w",
        )
        self.hedef_ozet_lbl.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 6))

        self.hedef_izgara = ctk.CTkFrame(hedef_karti, fg_color="transparent")
        self.hedef_izgara.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

    def yenile(self):
        aktif_kod = self.db.ayar_al("active_curriculum", "custom") or "custom"
        aktif_ad = MUFREDATLAR.get(aktif_kod, {}).get("name", "Özelleştirilmiş")
        self.mufredat_etiketi.configure(text=f"Müfredat: {aktif_ad}")

        self.donemler = self.db.donemleri_getir()
        if not self.donemler:
            self.donem_secici.configure(values=["Dönem yok"])
            self.donem_secici.set("Dönem yok")
            self.secili_donem_id = None
            self.secili_ders_id = None
            self._ders_listesini_ciz([])
            self._secili_dersi_ciz(None)
            return

        etiketler = [d["label"] for d in self.donemler]
        self.donem_secici.configure(values=etiketler)

        if self.secili_donem_id is None or not any(d["id"] == self.secili_donem_id for d in self.donemler):
            self.secili_donem_id = self.donemler[0]["id"]

        aktif_donem = next(d for d in self.donemler if d["id"] == self.secili_donem_id)
        self.donem_secici.set(aktif_donem["label"])

        dersler = self.db.dersleri_getir(self.secili_donem_id)
        self._ders_listesini_ciz(dersler)

        if dersler and (self.secili_ders_id is None or not any(d["id"] == self.secili_ders_id for d in dersler)):
            self.secili_ders_id = dersler[0]["id"]
        elif not dersler:
            self.secili_ders_id = None

        secili = self.db.ders_getir(self.secili_ders_id) if self.secili_ders_id else None
        self._secili_dersi_ciz(secili)

    def _donem_secildi(self, etiket):
        for d in self.donemler:
            if d["label"] == etiket:
                self.secili_donem_id = d["id"]
                self.secili_ders_id = None
                break
        self.yenile()

    def _ders_sec(self, ders_id):
        self.secili_ders_id = ders_id
        self.yenile()

    def _ders_listesini_ciz(self, dersler):
        for w in self.ders_listesi_kutusu.winfo_children():
            w.destroy()

        if not dersler:
            ctk.CTkLabel(
                self.ders_listesi_kutusu, text="Bu dönemde henüz ders yok.",
                font=self._yazi(12), text_color=self.tema["TEXT_MUTED"],
            ).grid(row=0, column=0, pady=24)
            return

        for idx, ders in enumerate(dersler):
            aktif_mi = ders["id"] == self.secili_ders_id
            hesap = dersi_hesapla(ders)
            arka = self.tema["ACCENT_SOFT"] if aktif_mi else self.tema["BG_CARD_ALT"]
            kenar = self.tema["ACCENT"] if aktif_mi else self.tema["BORDER"]

            kart = ctk.CTkFrame(
                self.ders_listesi_kutusu, fg_color=arka,
                border_width=1, border_color=kenar, corner_radius=10,
            )
            kart.grid(row=idx, column=0, sticky="ew", pady=4, padx=4)
            kart.grid_columnconfigure(0, weight=1)

            if hesap["is_complete"]:
                durum = hesap["letter"]
            elif hesap["entered_weight"] > 0:
                durum = f"%{int(hesap['entered_weight'])}"
            else:
                durum = "Yeni"

            ctk.CTkButton(
                kart,
                text=f"{ders['code']} · {ders['name']}\n{ders['credits']:g} Kredi   |   Durum: {durum}",
                anchor="w", fg_color="transparent", hover_color=self.tema["ACCENT_SOFT"],
                text_color=self.tema["TEXT_PRIMARY"], font=self._yazi(12, aktif_mi),
                command=lambda did=ders["id"]: self._ders_sec(did),
            ).grid(row=0, column=0, sticky="ew", padx=4, pady=4)

    def _secili_dersi_ciz(self, ders):
        for w in self.kalem_satirlari_alani.winfo_children():
            w.destroy()
        self.satirlar.clear()

        if ders is None:
            self.ders_baslik_lbl.configure(text="Ders Seçin veya Ekleyin")
            self.ders_bilgi_lbl.configure(text="Sol panelden bir ders seçerek sınav ve final hedeflerini yönetin.")
            self.ders_rozet_lbl.configure(text="-")
            self.agirlik_durum_lbl.configure(text="Toplam Ağırlık: %0")
            self._final_hedeflerini_ciz()
            return

        hesap = dersi_hesapla(ders)
        self.ders_baslik_lbl.configure(text=f"{ders['code']} — {ders['name']}")
        ort_yazi = f"Mevcut Ağırlıklı Ort: {hesap['current_average']}" if hesap["current_average"] is not None else "Henüz not girilmedi"
        self.ders_bilgi_lbl.configure(text=f"Kredi: {ders['credits']:g} AKTS   ·   {ort_yazi}")

        if hesap["is_complete"]:
            self.ders_rozet_lbl.configure(text=f"{hesap['letter']} ({hesap['final_score']})")
        else:
            self.ders_rozet_lbl.configure(text=f"Toplanan: {hesap['earned_points']} puan")

        for k in ders["components"]:
            self._satir_ekle(k["kind"], k["title"], k["weight"], k["score"])

        self._agirlik_gostergesini_guncelle()
        self._final_hedeflerini_ciz()

    def _satir_ekle(self, tur="quiz", baslik="Quiz", agirlik=10.0, puan=None):
        idx = len(self.satirlar)
        satir = ctk.CTkFrame(self.kalem_satirlari_alani, fg_color="transparent")
        satir.grid(row=idx, column=0, sticky="ew", pady=3)
        satir.grid_columnconfigure(1, weight=1)

        tur_secici = ctk.CTkOptionMenu(
            satir, values=list(TUR_SECENEKLERI.values()), width=95, height=30,
            fg_color=self.tema["BG_CARD_ALT"], button_color=self.tema["ACCENT"],
            text_color=self.tema["TEXT_PRIMARY"], font=self._yazi(12),
        )
        tur_secici.set(TUR_SECENEKLERI.get(tur, "Quiz"))
        tur_secici.grid(row=0, column=0, padx=4)

        ad_kutusu = ctk.CTkEntry(
            satir, height=30, fg_color=self.tema["BG_INPUT"], border_color=self.tema["BORDER"], font=self._yazi(12),
        )
        ad_kutusu.insert(0, baslik)
        ad_kutusu.grid(row=0, column=1, sticky="ew", padx=4)

        agirlik_kutusu = ctk.CTkEntry(
            satir, width=90, height=30, fg_color=self.tema["BG_INPUT"], border_color=self.tema["BORDER"], font=self._yazi(12),
        )
        agirlik_kutusu.insert(0, f"{agirlik:g}")
        agirlik_kutusu.grid(row=0, column=2, padx=4)
        agirlik_kutusu.bind("<KeyRelease>", lambda _e: self._agirlik_gostergesini_guncelle())

        puan_kutusu = ctk.CTkEntry(
            satir, width=100, height=30, placeholder_text="Girilmedi",
            fg_color=self.tema["BG_INPUT"], border_color=self.tema["BORDER"], font=self._yazi(12),
        )
        if puan is not None:
            puan_kutusu.insert(0, f"{puan:g}")
        puan_kutusu.grid(row=0, column=3, padx=4)

        veri = {
            "frame": satir,
            "kind_menu": tur_secici,
            "title_entry": ad_kutusu,
            "weight_entry": agirlik_kutusu,
            "score_entry": puan_kutusu,
        }
        ctk.CTkButton(
            satir, text="×", width=32, height=30,
            fg_color="transparent", hover_color=self.tema["DANGER_BG"],
            text_color=self.tema["DANGER"], font=self._yazi(15, True),
            command=lambda d=veri: self._satir_sil(d),
        ).grid(row=0, column=4, padx=4)
        self.satirlar.append(veri)

    def _bos_satir_ekle(self):
        if self.secili_ders_id is None:
            return
        self._satir_ekle("quiz", f"Quiz {len(self.satirlar) + 1}", 10.0, None)
        self._agirlik_gostergesini_guncelle()

    def _satir_sil(self, satir_verisi):
        if satir_verisi in self.satirlar:
            self.satirlar.remove(satir_verisi)
            satir_verisi["frame"].destroy()
            self._agirlik_gostergesini_guncelle()

    def _satirlari_topla(self):
        liste = []
        for s in self.satirlar:
            tur = ETIKETTEN_TUR.get(s["kind_menu"].get(), "quiz")
            baslik = s["title_entry"].get().strip() or TUR_SECENEKLERI[tur]
            try:
                agirlik = float(s["weight_entry"].get().replace(",", ".").strip() or 0)
            except ValueError:
                agirlik = 0.0
            ham_puan = s["score_entry"].get().replace(",", ".").strip()
            puan = None
            if ham_puan != "":
                try:
                    puan = max(0.0, min(100.0, float(ham_puan)))
                except ValueError:
                    puan = None
            liste.append({"kind": tur, "title": baslik, "weight": agirlik, "score": puan})
        return liste

    def _agirlik_gostergesini_guncelle(self):
        toplam = round(sum(k["weight"] for k in self._satirlari_topla()), 2)
        if abs(toplam - 100.0) <= 0.01:
            self.agirlik_durum_lbl.configure(text=f"Toplam Ağırlık: %{toplam:g} (Tam)", text_color=self.tema["SUCCESS"])
        else:
            self.agirlik_durum_lbl.configure(text=f"Toplam Ağırlık: %{toplam:g} (100 olmalı)", text_color=self.tema["WARNING"])

    def _kalemleri_kaydet(self):
        if self.secili_ders_id is None:
            return
        self.db.bilesenleri_kaydet(self.secili_ders_id, self._satirlari_topla())
        self.yenile()
        if self.degisim_cb:
            self.degisim_cb()

    def _durum_renkleri(self, durum):
        if durum in ("Garanti", "Ulaşılabilir"):
            return self.tema["SUCCESS"], self.tema["SUCCESS_BG"]
        if durum == "Zorlayıcı":
            return self.tema["WARNING"], self.tema["WARNING_BG"]
        return self.tema["DANGER"], self.tema["DANGER_BG"]

    def _final_hedeflerini_ciz(self):
        for w in self.hedef_izgara.winfo_children():
            w.destroy()

        if self.secili_ders_id is None:
            self.hedef_ozet_lbl.configure(text="Final hedef hesaplaması için bir ders seçin.")
            return

        ders = self.db.ders_getir(self.secili_ders_id)
        if ders is None:
            return

        ozel = None
        ham_ozel = self.ozel_hedef_kutusu.get().replace(",", ".").strip()
        if ham_ozel:
            try:
                ozel = max(0.0, min(100.0, float(ham_ozel)))
            except ValueError:
                ozel = None

        sonuc = final_hedefi_hesapla(ders["components"], ozel_hedef=ozel)
        if not sonuc["has_final"]:
            self.hedef_ozet_lbl.configure(text="Bu derste henüz 'Final' kalemi yok. Yukarıdan Final ekleyin.")
            return

        bilgi = f"Final Ağırlığı: %{sonuc['final_weight']:g}   ·   Toplanan Puan: {sonuc['earned_points']} / 100"
        if sonuc["missing_non_final_weight"] > 0:
            bilgi += f"   (%{sonuc['missing_non_final_weight']:g} ara not henüz girilmemiş)"
        self.hedef_ozet_lbl.configure(text=bilgi)

        satir_bas = 0
        if sonuc["custom_result"] is not None:
            cr = sonuc["custom_result"]
            renk, arka = self._durum_renkleri(cr["status"])
            afis = ctk.CTkFrame(self.hedef_izgara, fg_color=arka, corner_radius=8)
            afis.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 8))
            ctk.CTkLabel(
                afis,
                text=f"Hedef {cr['target_score']:g} ({cr['letter']}) için Finalden Gereken: {cr['required_final']} — [{cr['status']}]",
                font=self._yazi(12, True), text_color=renk,
            ).pack(padx=12, pady=8, anchor="w")
            satir_bas = 1

        for idx, h in enumerate(sonuc["targets"]):
            sutun = idx % 4
            satir_no = satir_bas + (idx // 4)
            self.hedef_izgara.grid_columnconfigure(sutun, weight=1)

            renk, arka = self._durum_renkleri(h["status"])
            kart = ctk.CTkFrame(
                self.hedef_izgara, fg_color=self.tema["BG_CARD_ALT"],
                border_width=1, border_color=self.tema["BORDER"], corner_radius=10,
            )
            kart.grid(row=satir_no, column=sutun, sticky="ew", padx=4, pady=4)

            ctk.CTkLabel(
                kart, text=f"{h['letter']}  (≥ {h['min_total']})",
                font=self._yazi(13, True), text_color=self.tema["TEXT_PRIMARY"],
            ).pack(anchor="w", padx=10, pady=(8, 2))

            gereken_yazi = "0 (Garanti)" if h["status"] == "Garanti" else f"{h['required_final']:g}"
            ctk.CTkLabel(
                kart, text=f"Final: {gereken_yazi}", font=self._yazi(14, True), text_color=renk,
            ).pack(anchor="w", padx=10)

            ctk.CTkLabel(
                kart, text=h["status"], font=self._yazi(11),
                fg_color=arka, text_color=renk, corner_radius=6, padx=6, pady=1,
            ).pack(anchor="w", padx=10, pady=(4, 8))

    # ---- Sesli Komut İşleme ----

    def _ses_dinlemeyi_baslat(self):
        if self._dinleniyor:
            return
        hazir, mesaj = self.ses.mikrofon_hazir_mi()
        if not hazir:
            self.ses_durum_lbl.configure(text=f"Mikrofon kullanılamıyor: {mesaj}", text_color=self.tema["WARNING"])
            return

        self._dinleniyor = True
        self.ses_buton.configure(state="disabled", text="Dinleniyor...")
        self.ses.arka_planda_dinle(
            basarili_cb=lambda txt: self.after(0, lambda: self._ses_basarili(txt)),
            hata_cb=lambda err: self.after(0, lambda: self._ses_hatali(err)),
            durum_cb=lambda st: self.after(0, lambda: self.ses_durum_lbl.configure(text=st, text_color=self.tema["ACCENT"])),
            sure_sn=5.0,
        )

    def _ses_basarili(self, metin):
        self._dinleniyor = False
        self.ses_buton.configure(state="normal", text="Sesle Söyle (5 sn)")
        self.komut_kutusu.delete(0, "end")
        self.komut_kutusu.insert(0, metin)
        self._komutu_uygula(metin)

    def _ses_hatali(self, hata):
        self._dinleniyor = False
        self.ses_buton.configure(state="normal", text="Sesle Söyle (5 sn)")
        self.ses_durum_lbl.configure(text=hata, text_color=self.tema["DANGER"])

    def _komutu_uygula(self, metin):
        sonuc = komut_coz(metin)
        if sonuc["intent"] == "unknown":
            self.ses_durum_lbl.configure(text=sonuc["summary"], text_color=self.tema["WARNING"])
            return

        if sonuc["intent"] == "add_task":
            tarih = sonuc["task_date"] or date.today().isoformat()
            self.db.gorev_ekle(tarih, sonuc["task_title"] or metin, "Ders", "Orta", self.secili_ders_id)
            self.ses_durum_lbl.configure(text=f"Planlayıcıya eklendi: {sonuc['summary']}", text_color=self.tema["SUCCESS"])
            if self.degisim_cb:
                self.degisim_cb()
            return

        hedef_ders = None
        if sonuc["course_name"]:
            hedef_ders = self.db.isimle_ders_bul(sonuc["course_name"])
        if hedef_ders is None and self.secili_ders_id is not None:
            hedef_ders = self.db.ders_getir(self.secili_ders_id)

        if hedef_ders is None:
            self.ses_durum_lbl.configure(text="Önce bir ders seçin veya komutta ders adını söyleyin.", text_color=self.tema["WARNING"])
            return

        if sonuc["intent"] == "set_structure":
            self.db.bilesenleri_kaydet(hedef_ders["id"], sonuc["components"])
            self.secili_donem_id = hedef_ders["term_id"]
            self.secili_ders_id = hedef_ders["id"]
            self.ses_durum_lbl.configure(text=f"Uygulandı ({hedef_ders['name']}): {sonuc['summary']}", text_color=self.tema["SUCCESS"])
            self.yenile()
            if self.degisim_cb:
                self.degisim_cb()
            return

        if sonuc["intent"] == "set_scores":
            kalemler = hedef_ders["components"]
            if not kalemler:
                self.ses_durum_lbl.configure(text=f"{hedef_ders['name']} için önce sınav/quiz yapısını oluşturun.", text_color=self.tema["WARNING"])
                return

            guncellenen = 0
            for g in sonuc["score_updates"]:
                ayni_tur = [k for k in kalemler if k["kind"] == g["kind"]]
                sira = g["index"] - 1
                if 0 <= sira < len(ayni_tur):
                    self.db.bilesen_puani_guncelle(ayni_tur[sira]["id"], g["score"])
                    guncellenen += 1

            self.secili_donem_id = hedef_ders["term_id"]
            self.secili_ders_id = hedef_ders["id"]
            if guncellenen == 0:
                self.ses_durum_lbl.configure(text="Belirtilen sınav/quiz kalemi bu derste bulunamadı.", text_color=self.tema["WARNING"])
            else:
                self.ses_durum_lbl.configure(text=f"Kaydedildi: {sonuc['summary']}", text_color=self.tema["SUCCESS"])
            self.yenile()
            if self.degisim_cb:
                self.degisim_cb()

    # ---- Dönem ve Ders Ekleme / Düzenleme Pencereleri ----

    def _donem_ekle_penceresi(self):
        pencere = ctk.CTkToplevel(self)
        pencere.title("Yeni Dönem Ekle")
        pencere.geometry("340x250")
        pencere.grab_set()

        ctk.CTkLabel(pencere, text="Sınıf (1-4):", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(14, 2))
        sinif_menu = ctk.CTkOptionMenu(pencere, values=["1", "2", "3", "4"])
        sinif_menu.set("2")
        sinif_menu.pack(fill="x", padx=18)

        ctk.CTkLabel(pencere, text="Dönem:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(10, 2))
        donem_menu = ctk.CTkOptionMenu(pencere, values=["Güz", "Bahar", "Yaz"])
        donem_menu.set("Bahar")
        donem_menu.pack(fill="x", padx=18)

        ctk.CTkLabel(pencere, text="Akademik Yıl:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(10, 2))
        yil_kutusu = ctk.CTkEntry(pencere)
        yil_kutusu.insert(0, "2025-2026")
        yil_kutusu.pack(fill="x", padx=18)

        def _kaydet():
            yeni = self.db.donem_ekle(int(sinif_menu.get()), donem_menu.get(), yil_kutusu.get().strip() or "2025-2026")
            self.secili_donem_id = yeni["id"]
            self.secili_ders_id = None
            pencere.destroy()
            self.yenile()
            if self.degisim_cb:
                self.degisim_cb()

        ctk.CTkButton(pencere, text="Dönemi Ekle", fg_color=self.tema["ACCENT"], command=_kaydet).pack(pady=16)

    def _ders_ekle_penceresi(self):
        if self.secili_donem_id is None:
            return
        pencere = ctk.CTkToplevel(self)
        pencere.title("Yeni Ders Ekle")
        pencere.geometry("360x265")
        pencere.grab_set()

        ctk.CTkLabel(pencere, text="Ders Kodu (örn. BM205):", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(14, 2))
        kod_kutusu = ctk.CTkEntry(pencere, placeholder_text="BM205")
        kod_kutusu.pack(fill="x", padx=18)

        ctk.CTkLabel(pencere, text="Ders Adı:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(10, 2))
        ad_kutusu = ctk.CTkEntry(pencere, placeholder_text="Veritabanı Yönetim Sistemleri")
        ad_kutusu.pack(fill="x", padx=18)

        ctk.CTkLabel(pencere, text="Kredi / AKTS:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(10, 2))
        kredi_kutusu = ctk.CTkEntry(pencere)
        kredi_kutusu.insert(0, "4")
        kredi_kutusu.pack(fill="x", padx=18)

        def _kaydet():
            ad = ad_kutusu.get().strip()
            if not ad:
                return
            kod = kod_kutusu.get().strip() or "DERS"
            try:
                kredi = max(0.5, float(kredi_kutusu.get().replace(",", ".").strip() or 3))
            except ValueError:
                kredi = 3.0
            yeni = self.db.ders_ekle(self.secili_donem_id, kod, ad, kredi)
            self.db.bilesenleri_kaydet(yeni["id"], [
                {"kind": "vize", "title": "Vize", "weight": 40, "score": None},
                {"kind": "final", "title": "Final", "weight": 60, "score": None},
            ])
            self.secili_ders_id = yeni["id"]
            pencere.destroy()
            self.yenile()
            if self.degisim_cb:
                self.degisim_cb()

        ctk.CTkButton(pencere, text="Dersi Kaydet", fg_color=self.tema["ACCENT"], command=_kaydet).pack(pady=16)

    def _ders_duzenle_penceresi(self):
        if self.secili_ders_id is None:
            return
        ders = self.db.ders_getir(self.secili_ders_id)
        if ders is None:
            return

        pencere = ctk.CTkToplevel(self)
        pencere.title("Dersi Düzenle")
        pencere.geometry("360x265")
        pencere.grab_set()

        ctk.CTkLabel(pencere, text="Ders Kodu:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(14, 2))
        kod_kutusu = ctk.CTkEntry(pencere)
        kod_kutusu.insert(0, ders["code"])
        kod_kutusu.pack(fill="x", padx=18)

        ctk.CTkLabel(pencere, text="Ders Adı:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(10, 2))
        ad_kutusu = ctk.CTkEntry(pencere)
        ad_kutusu.insert(0, ders["name"])
        ad_kutusu.pack(fill="x", padx=18)

        ctk.CTkLabel(pencere, text="Kredi / AKTS:", font=self._yazi(12)).pack(anchor="w", padx=18, pady=(10, 2))
        kredi_kutusu = ctk.CTkEntry(pencere)
        kredi_kutusu.insert(0, f"{ders['credits']:g}")
        kredi_kutusu.pack(fill="x", padx=18)

        def _kaydet():
            ad = ad_kutusu.get().strip()
            if not ad:
                return
            kod = kod_kutusu.get().strip() or ders["code"]
            try:
                kredi = max(0.5, float(kredi_kutusu.get().replace(",", ".").strip() or ders["credits"]))
            except ValueError:
                kredi = ders["credits"]
            self.db.ders_guncelle(ders["id"], kod, ad, kredi)
            pencere.destroy()
            self.yenile()
            if self.degisim_cb:
                self.degisim_cb()

        ctk.CTkButton(pencere, text="Değişiklikleri Kaydet", fg_color=self.tema["ACCENT"], command=_kaydet).pack(pady=16)

    def _secili_dersi_sil(self):
        if self.secili_ders_id is None:
            return
        self.db.ders_sil(self.secili_ders_id)
        self.secili_ders_id = None
        self.yenile()
        if self.degisim_cb:
            self.degisim_cb()


# ==============================================================================
# BÖLÜM 6 — FATMA: TEMA, GENEL BAKIŞ (DASHBOARD) VE ANA UYGULAMA
# ==============================================================================

TEMA = {
    "BG_MAIN": ("#F4F6F9", "#0F172A"),
    "BG_SIDEBAR": ("#EBF0F5", "#111C33"),
    "BG_CARD": ("#FFFFFF", "#1E293B"),
    "BG_CARD_ALT": ("#F8FAFC", "#253349"),
    "BG_INPUT": ("#F1F5F9", "#0F172A"),
    "BORDER": ("#CBD5E1", "#334155"),
    "ACCENT": ("#1D4ED8", "#3B82F6"),
    "ACCENT_HOVER": ("#1E40AF", "#2563EB"),
    "ACCENT_SOFT": ("#DBEAFE", "#1E3A5F"),
    "TEXT_PRIMARY": ("#0F172A", "#F1F5F9"),
    "TEXT_SECONDARY": ("#475569", "#94A3B8"),
    "TEXT_MUTED": ("#64748B", "#64748B"),
    "SUCCESS": ("#15803D", "#4ADE80"),
    "SUCCESS_BG": ("#DCFCE7", "#143326"),
    "WARNING": ("#B45309", "#FBBF24"),
    "WARNING_BG": ("#FEF3C7", "#3B2B14"),
    "DANGER": ("#B91C1C", "#F87171"),
    "DANGER_BG": ("#FEE2E2", "#3B1A1E"),
    "FONT_FAMILY": "Segoe UI",
}


class GenelBakisEkrani(_BASE_FRAME):
    """DNO, Sene Sonu, GANO kartları ve bugünün özeti ekranı."""

    def __init__(self, master, db, tema, ekran_degistir_cb):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.tema = tema
        self.ekran_degistir_cb = ekran_degistir_cb
        self._ekrani_kur()
        self.yenile()

    def _yazi(self, boyut, kalin=False):
        return ctk.CTkFont(
            family=self.tema["FONT_FAMILY"],
            size=boyut,
            weight="bold" if kalin else "normal",
        )

    def _kpi_karti_olustur(self, ebeveyn, sutun, baslik):
        sol_bosluk = 0 if sutun == 0 else 6
        sag_bosluk = 0 if sutun == 3 else 6
        kart = ctk.CTkFrame(
            ebeveyn, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        kart.grid(row=0, column=sutun, sticky="ew", padx=(sol_bosluk, sag_bosluk))

        ctk.CTkLabel(
            kart, text=baslik, font=self._yazi(12), text_color=self.tema["TEXT_SECONDARY"],
        ).pack(anchor="w", padx=14, pady=(12, 2))

        deger_lbl = ctk.CTkLabel(
            kart, text="0.00", font=self._yazi(24, True), text_color=self.tema["ACCENT"],
        )
        deger_lbl.pack(anchor="w", padx=14)

        alt_lbl = ctk.CTkLabel(
            kart, text="-", font=self._yazi(11), text_color=self.tema["TEXT_MUTED"],
        )
        alt_lbl.pack(anchor="w", padx=14, pady=(2, 12))
        return deger_lbl, alt_lbl

    def _ekrani_kur(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ust = ctk.CTkFrame(self, fg_color="transparent")
        ust.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ust.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            ust, text="Genel Bakış", font=self._yazi(22, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            ust,
            text="Gazi Üniversitesi dönem sonu, sene sonu, genel not ortalamanız ve bugünkü planınız",
            font=self._yazi(13), text_color=self.tema["TEXT_SECONDARY"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        kpi_satiri = ctk.CTkFrame(self, fg_color="transparent")
        kpi_satiri.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        kpi_satiri.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.kpi_dno_deger, self.kpi_dno_alt = self._kpi_karti_olustur(kpi_satiri, 0, "Son Tamamlanan Dönem (DNO)")
        self.kpi_yil_deger, self.kpi_yil_alt = self._kpi_karti_olustur(kpi_satiri, 1, "Sene Sonu Ortalaması")
        self.kpi_gano_deger, self.kpi_gano_alt = self._kpi_karti_olustur(kpi_satiri, 2, "Genel Ortalama (GANO)")
        self.kpi_gorev_deger, self.kpi_gorev_alt = self._kpi_karti_olustur(kpi_satiri, 3, "Bugünün Görevleri")

        orta = ctk.CTkFrame(self, fg_color="transparent")
        orta.grid(row=2, column=0, sticky="nsew", pady=(0, 14))
        orta.grid_columnconfigure(0, weight=3)
        orta.grid_columnconfigure(1, weight=2)
        orta.grid_rowconfigure(0, weight=1)

        sol_kart = ctk.CTkFrame(
            orta, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        sol_kart.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        sol_kart.grid_columnconfigure(0, weight=1)
        sol_kart.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            sol_kart, text="Dönem ve Sene Sonu Ortalamaları",
            font=self._yazi(15, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 6))

        self.ozet_listesi = ctk.CTkScrollableFrame(sol_kart, fg_color="transparent")
        self.ozet_listesi.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.ozet_listesi.grid_columnconfigure(0, weight=1)

        sag_kart = ctk.CTkFrame(
            orta, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        sag_kart.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        sag_kart.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            sag_kart, text="Gazi Üniversitesi Not Sistemi",
            font=self._yazi(15, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))

        tablo_alani = ctk.CTkFrame(sag_kart, fg_color="transparent")
        tablo_alani.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        tablo_alani.grid_columnconfigure((0, 1, 2, 3), weight=1)

        for idx, (harf, katsayi, alt_p, ust_p, durum) in enumerate(GAZI_NOT_TABLOSU):
            arka = self.tema["BG_CARD_ALT"] if idx % 2 == 0 else "transparent"
            satir = ctk.CTkFrame(tablo_alani, fg_color=arka, corner_radius=6)
            satir.grid(row=idx, column=0, columnspan=4, sticky="ew", pady=1)
            satir.grid_columnconfigure(3, weight=1)

            ctk.CTkLabel(satir, text=harf, width=38, font=self._yazi(12, True), text_color=self.tema["ACCENT"]).grid(row=0, column=0, padx=8, pady=2)
            ctk.CTkLabel(satir, text=f"{katsayi:.2f}", width=44, font=self._yazi(12), text_color=self.tema["TEXT_PRIMARY"]).grid(row=0, column=1, padx=4)
            ctk.CTkLabel(satir, text=f"{alt_p}-{ust_p}", width=60, font=self._yazi(11), text_color=self.tema["TEXT_SECONDARY"]).grid(row=0, column=2, padx=4)
            ctk.CTkLabel(satir, text=durum, font=self._yazi(11), text_color=self.tema["TEXT_MUTED"], anchor="e").grid(row=0, column=3, sticky="e", padx=8)

        ctk.CTkLabel(
            sag_kart,
            text="*DC ve DD koşullu geçer notlardır; dönem/genel ortalamanın en az 2.00 olması gerekir.",
            font=self._yazi(11), text_color=self.tema["TEXT_MUTED"], wraplength=320, justify="left",
        ).grid(row=2, column=0, sticky="w", padx=16, pady=(4, 12))

        alt_kart = ctk.CTkFrame(
            self, fg_color=self.tema["BG_CARD"],
            border_width=1, border_color=self.tema["BORDER"], corner_radius=12,
        )
        alt_kart.grid(row=3, column=0, sticky="ew")
        alt_kart.grid_columnconfigure(0, weight=1)

        alt_ust = ctk.CTkFrame(alt_kart, fg_color="transparent")
        alt_ust.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        alt_ust.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            alt_ust, text="Bugünün Yapılacakları",
            font=self._yazi(15, True), text_color=self.tema["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        buton_grubu = ctk.CTkFrame(alt_ust, fg_color="transparent")
        buton_grubu.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            buton_grubu, text="Dersler & Final Hesapla", height=30,
            fg_color=self.tema["BG_CARD_ALT"], hover_color=self.tema["ACCENT_SOFT"],
            text_color=self.tema["TEXT_PRIMARY"], border_width=1, border_color=self.tema["BORDER"],
            font=self._yazi(12), command=lambda: self.ekran_degistir_cb("dersler"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            buton_grubu, text="Planlayıcıya Git", height=30,
            fg_color=self.tema["ACCENT"], hover_color=self.tema["ACCENT_HOVER"],
            font=self._yazi(12, True), command=lambda: self.ekran_degistir_cb("planlayici"),
        ).pack(side="left")

        self.bugun_gorev_kutusu = ctk.CTkFrame(alt_kart, fg_color="transparent")
        self.bugun_gorev_kutusu.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.bugun_gorev_kutusu.grid_columnconfigure(0, weight=1)

    def yenile(self):
        donemler = self.db.donemleri_getir()
        tum_dersler = self.db.tum_dersleri_getir()
        d_ozetleri = donem_ozetleri(donemler, tum_dersler)
        y_ozetleri = sene_sonu_ozetleri(donemler, tum_dersler)
        gano = gano_hesapla(tum_dersler)

        biten_donemler = [d for d in d_ozetleri if d["completed_courses"] > 0]
        son_donem = biten_donemler[-1] if biten_donemler else (d_ozetleri[-1] if d_ozetleri else None)
        if son_donem:
            self.kpi_dno_deger.configure(text=f"{son_donem['gpa']:.2f}")
            self.kpi_dno_alt.configure(text=f"{son_donem['label']} ({son_donem['total_credits']:g} kredi)")
        else:
            self.kpi_dno_deger.configure(text="0.00")
            self.kpi_dno_alt.configure(text="Henüz dönem yok")

        biten_yillar = [y for y in y_ozetleri if y["completed_courses"] > 0]
        son_yil = biten_yillar[-1] if biten_yillar else (y_ozetleri[-1] if y_ozetleri else None)
        if son_yil:
            self.kpi_yil_deger.configure(text=f"{son_yil['gpa']:.2f}")
            self.kpi_yil_alt.configure(text=son_yil["label"])
        else:
            self.kpi_yil_deger.configure(text="0.00")
            self.kpi_yil_alt.configure(text="Veri bekleniyor")

        self.kpi_gano_deger.configure(text=f"{gano['gpa']:.2f}")
        self.kpi_gano_alt.configure(text=f"{gano['completed_courses']}/{gano['total_courses']} ders · {gano['total_credits']:g} kredi")

        ilerleme = gunluk_ilerleme(self.db, date.today())
        self.kpi_gorev_deger.configure(text=f"{ilerleme['completed']}/{ilerleme['total']}")
        self.kpi_gorev_alt.configure(text=f"Bugünkü ilerleme %{int(ilerleme['ratio'] * 100)}")

        for w in self.ozet_listesi.winfo_children():
            w.destroy()

        satir = 0
        for yo in y_ozetleri:
            kart = ctk.CTkFrame(self.ozet_listesi, fg_color=self.tema["ACCENT_SOFT"], corner_radius=8)
            kart.grid(row=satir, column=0, sticky="ew", padx=6, pady=(6, 3))
            kart.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                kart, text=f"{yo['label']}   —   {yo['total_credits']:g} kredi",
                font=self._yazi(12, True), text_color=self.tema["TEXT_PRIMARY"],
            ).grid(row=0, column=0, sticky="w", padx=12, pady=7)
            ctk.CTkLabel(
                kart, text=f"{yo['gpa']:.2f}", font=self._yazi(14, True), text_color=self.tema["ACCENT"],
            ).grid(row=0, column=1, sticky="e", padx=12, pady=7)
            satir += 1

            ilgili = [
                do for do in d_ozetleri
                if do["term"]["year_number"] == yo["year_number"] and do["term"]["academic_year"] == yo["academic_year"]
            ]
            for do in ilgili:
                alt = ctk.CTkFrame(self.ozet_listesi, fg_color=self.tema["BG_CARD_ALT"], corner_radius=8)
                alt.grid(row=satir, column=0, sticky="ew", padx=(20, 6), pady=2)
                alt.grid_columnconfigure(0, weight=1)
                durum = f"{do['completed_courses']}/{do['total_courses']} ders tamam" if do["total_courses"] > 0 else "Ders yok"
                ctk.CTkLabel(
                    alt, text=f"{do['term']['semester_name']} Dönemi (DNO)  ·  {durum}",
                    font=self._yazi(12), text_color=self.tema["TEXT_SECONDARY"],
                ).grid(row=0, column=0, sticky="w", padx=10, pady=6)
                ctk.CTkLabel(
                    alt, text=f"{do['gpa']:.2f}" if do["completed_courses"] > 0 else "Devam",
                    font=self._yazi(13, True), text_color=self.tema["TEXT_PRIMARY"],
                ).grid(row=0, column=1, sticky="e", padx=10, pady=6)
                satir += 1

        for w in self.bugun_gorev_kutusu.winfo_children():
            w.destroy()

        bugun_gorevler = gunluk_gorevleri_filtrele(self.db, date.today())[:4]
        if not bugun_gorevler:
            ctk.CTkLabel(
                self.bugun_gorev_kutusu, text="Bugün için planlanmış görev bulunmuyor.",
                font=self._yazi(12), text_color=self.tema["TEXT_MUTED"],
            ).grid(row=0, column=0, sticky="w", pady=6)
            return

        for idx, g in enumerate(bugun_gorevler):
            isaret = "[✓]" if g["is_done"] else "[  ]"
            renk = self.tema["TEXT_MUTED"] if g["is_done"] else self.tema["TEXT_PRIMARY"]
            ctk.CTkLabel(
                self.bugun_gorev_kutusu,
                text=f"{isaret}  {g['title']}   ({g['category']} · {g['priority']})",
                font=self._yazi(12), text_color=renk, anchor="w",
            ).grid(row=idx, column=0, sticky="ew", pady=2)


class GaziAsistanUygulamasi(_BASE_APP):
    """Tüm 6 modülü tek pencerede birleştiren ana masaüstü uygulaması."""

    def __init__(self, db_path=None):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Gazi Öğrenci Asistanı")
        self.geometry("1200x760")
        self.minsize(1020, 660)
        self.configure(fg_color=TEMA["BG_MAIN"])

        self.db = Veritabani(db_path=db_path)
        self.db.ornek_veri_yukle()
        self.ses_dinleyici = SesDinleyici()

        self.menu_butonlari = {}
        self.ekranlar = {}
        self._iskeleti_kur()
        self.ekran_goster("genel")

    def _yazi(self, boyut, kalin=False):
        return ctk.CTkFont(
            family=TEMA["FONT_FAMILY"],
            size=boyut,
            weight="bold" if kalin else "normal",
        )

    def _iskeleti_kur(self):
        self.grid_columnconfigure(0, weight=0, minsize=230)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        yan_menu = ctk.CTkFrame(self, fg_color=TEMA["BG_SIDEBAR"], corner_radius=0, border_width=0)
        yan_menu.grid(row=0, column=0, sticky="nsew")
        yan_menu.grid_rowconfigure(5, weight=1)
        yan_menu.grid_columnconfigure(0, weight=1)

        logo_kutusu = ctk.CTkFrame(yan_menu, fg_color="transparent")
        logo_kutusu.grid(row=0, column=0, sticky="ew", padx=18, pady=(22, 18))

        ctk.CTkLabel(
            logo_kutusu, text="GAZİ ÜNİVERSİTESİ", font=self._yazi(11, True), text_color=TEMA["ACCENT"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            logo_kutusu, text="Öğrenci Asistanı", font=self._yazi(20, True), text_color=TEMA["TEXT_PRIMARY"],
        ).pack(anchor="w", pady=(2, 0))

        menuler = [
            ("genel", "Genel Bakış"),
            ("dersler", "Dersler & Notlar"),
            ("planlayici", "Günlük Planlayıcı"),
        ]
        for idx, (anahtar, etiket) in enumerate(menuler, start=1):
            btn = ctk.CTkButton(
                yan_menu, text=f"  {etiket}", anchor="w", height=42, corner_radius=10,
                fg_color="transparent", hover_color=TEMA["ACCENT_SOFT"],
                text_color=TEMA["TEXT_PRIMARY"], font=self._yazi(14, True),
                command=lambda k=anahtar: self.ekran_goster(k),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=14, pady=4)
            self.menu_butonlari[anahtar] = btn

        # Bölüm / Müfredat seçici
        mufredat_kutusu = ctk.CTkFrame(
            yan_menu, fg_color=TEMA["BG_CARD"],
            border_width=1, border_color=TEMA["BORDER"], corner_radius=10,
        )
        mufredat_kutusu.grid(row=4, column=0, sticky="ew", padx=14, pady=(14, 4))
        mufredat_kutusu.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            mufredat_kutusu, text="Bölüm / Müfredat", font=self._yazi(12, True), text_color=TEMA["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 4))

        self._etiketten_koda = {ad: kod for kod, ad in MUFREDAT_LISTESI}
        self._koddan_etikete = {kod: ad for kod, ad in MUFREDAT_LISTESI}

        self.mufredat_secici = ctk.CTkOptionMenu(
            mufredat_kutusu, values=[ad for _, ad in MUFREDAT_LISTESI],
            fg_color=TEMA["BG_CARD_ALT"], button_color=TEMA["ACCENT"],
            text_color=TEMA["TEXT_PRIMARY"], font=self._yazi(11),
        )
        aktif_kod = self.db.ayar_al("active_curriculum", "custom") or "custom"
        self.mufredat_secici.set(self._koddan_etikete.get(aktif_kod, "Özelleştirilmiş"))
        self.mufredat_secici.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))

        ctk.CTkButton(
            mufredat_kutusu, text="Müfredatı Yükle", height=30,
            fg_color=TEMA["ACCENT"], hover_color=TEMA["ACCENT_HOVER"],
            font=self._yazi(12, True), command=self._mufredat_onayi_ac,
        ).grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))

        # Alt kısım: Tema anahtarı ve bilgi
        alt = ctk.CTkFrame(yan_menu, fg_color="transparent")
        alt.grid(row=6, column=0, sticky="ew", padx=18, pady=18)

        self.tema_anahtari = ctk.CTkSwitch(
            alt, text="Açık Tema", font=self._yazi(12), text_color=TEMA["TEXT_SECONDARY"],
            progress_color=TEMA["ACCENT"], command=self._tema_degistir,
        )
        self.tema_anahtari.pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(
            alt, text="Gazi Mutlak Not Sistemi\n6 Kişilik Sade Sürüm",
            font=self._yazi(11), text_color=TEMA["TEXT_MUTED"], justify="left",
        ).pack(anchor="w")

        self.icerik_alani = ctk.CTkFrame(self, fg_color="transparent")
        self.icerik_alani.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self.icerik_alani.grid_rowconfigure(0, weight=1)
        self.icerik_alani.grid_columnconfigure(0, weight=1)

        self.ekranlar["genel"] = GenelBakisEkrani(self.icerik_alani, self.db, TEMA, self.ekran_goster)
        self.ekranlar["dersler"] = DerslerEkrani(self.icerik_alani, self.db, self.ses_dinleyici, TEMA, self.her_seyi_yenile)
        self.ekranlar["planlayici"] = PlanlayiciEkrani(self.icerik_alani, self.db, TEMA, self.her_seyi_yenile)

    def _mufredat_onayi_ac(self):
        secili_ad = self.mufredat_secici.get()
        kod = self._etiketten_koda.get(secili_ad)
        if not kod or kod not in MUFREDATLAR:
            return

        pencere = ctk.CTkToplevel(self)
        pencere.title("Müfredatı Yükle")
        pencere.geometry("420x210")
        pencere.grab_set()

        ctk.CTkLabel(
            pencere, text=MUFREDATLAR[kod]["name"], font=self._yazi(15, True), text_color=TEMA["TEXT_PRIMARY"],
        ).pack(anchor="w", padx=20, pady=(16, 4))

        ctk.CTkLabel(
            pencere,
            text="Seçili müfredat yüklensin mi?\nMevcut dönem ve dersler bu müfredatla değiştirilir,\ngünlük planlayıcı görevleriniz korunur.",
            font=self._yazi(12), text_color=TEMA["TEXT_SECONDARY"], justify="left",
        ).pack(anchor="w", padx=20, pady=(0, 16))

        buton_satiri = ctk.CTkFrame(pencere, fg_color="transparent")
        buton_satiri.pack(fill="x", padx=20, pady=(0, 14))

        def _uygula():
            self.db.mufredat_yukle(kod)
            ders_ekrani = self.ekranlar.get("dersler")
            if ders_ekrani is not None:
                ders_ekrani.secili_donem_id = None
                ders_ekrani.secili_ders_id = None
            pencere.destroy()
            self.her_seyi_yenile()
            self.ekran_goster("dersler")

        ctk.CTkButton(
            buton_satiri, text="Vazgeç", width=100, fg_color="transparent",
            border_width=1, border_color=TEMA["BORDER"], text_color=TEMA["TEXT_PRIMARY"],
            command=pencere.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            buton_satiri, text="Evet, Yükle", width=120,
            fg_color=TEMA["ACCENT"], hover_color=TEMA["ACCENT_HOVER"],
            font=self._yazi(12, True), command=_uygula,
        ).pack(side="right")

    def _tema_degistir(self):
        mod = "light" if self.tema_anahtari.get() == 1 else "dark"
        ctk.set_appearance_mode(mod)

    def her_seyi_yenile(self):
        for ekran in self.ekranlar.values():
            if hasattr(ekran, "yenile"):
                ekran.yenile()

    def ekran_goster(self, anahtar):
        if anahtar not in self.ekranlar:
            return
        for k, cerceve in self.ekranlar.items():
            if k == anahtar:
                cerceve.grid(row=0, column=0, sticky="nsew")
                if hasattr(cerceve, "yenile"):
                    cerceve.yenile()
            else:
                cerceve.grid_forget()

        for k, btn in self.menu_butonlari.items():
            if k == anahtar:
                btn.configure(fg_color=TEMA["ACCENT"], text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=TEMA["TEXT_PRIMARY"])


def baslat():
    if ctk is None:
        print("Eksik paket: customtkinter yüklü değil.")
        print("Lütfen önce VS Code terminalinde şu komutu çalıştırın:")
        print(r"  .\.venv\Scripts\pip.exe install -r requirements.txt")
        sys.exit(1)

    uygulama = GaziAsistanUygulamasi()
    uygulama.lift()
    uygulama.attributes("-topmost", True)
    uygulama.after(300, lambda: uygulama.attributes("-topmost", False))
    uygulama.focus_force()
    uygulama.mainloop()


if __name__ == "__main__":
    baslat()
