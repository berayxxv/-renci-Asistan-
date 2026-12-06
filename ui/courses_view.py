# Selen - Dersler, Sesli Giris ve Final Hedef Ekrani
"""Ders yonetimi, sesli quiz/sinav tanimlama ve final hedef hesaplama arayuzu."""

from datetime import date
from typing import Callable, Optional

import customtkinter as ctk

from core.calculator import calculate_required_final, evaluate_course
from storage.curricula import CURRICULA
from storage.database import DatabaseManager
from storage.models import Course, ExamComponent, Term
from voice.command_parser import parse_voice_command
from voice.speech_engine import VoiceListener

KIND_TO_LABEL = {
    "quiz": "Quiz",
    "vize": "Vize",
    "odev": "Ödev",
    "lab": "Lab",
    "final": "Final",
}
LABEL_TO_KIND = {v: k for k, v in KIND_TO_LABEL.items()}


class CoursesFrame(ctk.CTkFrame):
    """Dersler, not kalemleri, sesli komut ve final hedef hesaplama ekrani."""

    def __init__(
        self,
        master,
        db: DatabaseManager,
        voice_listener: VoiceListener,
        theme: dict,
        on_data_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.voice = voice_listener
        self.theme = theme
        self.on_data_changed = on_data_changed

        self.terms: list[Term] = []
        self.selected_term_id: Optional[int] = None
        self.selected_course_id: Optional[int] = None
        self.component_rows: list[dict] = []
        self._is_listening = False

        self._build_layout()
        self.refresh()

    def _font(self, size: int, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=self.theme["FONT_FAMILY"], size=size, weight=weight)

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=310)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- Sol Panel: Donem ve Ders Listesi ----
        left_panel = ctk.CTkFrame(
            self,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(2, weight=1)

        term_top = ctk.CTkFrame(left_panel, fg_color="transparent")
        term_top.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        term_top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            term_top,
            text="Dönem & Dersler",
            font=self._font(16, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        self.curriculum_badge_lbl = ctk.CTkLabel(
            term_top,
            text="Müfredat: Özelleştirilmiş",
            font=self._font(11),
            text_color=self.theme["ACCENT"],
        )
        self.curriculum_badge_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            term_top,
            text="+ Dönem",
            width=74, height=28,
            fg_color=self.theme["BG_CARD_ALT"],
            hover_color=self.theme["ACCENT_SOFT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1, border_color=self.theme["BORDER"],
            font=self._font(12),
            command=self._open_add_term_dialog,
        ).grid(row=0, column=1, sticky="e")

        self.term_menu = ctk.CTkOptionMenu(
            left_panel,
            values=["Dönem yok"],
            command=self._on_term_selected,
            fg_color=self.theme["BG_CARD_ALT"],
            button_color=self.theme["ACCENT"],
            text_color=self.theme["TEXT_PRIMARY"],
            font=self._font(12, "bold"),
        )
        self.term_menu.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.courses_scroll = ctk.CTkScrollableFrame(
            left_panel,
            fg_color="transparent",
        )
        self.courses_scroll.grid(row=2, column=0, sticky="nsew", padx=6, pady=(0, 6))
        self.courses_scroll.grid_columnconfigure(0, weight=1)

        left_actions = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_actions.grid(row=3, column=0, sticky="ew", padx=12, pady=(4, 12))
        left_actions.grid_columnconfigure(0, weight=1)
        left_actions.grid_columnconfigure(1, weight=1)
        left_actions.grid_columnconfigure(2, weight=1)

        ctk.CTkButton(
            left_actions,
            text="+ Ekle",
            height=34,
            fg_color=self.theme["ACCENT"],
            hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(12, "bold"),
            command=self._open_add_course_dialog,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 3))

        ctk.CTkButton(
            left_actions,
            text="Düzenle",
            height=34,
            fg_color=self.theme["BG_CARD_ALT"],
            hover_color=self.theme["ACCENT_SOFT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1,
            border_color=self.theme["BORDER"],
            font=self._font(12),
            command=self._open_edit_course_dialog,
        ).grid(row=0, column=1, sticky="ew", padx=3)

        ctk.CTkButton(
            left_actions,
            text="Sil",
            height=34,
            fg_color="transparent",
            hover_color=self.theme["DANGER_BG"],
            border_width=1,
            border_color=self.theme["DANGER"],
            text_color=self.theme["DANGER"],
            font=self._font(12),
            command=self._delete_selected_course,
        ).grid(row=0, column=2, sticky="ew", padx=(3, 0))

        # ---- Sag Panel: Ders Detaylari, Sesli Giris ve Final Hedefi ----
        right_panel = ctk.CTkScrollableFrame(self, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.grid_columnconfigure(0, weight=1)

        # Ders baslik karti
        header_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        header_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_card.grid_columnconfigure(0, weight=1)

        self.course_title_lbl = ctk.CTkLabel(
            header_card,
            text="Ders Seçin",
            font=self._font(20, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        )
        self.course_title_lbl.grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))

        self.course_meta_lbl = ctk.CTkLabel(
            header_card,
            text="",
            font=self._font(13),
            text_color=self.theme["TEXT_SECONDARY"],
        )
        self.course_meta_lbl.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))

        self.course_badge_lbl = ctk.CTkLabel(
            header_card,
            text="-",
            font=self._font(14, "bold"),
            fg_color=self.theme["ACCENT_SOFT"],
            text_color=self.theme["TEXT_PRIMARY"],
            corner_radius=8,
            padx=12, pady=6,
        )
        self.course_badge_lbl.grid(row=0, column=1, rowspan=2, padx=16, pady=12)

        # 1. Sesli Komut & Hizli Giris Cubugu
        voice_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        voice_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        voice_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            voice_card,
            text="Sesli Komut / Hızlı Sınav & Not Girişi",
            font=self._font(14, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 6))

        self.voice_btn = ctk.CTkButton(
            voice_card,
            text="Sesle Söyle (5 sn)",
            width=145, height=36,
            fg_color=self.theme["ACCENT"],
            hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(12, "bold"),
            command=self._start_voice_listening,
        )
        self.voice_btn.grid(row=1, column=0, padx=(16, 8), pady=(0, 6))

        self.command_entry = ctk.CTkEntry(
            voice_card,
            placeholder_text="Örn: 2 quiz 1 vize 1 final var  |  vize 70 quiz 1 85  |  bugüne fizik ödevini ekle",
            height=36,
            fg_color=self.theme["BG_INPUT"],
            border_color=self.theme["BORDER"],
            font=self._font(12),
        )
        self.command_entry.grid(row=1, column=1, sticky="ew", padx=4, pady=(0, 6))
        self.command_entry.bind("<Return>", lambda _e: self._apply_command_text(self.command_entry.get()))

        ctk.CTkButton(
            voice_card,
            text="Uygula",
            width=84, height=36,
            fg_color=self.theme["BG_CARD_ALT"],
            hover_color=self.theme["ACCENT_SOFT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1, border_color=self.theme["BORDER"],
            font=self._font(12, "bold"),
            command=lambda: self._apply_command_text(self.command_entry.get()),
        ).grid(row=1, column=2, padx=(4, 16), pady=(0, 6))

        self.voice_status_lbl = ctk.CTkLabel(
            voice_card,
            text="İpucu: Mikrofona konuşarak veya metin yazarak quiz/sınav sayısını ve notları hızla tanımlayabilirsiniz.",
            font=self._font(11),
            text_color=self.theme["TEXT_SECONDARY"],
            anchor="w",
        )
        self.voice_status_lbl.grid(row=2, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 10))

        # 2. Sinav & Quiz Bilesenleri Editoru
        comp_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        comp_card.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        comp_card.grid_columnconfigure(0, weight=1)

        comp_top = ctk.CTkFrame(comp_card, fg_color="transparent")
        comp_top.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        comp_top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            comp_top,
            text="Sınav, Quiz ve Ödev Kalemleri",
            font=self._font(14, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        self.weight_status_lbl = ctk.CTkLabel(
            comp_top,
            text="Toplam Ağırlık: %0",
            font=self._font(12, "bold"),
            text_color=self.theme["TEXT_SECONDARY"],
        )
        self.weight_status_lbl.grid(row=0, column=1, sticky="e")

        # Tablo basliklari
        cols_hdr = ctk.CTkFrame(comp_card, fg_color="transparent")
        cols_hdr.grid(row=1, column=0, sticky="ew", padx=16, pady=(2, 2))
        cols_hdr.grid_columnconfigure(1, weight=1)
        for col_idx, (lbl, w) in enumerate([("Tür", 95), ("Ad", 160), ("Ağırlık (%)", 90), ("Puan (0-100)", 100), ("", 32)]):
            ctk.CTkLabel(
                cols_hdr,
                text=lbl,
                width=w if col_idx != 1 else 0,
                font=self._font(11, "bold"),
                text_color=self.theme["TEXT_MUTED"],
                anchor="w",
            ).grid(row=0, column=col_idx, sticky="w" if col_idx != 1 else "ew", padx=4)

        self.comp_rows_frame = ctk.CTkFrame(comp_card, fg_color="transparent")
        self.comp_rows_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=4)
        self.comp_rows_frame.grid_columnconfigure(0, weight=1)

        comp_btns = ctk.CTkFrame(comp_card, fg_color="transparent")
        comp_btns.grid(row=3, column=0, sticky="ew", padx=16, pady=(6, 12))
        comp_btns.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            comp_btns,
            text="+ Kalem Ekle",
            width=110, height=32,
            fg_color=self.theme["BG_CARD_ALT"],
            hover_color=self.theme["ACCENT_SOFT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1, border_color=self.theme["BORDER"],
            font=self._font(12),
            command=self._add_empty_component_row,
        ).pack(side="left")

        ctk.CTkButton(
            comp_btns,
            text="Notları Kaydet ve Hesapla",
            width=185, height=32,
            fg_color=self.theme["ACCENT"],
            hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(12, "bold"),
            command=self._save_components,
        ).pack(side="right")

        # 3. Finalde Alinmasi Gereken Notlar Karti
        target_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        target_card.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        target_card.grid_columnconfigure(0, weight=1)

        target_top = ctk.CTkFrame(target_card, fg_color="transparent")
        target_top.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        target_top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            target_top,
            text="Final Hedef Not Hesaplayıcı (Gazi Üniversitesi)",
            font=self._font(14, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        custom_box = ctk.CTkFrame(target_top, fg_color="transparent")
        custom_box.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            custom_box,
            text="Hedef Puan:",
            font=self._font(12),
            text_color=self.theme["TEXT_SECONDARY"],
        ).pack(side="left", padx=(0, 6))

        self.custom_target_entry = ctk.CTkEntry(
            custom_box,
            placeholder_text="ör. 75",
            width=68, height=28,
            fg_color=self.theme["BG_INPUT"],
            border_color=self.theme["BORDER"],
            font=self._font(12),
        )
        self.custom_target_entry.pack(side="left")
        self.custom_target_entry.bind("<KeyRelease>", lambda _e: self._render_final_targets())

        self.target_summary_lbl = ctk.CTkLabel(
            target_card,
            text="",
            font=self._font(12),
            text_color=self.theme["TEXT_SECONDARY"],
            anchor="w",
        )
        self.target_summary_lbl.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 6))

        self.target_grid_frame = ctk.CTkFrame(target_card, fg_color="transparent")
        self.target_grid_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

    # ---- Veri Yukleme & Secim ----

    def refresh(self) -> None:
        active_key = self.db.get_setting("active_curriculum", "custom") or "custom"
        active_name = CURRICULA.get(active_key, {}).get("name", "Özelleştirilmiş")
        self.curriculum_badge_lbl.configure(text=f"Müfredat: {active_name}")

        self.terms = self.db.get_terms()
        if not self.terms:
            self.term_menu.configure(values=["Dönem yok"])
            self.term_menu.set("Dönem yok")
            self.selected_term_id = None
            self.selected_course_id = None
            self._render_course_list([])
            self._render_selected_course(None)
            return

        labels = [t.label for t in self.terms]
        self.term_menu.configure(values=labels)

        if self.selected_term_id is None or not any(t.id == self.selected_term_id for t in self.terms):
            self.selected_term_id = self.terms[0].id

        active_term = next(t for t in self.terms if t.id == self.selected_term_id)
        self.term_menu.set(active_term.label)

        courses = self.db.get_courses_by_term(self.selected_term_id)
        self._render_course_list(courses)

        if courses and (self.selected_course_id is None or not any(c.id == self.selected_course_id for c in courses)):
            self.selected_course_id = courses[0].id
        elif not courses:
            self.selected_course_id = None

        selected_course = self.db.get_course(self.selected_course_id) if self.selected_course_id else None
        self._render_selected_course(selected_course)

    def _on_term_selected(self, label: str) -> None:
        for t in self.terms:
            if t.label == label:
                self.selected_term_id = t.id
                self.selected_course_id = None
                break
        self.refresh()

    def _select_course(self, course_id: int) -> None:
        self.selected_course_id = course_id
        self.refresh()

    def _render_course_list(self, courses: list[Course]) -> None:
        for w in self.courses_scroll.winfo_children():
            w.destroy()

        if not courses:
            ctk.CTkLabel(
                self.courses_scroll,
                text="Bu dönemde henüz ders yok.",
                font=self._font(12),
                text_color=self.theme["TEXT_MUTED"],
            ).grid(row=0, column=0, pady=24)
            return

        for idx, course in enumerate(courses):
            is_active = course.id == self.selected_course_id
            ev = evaluate_course(course)
            bg = self.theme["ACCENT_SOFT"] if is_active else self.theme["BG_CARD_ALT"]
            border = self.theme["ACCENT"] if is_active else self.theme["BORDER"]

            card = ctk.CTkFrame(
                self.courses_scroll,
                fg_color=bg,
                border_width=1,
                border_color=border,
                corner_radius=10,
            )
            card.grid(row=idx, column=0, sticky="ew", pady=4, padx=4)
            card.grid_columnconfigure(0, weight=1)

            right_pill = ev["letter"] if ev["is_complete"] else (
                f"%{int(ev['entered_weight'])}" if ev["entered_weight"] > 0 else "Yeni"
            )

            btn = ctk.CTkButton(
                card,
                text=f"{course.code} · {course.name}\n{course.credits:g} Kredi   |   Durum: {right_pill}",
                anchor="w",
                fg_color="transparent",
                hover_color=self.theme["ACCENT_SOFT"],
                text_color=self.theme["TEXT_PRIMARY"],
                font=self._font(12, "bold" if is_active else "normal"),
                command=lambda cid=course.id: self._select_course(cid),
            )
            btn.grid(row=0, column=0, sticky="ew", padx=4, pady=4)

    def _render_selected_course(self, course: Optional[Course]) -> None:
        for w in self.comp_rows_frame.winfo_children():
            w.destroy()
        self.component_rows.clear()

        if course is None:
            self.course_title_lbl.configure(text="Ders Seçin veya Ekleyin")
            self.course_meta_lbl.configure(text="Sol panelden bir ders seçerek sınav/quiz ve final hedeflerini yönetebilirsiniz.")
            self.course_badge_lbl.configure(text="-")
            self.weight_status_lbl.configure(text="Toplam Ağırlık: %0")
            self._render_final_targets()
            return

        ev = evaluate_course(course)
        self.course_title_lbl.configure(text=f"{course.code} — {course.name}")
        avg_text = f"Mevcut Ağırlıklı Ort: {ev['current_average']}" if ev["current_average"] is not None else "Henüz not girilmedi"
        self.course_meta_lbl.configure(text=f"Kredi: {course.credits:g} AKTS   ·   {avg_text}")

        if ev["is_complete"]:
            self.course_badge_lbl.configure(text=f"{ev['letter']} ({ev['final_score']})")
        else:
            self.course_badge_lbl.configure(text=f"Toplanan: {ev['earned_points']} puan")

        for comp in course.components:
            self._append_component_row(comp.kind, comp.title, comp.weight, comp.score)

        self._update_weight_indicator()
        self._render_final_targets()

    def _append_component_row(
        self,
        kind: str = "quiz",
        title: str = "Quiz",
        weight: float = 10.0,
        score: Optional[float] = None,
    ) -> None:
        row_idx = len(self.component_rows)
        row_frame = ctk.CTkFrame(self.comp_rows_frame, fg_color="transparent")
        row_frame.grid(row=row_idx, column=0, sticky="ew", pady=3)
        row_frame.grid_columnconfigure(1, weight=1)

        kind_menu = ctk.CTkOptionMenu(
            row_frame,
            values=list(KIND_TO_LABEL.values()),
            width=95, height=30,
            fg_color=self.theme["BG_CARD_ALT"],
            button_color=self.theme["ACCENT"],
            text_color=self.theme["TEXT_PRIMARY"],
            font=self._font(12),
        )
        kind_menu.set(KIND_TO_LABEL.get(kind, "Quiz"))
        kind_menu.grid(row=0, column=0, padx=4)

        title_entry = ctk.CTkEntry(
            row_frame,
            height=30,
            fg_color=self.theme["BG_INPUT"],
            border_color=self.theme["BORDER"],
            font=self._font(12),
        )
        title_entry.insert(0, title)
        title_entry.grid(row=0, column=1, sticky="ew", padx=4)

        weight_entry = ctk.CTkEntry(
            row_frame,
            width=90, height=30,
            fg_color=self.theme["BG_INPUT"],
            border_color=self.theme["BORDER"],
            font=self._font(12),
        )
        weight_entry.insert(0, f"{weight:g}")
        weight_entry.grid(row=0, column=2, padx=4)
        weight_entry.bind("<KeyRelease>", lambda _e: self._update_weight_indicator())

        score_entry = ctk.CTkEntry(
            row_frame,
            width=100, height=30,
            placeholder_text="Girilmedi",
            fg_color=self.theme["BG_INPUT"],
            border_color=self.theme["BORDER"],
            font=self._font(12),
        )
        if score is not None:
            score_entry.insert(0, f"{score:g}")
        score_entry.grid(row=0, column=3, padx=4)

        row_data = {
            "frame": row_frame,
            "kind_menu": kind_menu,
            "title_entry": title_entry,
            "weight_entry": weight_entry,
            "score_entry": score_entry,
        }

        del_btn = ctk.CTkButton(
            row_frame,
            text="×",
            width=32, height=30,
            fg_color="transparent",
            hover_color=self.theme["DANGER_BG"],
            text_color=self.theme["DANGER"],
            font=self._font(15, "bold"),
            command=lambda rd=row_data: self._remove_component_row(rd),
        )
        del_btn.grid(row=0, column=4, padx=4)
        self.component_rows.append(row_data)

    def _add_empty_component_row(self) -> None:
        if self.selected_course_id is None:
            return
        self._append_component_row("quiz", f"Quiz {len(self.component_rows) + 1}", 10.0, None)
        self._update_weight_indicator()

    def _remove_component_row(self, row_data: dict) -> None:
        if row_data in self.component_rows:
            self.component_rows.remove(row_data)
            row_data["frame"].destroy()
            self._update_weight_indicator()

    def _collect_components_from_rows(self) -> list[ExamComponent]:
        collected: list[ExamComponent] = []
        cid = self.selected_course_id or 0
        for r in self.component_rows:
            kind = LABEL_TO_KIND.get(r["kind_menu"].get(), "quiz")
            title = r["title_entry"].get().strip() or KIND_TO_LABEL[kind]
            try:
                weight = float(r["weight_entry"].get().replace(",", ".").strip() or 0)
            except ValueError:
                weight = 0.0
            raw_score = r["score_entry"].get().replace(",", ".").strip()
            score: Optional[float] = None
            if raw_score != "":
                try:
                    score = max(0.0, min(100.0, float(raw_score)))
                except ValueError:
                    score = None
            collected.append(ExamComponent(id=None, course_id=cid, kind=kind, title=title, weight=weight, score=score))
        return collected

    def _update_weight_indicator(self) -> None:
        comps = self._collect_components_from_rows()
        total = round(sum(c.weight for c in comps), 2)
        if abs(total - 100.0) <= 0.01:
            self.weight_status_lbl.configure(text=f"Toplam Ağırlık: %{total:g} (Tam)", text_color=self.theme["SUCCESS"])
        else:
            self.weight_status_lbl.configure(
                text=f"Toplam Ağırlık: %{total:g} (100 olmalı)",
                text_color=self.theme["WARNING"],
            )

    def _save_components(self) -> None:
        if self.selected_course_id is None:
            return
        comps = self._collect_components_from_rows()
        self.db.replace_components(self.selected_course_id, comps)
        self.refresh()
        if self.on_data_changed:
            self.on_data_changed()

    # ---- Final Hedef Tablosu ----

    def _render_final_targets(self) -> None:
        for w in self.target_grid_frame.winfo_children():
            w.destroy()

        if self.selected_course_id is None:
            self.target_summary_lbl.configure(text="Final hedef hesaplaması için bir ders seçin.")
            return

        course = self.db.get_course(self.selected_course_id)
        if course is None:
            return

        custom_val: Optional[float] = None
        raw_custom = self.custom_target_entry.get().replace(",", ".").strip()
        if raw_custom:
            try:
                custom_val = max(0.0, min(100.0, float(raw_custom)))
            except ValueError:
                custom_val = None

        calc = calculate_required_final(course.components, custom_target=custom_val)
        if not calc["has_final"]:
            self.target_summary_lbl.configure(
                text="Bu derste henüz 'Final' kalemi tanımlı değil. Yukarıdan Final kalemi ekleyin."
            )
            return

        msg = (
            f"Final Ağırlığı: %{calc['final_weight']:g}   ·   "
            f"Şu Ana Kadar Toplanan Puan: {calc['earned_points']} / 100"
        )
        if calc["missing_non_final_weight"] > 0:
            msg += f"   (Not: %{calc['missing_non_final_weight']:g} ağırlıklı ara not henüz girilmemiş)"
        self.target_summary_lbl.configure(text=msg)

        # Ozel hedef sonucu varsa ustte goster
        row_offset = 0
        if calc["custom_result"] is not None:
            cr = calc["custom_result"]
            fg, bg = self._status_colors(cr["status"])
            banner = ctk.CTkFrame(self.target_grid_frame, fg_color=bg, corner_radius=8)
            banner.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 8))
            ctk.CTkLabel(
                banner,
                text=(
                    f"Hedef {cr['target_score']:g} ({cr['letter']}) için Finalden Gereken Minimum Not: "
                    f"{cr['required_final']}  —  [{cr['status']}]"
                ),
                font=self._font(12, "bold"),
                text_color=fg,
            ).pack(padx=12, pady=8, anchor="w")
            row_offset = 1

        for idx, t in enumerate(calc["targets"]):
            col = idx % 4
            row = row_offset + (idx // 4)
            self.target_grid_frame.grid_columnconfigure(col, weight=1)

            fg, bg = self._status_colors(t["status"])
            card = ctk.CTkFrame(
                self.target_grid_frame,
                fg_color=self.theme["BG_CARD_ALT"],
                border_width=1,
                border_color=self.theme["BORDER"],
                corner_radius=10,
            )
            card.grid(row=row, column=col, sticky="ew", padx=4, pady=4)

            ctk.CTkLabel(
                card,
                text=f"{t['letter']}  (≥ {t['min_total']})",
                font=self._font(13, "bold"),
                text_color=self.theme["TEXT_PRIMARY"],
            ).pack(anchor="w", padx=10, pady=(8, 2))

            need_txt = "0 (Garanti)" if t["status"] == "Garanti" else f"{t['required_final']:g}"
            ctk.CTkLabel(
                card,
                text=f"Final: {need_txt}",
                font=self._font(14, "bold"),
                text_color=fg,
            ).pack(anchor="w", padx=10)

            ctk.CTkLabel(
                card,
                text=t["status"],
                font=self._font(11),
                fg_color=bg,
                text_color=fg,
                corner_radius=6,
                padx=6, pady=1,
            ).pack(anchor="w", padx=10, pady=(4, 8))

    def _status_colors(self, status: str) -> tuple:
        if status in ("Garanti", "Ulaşılabilir"):
            return self.theme["SUCCESS"], self.theme["SUCCESS_BG"]
        if status == "Zorlayıcı":
            return self.theme["WARNING"], self.theme["WARNING_BG"]
        return self.theme["DANGER"], self.theme["DANGER_BG"]

    # ---- Sesli Komut Isleme ----

    def _start_voice_listening(self) -> None:
        if self._is_listening:
            return
        ok, msg = self.voice.is_available()
        if not ok:
            self.voice_status_lbl.configure(text=f"Mikrofon kullanılamıyor: {msg}", text_color=self.theme["WARNING"])
            return

        self._is_listening = True
        self.voice_btn.configure(state="disabled", text="Dinleniyor...")
        self.voice_listener_run()

    def voice_listener_run(self) -> None:
        self.voice.listen_async(
            on_success=lambda txt: self.after(0, lambda: self._on_voice_success(txt)),
            on_error=lambda err: self.after(0, lambda: self._on_voice_error(err)),
            on_status=lambda st: self.after(0, lambda: self.voice_status_lbl.configure(
                text=st, text_color=self.theme["ACCENT"]
            )),
            duration_sec=5.0,
        )

    def _on_voice_success(self, text: str) -> None:
        self._is_listening = False
        self.voice_btn.configure(state="normal", text="Sesle Söyle (5 sn)")
        self.command_entry.delete(0, "end")
        self.command_entry.insert(0, text)
        self._apply_command_text(text)

    def _on_voice_error(self, err: str) -> None:
        self._is_listening = False
        self.voice_btn.configure(state="normal", text="Sesle Söyle (5 sn)")
        self.voice_status_lbl.configure(text=err, text_color=self.theme["DANGER"])

    def _apply_command_text(self, text: str) -> None:
        parsed = parse_voice_command(text)
        if parsed.intent == "unknown":
            self.voice_status_lbl.configure(text=parsed.summary, text_color=self.theme["WARNING"])
            return

        if parsed.intent == "add_task":
            day = parsed.task_date or date.today().isoformat()
            self.db.add_task(day, parsed.task_title or text, category="Ders", priority="Orta", course_id=self.selected_course_id)
            self.voice_status_lbl.configure(text=f"Planlayıcıya eklendi: {parsed.summary}", text_color=self.theme["SUCCESS"])
            if self.on_data_changed:
                self.on_data_changed()
            return

        target_course = None
        if parsed.course_name:
            target_course = self.db.find_course_by_name(parsed.course_name)
        if target_course is None and self.selected_course_id is not None:
            target_course = self.db.get_course(self.selected_course_id)

        if target_course is None:
            self.voice_status_lbl.configure(
                text="Önce bir ders seçin veya komutta ders adını belirtin.",
                text_color=self.theme["WARNING"],
            )
            return

        if parsed.intent == "set_structure":
            self.db.replace_components(target_course.id, parsed.components)
            self.selected_term_id = target_course.term_id
            self.selected_course_id = target_course.id
            self.voice_status_lbl.configure(
                text=f"Uygulandı ({target_course.name}): {parsed.summary}",
                text_color=self.theme["SUCCESS"],
            )
            self.refresh()
            if self.on_data_changed:
                self.on_data_changed()
            return

        if parsed.intent == "set_scores":
            comps = list(target_course.components)
            if not comps:
                self.voice_status_lbl.configure(
                    text=f"{target_course.name} için önce quiz/sınav yapısını oluşturun.",
                    text_color=self.theme["WARNING"],
                )
                return

            updated_count = 0
            for upd in parsed.score_updates:
                same_kind = [c for c in comps if c.kind == upd["kind"]]
                idx = upd["index"] - 1
                if 0 <= idx < len(same_kind):
                    comp = same_kind[idx]
                    self.db.update_component_score(comp.id, upd["score"])
                    updated_count += 1

            self.selected_term_id = target_course.term_id
            self.selected_course_id = target_course.id
            if updated_count == 0:
                self.voice_status_lbl.configure(
                    text="Belirtilen sınav/quiz kalemi bu derste bulunamadı.",
                    text_color=self.theme["WARNING"],
                )
            else:
                self.voice_status_lbl.configure(
                    text=f"Kaydedildi: {parsed.summary}",
                    text_color=self.theme["SUCCESS"],
                )
            self.refresh()
            if self.on_data_changed:
                self.on_data_changed()

    # ---- Donem ve Ders Ekleme Diyaloglari ----

    def _open_add_term_dialog(self) -> None:
        win = ctk.CTkToplevel(self)
        win.title("Yeni Dönem Ekle")
        win.geometry("340x250")
        win.grab_set()

        ctk.CTkLabel(win, text="Sınıf (1-4):", font=self._font(12)).pack(anchor="w", padx=18, pady=(14, 2))
        year_menu = ctk.CTkOptionMenu(win, values=["1", "2", "3", "4"])
        year_menu.set("2")
        year_menu.pack(fill="x", padx=18)

        ctk.CTkLabel(win, text="Dönem:", font=self._font(12)).pack(anchor="w", padx=18, pady=(10, 2))
        sem_menu = ctk.CTkOptionMenu(win, values=["Güz", "Bahar", "Yaz"])
        sem_menu.set("Bahar")
        sem_menu.pack(fill="x", padx=18)

        ctk.CTkLabel(win, text="Akademik Yıl:", font=self._font(12)).pack(anchor="w", padx=18, pady=(10, 2))
        acad_entry = ctk.CTkEntry(win)
        acad_entry.insert(0, "2025-2026")
        acad_entry.pack(fill="x", padx=18)

        def _submit() -> None:
            term = self.db.add_term(int(year_menu.get()), sem_menu.get(), acad_entry.get().strip() or "2025-2026")
            self.selected_term_id = term.id
            self.selected_course_id = None
            win.destroy()
            self.refresh()
            if self.on_data_changed:
                self.on_data_changed()

        ctk.CTkButton(win, text="Dönemi Ekle", fg_color=self.theme["ACCENT"], command=_submit).pack(pady=16)

    def _open_add_course_dialog(self) -> None:
        if self.selected_term_id is None:
            return
        win = ctk.CTkToplevel(self)
        win.title("Yeni Ders Ekle")
        win.geometry("360x265")
        win.grab_set()

        ctk.CTkLabel(win, text="Ders Kodu (örn. BM205):", font=self._font(12)).pack(anchor="w", padx=18, pady=(14, 2))
        code_entry = ctk.CTkEntry(win, placeholder_text="BM205")
        code_entry.pack(fill="x", padx=18)

        ctk.CTkLabel(win, text="Ders Adı:", font=self._font(12)).pack(anchor="w", padx=18, pady=(10, 2))
        name_entry = ctk.CTkEntry(win, placeholder_text="Veritabanı Yönetim Sistemleri")
        name_entry.pack(fill="x", padx=18)

        ctk.CTkLabel(win, text="Kredi / AKTS:", font=self._font(12)).pack(anchor="w", padx=18, pady=(10, 2))
        cred_entry = ctk.CTkEntry(win)
        cred_entry.insert(0, "4")
        cred_entry.pack(fill="x", padx=18)

        def _submit() -> None:
            name = name_entry.get().strip()
            if not name:
                return
            code = code_entry.get().strip() or "DERS"
            try:
                credits = max(0.5, float(cred_entry.get().replace(",", ".").strip() or 3))
            except ValueError:
                credits = 3.0
            course = self.db.add_course(self.selected_term_id, code, name, credits)
            # Varsayilan baslangic yapisi
            self.db.replace_components(course.id, [
                {"kind": "vize", "title": "Vize", "weight": 40, "score": None},
                {"kind": "final", "title": "Final", "weight": 60, "score": None},
            ])
            self.selected_course_id = course.id
            win.destroy()
            self.refresh()
            if self.on_data_changed:
                self.on_data_changed()

        ctk.CTkButton(win, text="Dersi Kaydet", fg_color=self.theme["ACCENT"], command=_submit).pack(pady=16)

    def _open_edit_course_dialog(self) -> None:
        if self.selected_course_id is None:
            return
        course = self.db.get_course(self.selected_course_id)
        if course is None:
            return

        win = ctk.CTkToplevel(self)
        win.title("Dersi Düzenle")
        win.geometry("360x265")
        win.grab_set()

        ctk.CTkLabel(win, text="Ders Kodu:", font=self._font(12)).pack(anchor="w", padx=18, pady=(14, 2))
        code_entry = ctk.CTkEntry(win)
        code_entry.insert(0, course.code)
        code_entry.pack(fill="x", padx=18)

        ctk.CTkLabel(win, text="Ders Adı:", font=self._font(12)).pack(anchor="w", padx=18, pady=(10, 2))
        name_entry = ctk.CTkEntry(win)
        name_entry.insert(0, course.name)
        name_entry.pack(fill="x", padx=18)

        ctk.CTkLabel(win, text="Kredi / AKTS:", font=self._font(12)).pack(anchor="w", padx=18, pady=(10, 2))
        cred_entry = ctk.CTkEntry(win)
        cred_entry.insert(0, f"{course.credits:g}")
        cred_entry.pack(fill="x", padx=18)

        def _submit() -> None:
            name = name_entry.get().strip()
            if not name:
                return
            code = code_entry.get().strip() or course.code
            try:
                credits = max(0.5, float(cred_entry.get().replace(",", ".").strip() or course.credits))
            except ValueError:
                credits = course.credits
            self.db.update_course(course.id, code, name, credits)
            win.destroy()
            self.refresh()
            if self.on_data_changed:
                self.on_data_changed()

        ctk.CTkButton(win, text="Değişiklikleri Kaydet", fg_color=self.theme["ACCENT"], command=_submit).pack(pady=16)

    def _delete_selected_course(self) -> None:
        if self.selected_course_id is None:
            return
        self.db.delete_course(self.selected_course_id)
        self.selected_course_id = None
        self.refresh()
        if self.on_data_changed:
            self.on_data_changed()
