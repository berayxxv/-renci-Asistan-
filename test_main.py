"""Gazi Öğrenci Asistanı (Sadeleştirilmiş Tek Dosya) — Birim Testleri."""

from datetime import date
import os
import tempfile
import unittest

import main


class TestVeritabaniVeMufredat(unittest.TestCase):
    def setUp(self):
        fd, self.db_yolu = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = main.Veritabani(db_path=self.db_yolu)

    def tearDown(self):
        if os.path.exists(self.db_yolu):
            os.remove(self.db_yolu)

    def test_ornek_veri_ve_crud(self):
        self.db.ornek_veri_yukle()
        donemler = self.db.donemleri_getir()
        self.assertEqual(len(donemler), 3)

        dersler = self.db.tum_dersleri_getir()
        self.assertGreaterEqual(len(dersler), 9)

        bulunan = self.db.isimle_ders_bul("veri yapıları")
        self.assertIsNotNone(bulunan)
        self.assertEqual(bulunan["code"], "BM201")

        yeni = self.db.ders_ekle(donemler[0]["id"], "BM999", "Test Dersi", 3.0)
        self.db.bilesenleri_kaydet(yeni["id"], [{"kind": "final", "title": "Final", "weight": 100, "score": 80}])
        okunan = self.db.ders_getir(yeni["id"])
        self.assertIsNotNone(okunan)
        self.assertEqual(len(okunan["components"]), 1)

        self.db.ders_sil(yeni["id"])
        self.assertIsNone(self.db.ders_getir(yeni["id"]))

    def test_mufredat_akts_ve_gorev_koruma(self):
        kodlar = [k for k, _ in main.MUFREDAT_LISTESI]
        self.assertEqual(kodlar, ["custom", "eem_100", "eem_30", "makine", "endustri"])

        for kod in ("eem_100", "eem_30", "makine", "endustri"):
            donemler = main.MUFREDATLAR[kod]["terms"]
            self.assertEqual(len(donemler), 8)
            toplam = 0.0
            for _s, _d, _y, dersler in donemler:
                donem_akts = sum(d[2] for d in dersler)
                self.assertEqual(donem_akts, 30.0)
                toplam += donem_akts
            self.assertEqual(toplam, 240.0)

        self.db.gorev_ekle(date.today().isoformat(), "Planlayıcı görevi korunmalı")
        self.db.mufredat_yukle("eem_100")
        self.assertEqual(self.db.ayar_al("active_curriculum"), "eem_100")
        self.assertEqual(len(self.db.donemleri_getir()), 8)
        self.assertIsNotNone(self.db.isimle_ders_bul("EEE221"))

        self.db.mufredat_yukle("eem_30")
        self.assertEqual(self.db.ayar_al("active_curriculum"), "eem_30")
        self.assertIsNotNone(self.db.isimle_ders_bul("EEM222"))

        gorevler = self.db.gorevleri_getir(date.today().isoformat())
        self.assertEqual(len(gorevler), 1)
        self.assertEqual(gorevler[0]["title"], "Planlayıcı görevi korunmalı")


class TestGaziNotMotoru(unittest.TestCase):
    def test_harf_sinirlari(self):
        self.assertEqual(main.puandan_harf_notu(40)["letter"], "FF")
        self.assertEqual(main.puandan_harf_notu(41)["letter"], "FD")
        self.assertEqual(main.puandan_harf_notu(50)["letter"], "DD")
        self.assertEqual(main.puandan_harf_notu(60)["letter"], "CC")
        self.assertEqual(main.puandan_harf_notu(90)["letter"], "AA")
        self.assertTrue(main.kosullu_gecti_mi("DC", 2.10))
        self.assertFalse(main.kosullu_gecti_mi("DC", 1.85))

    def test_dno_sene_sonu_gano(self):
        fd, db_yolu = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            db = main.Veritabani(db_path=db_yolu)
            d1 = db.donem_ekle(1, "Güz", "2024-2025")
            d2 = db.donem_ekle(1, "Bahar", "2024-2025")

            c1 = db.ders_ekle(d1["id"], "D1", "Ders 1", 4.0)
            db.bilesenleri_kaydet(c1["id"], [{"kind": "final", "title": "Final", "weight": 100, "score": 90}])

            c2 = db.ders_ekle(d2["id"], "D2", "Ders 2", 4.0)
            db.bilesenleri_kaydet(c2["id"], [{"kind": "final", "title": "Final", "weight": 100, "score": 70}])

            donemler = db.donemleri_getir()
            dersler = db.tum_dersleri_getir()
            d_ozet = main.donem_ozetleri(donemler, dersler)
            self.assertEqual(d_ozet[0]["gpa"], 4.0)
            self.assertEqual(d_ozet[1]["gpa"], 3.0)

            y_ozet = main.sene_sonu_ozetleri(donemler, dersler)
            self.assertEqual(len(y_ozet), 1)
            self.assertEqual(y_ozet[0]["gpa"], 3.5)
            self.assertEqual(y_ozet[0]["total_credits"], 8.0)

            gano = main.gano_hesapla(dersler)
            self.assertEqual(gano["gpa"], 3.5)
        finally:
            if os.path.exists(db_yolu):
                os.remove(db_yolu)

    def test_final_hedefi(self):
        kalemler = [
            {"kind": "vize", "title": "Vize", "weight": 50.0, "score": 100.0},
            {"kind": "final", "title": "Final", "weight": 50.0, "score": None},
        ]
        sonuc = main.final_hedefi_hesapla(kalemler, ozel_hedef=95.0)
        self.assertTrue(sonuc["has_final"])
        harfe_gore = {h["letter"]: h for h in sonuc["targets"]}
        self.assertEqual(harfe_gore["DD"]["status"], "Garanti")
        self.assertEqual(harfe_gore["DD"]["required_final"], 0.0)
        self.assertEqual(harfe_gore["CC"]["required_final"], 20.0)
        self.assertEqual(harfe_gore["CC"]["status"], "Ulaşılabilir")
        self.assertEqual(harfe_gore["AA"]["required_final"], 80.0)
        self.assertEqual(harfe_gore["AA"]["status"], "Zorlayıcı")

        dusuk = main.final_hedefi_hesapla([
            {"kind": "vize", "title": "Vize", "weight": 50.0, "score": 20.0},
            {"kind": "final", "title": "Final", "weight": 50.0, "score": None},
        ])
        dusuk_harf = {h["letter"]: h for h in dusuk["targets"]}
        self.assertEqual(dusuk_harf["AA"]["status"], "İmkânsız")
        self.assertGreater(dusuk_harf["AA"]["required_final"], 100.0)

        finalsiz = main.final_hedefi_hesapla([{"kind": "vize", "title": "Vize", "weight": 100.0, "score": 80.0}])
        self.assertFalse(finalsiz["has_final"])


