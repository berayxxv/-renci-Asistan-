# Fatma - Tema, Genel Bakis ve Ana Uygulama
"""Genel Bakis (Dashboard): DNO, Sene Sonu, GANO ve bugunun ozeti."""

from datetime import date
from typing import Callable

import customtkinter as ctk

from core.calculator import (
    calculate_cumulative_gpa,
    calculate_term_summaries,
    calculate_yearly_summaries,
)
from core.gazi_rules import GAZI_GRADE_SCALE
from planner.planner_service import PlannerService
from storage.database import DatabaseManager


class DashboardFrame(ctk.CTkFrame):
    """DNO, Sene Sonu, GANO kartlari ve gunluk ozet ekrani."""

    def __init__(
        self,
        master,
        db: DatabaseManager,
        planner_service: PlannerService,
        theme: dict,
        on_navigate: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.planner = planner_service
        self.theme = theme
        self.on_navigate = on_navigate

        self._build_layout()
        self.refresh()

    def _font(self, size: int, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=self.theme["FONT_FAMILY"], size=size, weight=weight)

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Baslik
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Genel Bakış",
            font=self._font(22, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            hdr,
            text="Gazi Üniversitesi dönem sonu, sene sonu, genel not ortalamanız ve bugünkü planınız",
            font=self._font(13),
            text_color=self.theme["TEXT_SECONDARY"],
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # 4 Ust KPI Karti
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for i in range(4):
            kpi_row.grid_columnconfigure(i, weight=1)

        self.kpi_dno_val, self.kpi_dno_sub = self._make_kpi_card(kpi_row, 0, "Son Tamamlanan Dönem (DNO)")
        self.kpi_year_val, self.kpi_year_sub = self._make_kpi_card(kpi_row, 1, "Sene Sonu Ortalaması")
        self.kpi_gano_val, self.kpi_gano_sub = self._make_kpi_card(kpi_row, 2, "Genel Ortalama (GANO)")
        self.kpi_task_val, self.kpi_task_sub = self._make_kpi_card(kpi_row, 3, "Bugünün Görevleri")

        # Orta iki sutun: Donem/Yil ozetleri + Gazi Not Olcegi
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.grid(row=2, column=0, sticky="nsew", pady=(0, 14))
        mid.grid_columnconfigure(0, weight=3)
        mid.grid_columnconfigure(1, weight=2)
        mid.grid_rowconfigure(0, weight=1)

        left_card = ctk.CTkFrame(
            mid,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left_card.grid_columnconfigure(0, weight=1)
        left_card.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            left_card,
            text="Dönem ve Sene Sonu Ortalamaları",
            font=self._font(15, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 6))

        self.summaries_scroll = ctk.CTkScrollableFrame(left_card, fg_color="transparent")
        self.summaries_scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.summaries_scroll.grid_columnconfigure(0, weight=1)

        right_card = ctk.CTkFrame(
            mid,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        right_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            right_card,
            text="Gazi Üniversitesi Not Sistemi",
            font=self._font(15, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))

        scale_box = ctk.CTkFrame(right_card, fg_color="transparent")
        scale_box.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        scale_box.grid_columnconfigure((0, 1, 2, 3), weight=1)

        for idx, band in enumerate(GAZI_GRADE_SCALE):
            bg = self.theme["BG_CARD_ALT"] if idx % 2 == 0 else "transparent"
            row_f = ctk.CTkFrame(scale_box, fg_color=bg, corner_radius=6)
            row_f.grid(row=idx, column=0, columnspan=4, sticky="ew", pady=1)
            row_f.grid_columnconfigure(3, weight=1)

            ctk.CTkLabel(row_f, text=band["letter"], width=38, font=self._font(12, "bold"), text_color=self.theme["ACCENT"]).grid(row=0, column=0, padx=8, pady=2)
            ctk.CTkLabel(row_f, text=f"{band['point']:.2f}", width=44, font=self._font(12), text_color=self.theme["TEXT_PRIMARY"]).grid(row=0, column=1, padx=4)
            ctk.CTkLabel(row_f, text=f"{band['min_score']}-{band['max_score']}", width=60, font=self._font(11), text_color=self.theme["TEXT_SECONDARY"]).grid(row=0, column=2, padx=4)
            ctk.CTkLabel(row_f, text=band["status"], font=self._font(11), text_color=self.theme["TEXT_MUTED"], anchor="e").grid(row=0, column=3, sticky="e", padx=8)

        ctk.CTkLabel(
            right_card,
            text="*DC ve DD koşullu geçer notlardır; dönem/genel ortalamanın en az 2.00 olması gerekir.",
            font=self._font(11),
            text_color=self.theme["TEXT_MUTED"],
            wraplength=320,
            justify="left",
        ).grid(row=2, column=0, sticky="w", padx=16, pady=(4, 12))

        # Alt kart: Bugunun Yapilacaklari onizleme
        bottom_card = ctk.CTkFrame(
            self,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        bottom_card.grid(row=3, column=0, sticky="ew")
        bottom_card.grid_columnconfigure(0, weight=1)

        bot_hdr = ctk.CTkFrame(bottom_card, fg_color="transparent")
        bot_hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        bot_hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            bot_hdr,
            text="Bugünün Yapılacakları",
            font=self._font(15, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, sticky="w")

        btn_grp = ctk.CTkFrame(bot_hdr, fg_color="transparent")
        btn_grp.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            btn_grp,
            text="Dersler & Final Hesapla",
            height=30,
            fg_color=self.theme["BG_CARD_ALT"],
            hover_color=self.theme["ACCENT_SOFT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1, border_color=self.theme["BORDER"],
            font=self._font(12),
            command=lambda: self.on_navigate("courses"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_grp,
            text="Planlayıcıya Git",
            height=30,
            fg_color=self.theme["ACCENT"],
            hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(12, "bold"),
            command=lambda: self.on_navigate("planner"),
        ).pack(side="left")

        self.today_tasks_box = ctk.CTkFrame(bottom_card, fg_color="transparent")
        self.today_tasks_box.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.today_tasks_box.grid_columnconfigure(0, weight=1)

    def _make_kpi_card(self, parent, col: int, title: str) -> tuple[ctk.CTkLabel, ctk.CTkLabel]:
        pad_l = 0 if col == 0 else 6
        pad_r = 0 if col == 3 else 6
        card = ctk.CTkFrame(
            parent,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        card.grid(row=0, column=col, sticky="ew", padx=(pad_l, pad_r))

        ctk.CTkLabel(
            card,
            text=title,
            font=self._font(12),
            text_color=self.theme["TEXT_SECONDARY"],
        ).pack(anchor="w", padx=14, pady=(12, 2))

        val_lbl = ctk.CTkLabel(
            card,
            text="0.00",
            font=self._font(24, "bold"),
            text_color=self.theme["ACCENT"],
        )
        val_lbl.pack(anchor="w", padx=14)

        sub_lbl = ctk.CTkLabel(
            card,
            text="-",
            font=self._font(11),
            text_color=self.theme["TEXT_MUTED"],
        )
        sub_lbl.pack(anchor="w", padx=14, pady=(2, 12))
        return val_lbl, sub_lbl

    def refresh(self) -> None:
        terms = self.db.get_terms()
        all_courses = self.db.get_all_courses()
        term_summaries = calculate_term_summaries(terms, all_courses)
        yearly_summaries = calculate_yearly_summaries(terms, all_courses)
        gano = calculate_cumulative_gpa(all_courses)

        # Son tamamlanmis donem veya mevcut son donem
        completed_terms = [t for t in term_summaries if t["completed_courses"] > 0]
        latest_term = completed_terms[-1] if completed_terms else (term_summaries[-1] if term_summaries else None)
        if latest_term:
            self.kpi_dno_val.configure(text=f"{latest_term['gpa']:.2f}")
            self.kpi_dno_sub.configure(text=f"{latest_term['label']} ({latest_term['total_credits']:g} kredi)")
        else:
            self.kpi_dno_val.configure(text="0.00")
            self.kpi_dno_sub.configure(text="Henüz dönem yok")

        completed_years = [y for y in yearly_summaries if y["completed_courses"] > 0]
        latest_year = completed_years[-1] if completed_years else (yearly_summaries[-1] if yearly_summaries else None)
        if latest_year:
            self.kpi_year_val.configure(text=f"{latest_year['gpa']:.2f}")
            self.kpi_year_sub.configure(text=f"{latest_year['label']}")
        else:
            self.kpi_year_val.configure(text="0.00")
            self.kpi_year_sub.configure(text="Veri bekleniyor")

        self.kpi_gano_val.configure(text=f"{gano['gpa']:.2f}")
        self.kpi_gano_sub.configure(
            text=f"{gano['completed_courses']}/{gano['total_courses']} ders · {gano['total_credits']:g} kredi"
        )

        prog = self.planner.get_daily_progress(date.today())
        self.kpi_task_val.configure(text=f"{prog['completed']}/{prog['total']}")
        pct = int(prog["ratio"] * 100)
        self.kpi_task_sub.configure(text=f"Bugünkü ilerleme %{pct}")

        # Donem & Yil ozet listesi
        for w in self.summaries_scroll.winfo_children():
            w.destroy()

        row = 0
        for ys in yearly_summaries:
            card = ctk.CTkFrame(self.summaries_scroll, fg_color=self.theme["ACCENT_SOFT"], corner_radius=8)
            card.grid(row=row, column=0, sticky="ew", padx=6, pady=(6, 3))
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                card,
                text=f"{ys['label']}   —   {ys['total_credits']:g} kredi",
                font=self._font(12, "bold"),
                text_color=self.theme["TEXT_PRIMARY"],
            ).grid(row=0, column=0, sticky="w", padx=12, pady=7)
            ctk.CTkLabel(
                card,
                text=f"{ys['gpa']:.2f}",
                font=self._font(14, "bold"),
                text_color=self.theme["ACCENT"],
            ).grid(row=0, column=1, sticky="e", padx=12, pady=7)
            row += 1

            matching_terms = [
                ts for ts in term_summaries
                if ts["term"].year_number == ys["year_number"] and ts["term"].academic_year == ys["academic_year"]
            ]
            for ts in matching_terms:
                sub = ctk.CTkFrame(self.summaries_scroll, fg_color=self.theme["BG_CARD_ALT"], corner_radius=8)
                sub.grid(row=row, column=0, sticky="ew", padx=(20, 6), pady=2)
                sub.grid_columnconfigure(0, weight=1)
                status = (
                    f"{ts['completed_courses']}/{ts['total_courses']} ders tamam"
                    if ts["total_courses"] > 0
                    else "Ders yok"
                )
                ctk.CTkLabel(
                    sub,
                    text=f"{ts['term'].semester_name} Dönemi (DNO)  ·  {status}",
                    font=self._font(12),
                    text_color=self.theme["TEXT_SECONDARY"],
                ).grid(row=0, column=0, sticky="w", padx=10, pady=6)
                ctk.CTkLabel(
                    sub,
                    text=f"{ts['gpa']:.2f}" if ts["completed_courses"] > 0 else "Devam",
                    font=self._font(13, "bold"),
                    text_color=self.theme["TEXT_PRIMARY"],
                ).grid(row=0, column=1, sticky="e", padx=10, pady=6)
                row += 1

        # Bugunun gorev onizlemesi
        for w in self.today_tasks_box.winfo_children():
            w.destroy()

        today_tasks = self.planner.get_daily_tasks(date.today())[:4]
        if not today_tasks:
            ctk.CTkLabel(
                self.today_tasks_box,
                text="Bugün için planlanmış görev bulunmuyor.",
                font=self._font(12),
                text_color=self.theme["TEXT_MUTED"],
            ).grid(row=0, column=0, sticky="w", pady=6)
            return

        for idx, t in enumerate(today_tasks):
            prefix = "[✓]" if t.is_done else "[  ]"
            color = self.theme["TEXT_MUTED"] if t.is_done else self.theme["TEXT_PRIMARY"]
            ctk.CTkLabel(
                self.today_tasks_box,
                text=f"{prefix}  {t.title}   ({t.category} · {t.priority})",
                font=self._font(12),
                text_color=color,
                anchor="w",
            ).grid(row=idx, column=0, sticky="ew", pady=2)
