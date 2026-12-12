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