class TestSesliKomutVePlanlayici(unittest.TestCase):
    def test_turkce_sayilarla_yapi(self):
        cmd = main.komut_coz("Veri Yapıları dersinde iki quiz bir vize bir final var")
        self.assertEqual(cmd["intent"], "set_structure")
        self.assertEqual(cmd["course_name"], "Veri Yapıları")
        self.assertEqual(len(cmd["components"]), 4)
        self.assertAlmostEqual(sum(c["weight"] for c in cmd["components"]), 100.0, places=1)

    def test_yuzdeli_yapi(self):
        cmd = main.komut_coz("vize yüzde 30 iki quiz yüzde 20 final yüzde 50")
        self.assertEqual(cmd["intent"], "set_structure")
        self.assertEqual(len(cmd["components"]), 4)
        self.assertAlmostEqual(sum(c["weight"] for c in cmd["components"]), 100.0, places=1)
        quizler = [c for c in cmd["components"] if c["kind"] == "quiz"]
        self.assertEqual(len(quizler), 2)
        self.assertEqual(quizler[0]["weight"], 10.0)

    def test_not_girisi_komutu(self):
        cmd = main.komut_coz("vize 70 quiz 1 85")
        self.assertEqual(cmd["intent"], "set_scores")
        self.assertEqual(len(cmd["score_updates"]), 2)
        self.assertEqual(cmd["score_updates"][0]["kind"], "vize")
        self.assertEqual(cmd["score_updates"][0]["score"], 70.0)
        self.assertEqual(cmd["score_updates"][1]["kind"], "quiz")
        self.assertEqual(cmd["score_updates"][1]["index"], 1)
        self.assertEqual(cmd["score_updates"][1]["score"], 85.0)

    def test_planlayici_komutu_ve_filtre(self):
        cmd = main.komut_coz("bugüne fizik ödevini ekle")
        self.assertEqual(cmd["intent"], "add_task")
        self.assertEqual(cmd["task_date"], date.today().isoformat())
        self.assertIn("fizik", cmd["task_title"].lower())

        fd, db_yolu = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            db = main.Veritabani(db_path=db_yolu)
            bugun = date.today()
            g1 = db.gorev_ekle(bugun.isoformat(), "Algoritma çalış", "Ders", "Yüksek")
            g2 = db.gorev_ekle(bugun.isoformat(), "Quiz tekrar", "Quiz", "Orta")
            self.assertEqual(len(main.gunluk_gorevleri_filtrele(db, bugun, "Tümü")), 2)

            db.gorev_durumu_degistir(g1["id"], True)
            self.assertEqual(len(main.gunluk_gorevleri_filtrele(db, bugun, "Bekleyen")), 1)
            self.assertEqual(len(main.gunluk_gorevleri_filtrele(db, bugun, "Tamamlanan")), 1)

            ilerleme = main.gunluk_ilerleme(db, bugun)
            self.assertEqual(ilerleme["completed"], 1)
            self.assertEqual(ilerleme["total"], 2)
            self.assertEqual(ilerleme["ratio"], 0.5)

            db.gorev_sil(g2["id"])
            self.assertEqual(len(main.gunluk_gorevleri_filtrele(db, bugun)), 1)
        finally:
            if os.path.exists(db_yolu):
                os.remove(db_yolu)


if __name__ == "__main__":
    unittest.main()
