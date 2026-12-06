# Geliştirici: Yağmur
"""Gunluk planlayici ekrani (CustomTkinter)."""

from datetime import date, timedelta
from typing import Callable, Optional

import customtkinter as ctk

from planner.planner_service import PlannerService

TURKISH_MONTHS = (
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)
TURKISH_DAYS = (
    "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar",
)


def format_turkish_date(day: date) -> str:
    return f"{day.day} {TURKISH_MONTHS[day.month]} {day.year}, {TURKISH_DAYS[day.weekday()]}"


class PlannerFrame(ctk.CTkFrame):
    """Gunluk yapilacaklar listesi ve ilerleme ozeti ekrani."""

    def __init__(
        self,
        master,
        planner_service: PlannerService,
        theme: dict,
        on_data_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.service = planner_service
        self.theme = theme
        self.on_data_changed = on_data_changed
        self.current_date = date.today()
        self.active_filter = "Tümü"

        self._build_ui()
        self.refresh()

    def _font(self, size: int, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=self.theme["FONT_FAMILY"], size=size, weight=weight)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Ust baslik ve tarih gezinme
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            title_col,
            text="Günlük Planlayıcı",
            font=self._font(22, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        ).pack(anchor="w")
        self.date_label = ctk.CTkLabel(
            title_col,
            text=format_turkish_date(self.current_date),
            font=self._font(13),
            text_color=self.theme["TEXT_SECONDARY"],
        )
        self.date_label.pack(anchor="w", pady=(2, 0))

        nav_frame = ctk.CTkFrame(header, fg_color="transparent")
        nav_frame.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            nav_frame, text="◀", width=36, height=34,
            fg_color=self.theme["BG_CARD"],
            hover_color=self.theme["BG_CARD_ALT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1, border_color=self.theme["BORDER"],
            command=lambda: self._shift_day(-1),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            nav_frame, text="Bugün", width=76, height=34,
            fg_color=self.theme["ACCENT"],
            hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(13, "bold"),
            command=self._go_today,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            nav_frame, text="▶", width=36, height=34,
            fg_color=self.theme["BG_CARD"],
            hover_color=self.theme["BG_CARD_ALT"],
            text_color=self.theme["TEXT_PRIMARY"],
            border_width=1, border_color=self.theme["BORDER"],
            command=lambda: self._shift_day(1),
        ).pack(side="left")

        # Ilerleme karti
        progress_card = ctk.CTkFrame(
            self,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        progress_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        progress_card.grid_columnconfigure(0, weight=1)

        top_prog = ctk.CTkFrame(progress_card, fg_color="transparent")
        top_prog.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        top_prog.grid_columnconfigure(0, weight=1)

        self.progress_label = ctk.CTkLabel(
            top_prog,
            text="0 / 0 görev tamamlandı",
            font=self._font(13, "bold"),
            text_color=self.theme["TEXT_PRIMARY"],
        )
        self.progress_label.grid(row=0, column=0, sticky="w")

        self.filter_seg = ctk.CTkSegmentedButton(
            top_prog,
            values=["Tümü", "Bekleyen", "Tamamlanan"],
            command=self._on_filter_change,
            selected_color=self.theme["ACCENT"],
            selected_hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(12),
        )
        self.filter_seg.set("Tümü")
        self.filter_seg.grid(row=0, column=1, sticky="e")

        self.progress_bar = ctk.CTkProgressBar(
            progress_card,
            height=8,
            progress_color=self.theme["ACCENT"],
        )
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.progress_bar.set(0)

        # Hizli gorev ekleme alani
        add_card = ctk.CTkFrame(
            self,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        add_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        add_card.grid_columnconfigure(0, weight=1)

        self.task_entry = ctk.CTkEntry(
            add_card,
            placeholder_text="Yeni görev veya çalışma hedefi ekle (örn. Veri Yapıları quiz tekrarı)...",
            height=38,
            fg_color=self.theme["BG_INPUT"],
            border_color=self.theme["BORDER"],
            font=self._font(13),
        )
        self.task_entry.grid(row=0, column=0, sticky="ew", padx=(14, 8), pady=12)
        self.task_entry.bind("<Return>", lambda _e: self._add_task())

        self.category_menu = ctk.CTkOptionMenu(
            add_card,
            values=["Ders", "Sınav", "Quiz", "Ödev", "Kişisel"],
            width=105, height=38,
            fg_color=self.theme["BG_CARD_ALT"],
            button_color=self.theme["ACCENT"],
            text_color=self.theme["TEXT_PRIMARY"],
            font=self._font(12),
        )
        self.category_menu.set("Ders")
        self.category_menu.grid(row=0, column=1, padx=4, pady=12)

        self.priority_menu = ctk.CTkOptionMenu(
            add_card,
            values=["Düşük", "Orta", "Yüksek"],
            width=96, height=38,
            fg_color=self.theme["BG_CARD_ALT"],
            button_color=self.theme["ACCENT"],
            text_color=self.theme["TEXT_PRIMARY"],
            font=self._font(12),
        )
        self.priority_menu.set("Orta")
        self.priority_menu.grid(row=0, column=2, padx=4, pady=12)

        ctk.CTkButton(
            add_card,
            text="+ Ekle",
            width=84, height=38,
            fg_color=self.theme["ACCENT"],
            hover_color=self.theme["ACCENT_HOVER"],
            font=self._font(13, "bold"),
            command=self._add_task,
        ).grid(row=0, column=3, padx=(4, 14), pady=12)

        # Kaydirilabilir gorev listesi
        self.list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=self.theme["BG_CARD"],
            border_width=1,
            border_color=self.theme["BORDER"],
            corner_radius=12,
        )
        self.list_frame.grid(row=3, column=0, sticky="nsew")
        self.list_frame.grid_columnconfigure(0, weight=1)

    def _shift_day(self, delta: int) -> None:
        self.current_date = self.current_date + timedelta(days=delta)
        self.refresh()

    def _go_today(self) -> None:
        self.current_date = date.today()
        self.refresh()

    def _on_filter_change(self, value: str) -> None:
        self.active_filter = value
        self.refresh()

    def _add_task(self) -> None:
        title = self.task_entry.get().strip()
        if not title:
            return
        self.service.add_daily_task(
            day=self.current_date,
            title=title,
            category=self.category_menu.get(),
            priority=self.priority_menu.get(),
        )
        self.task_entry.delete(0, "end")
        self.refresh()
        if self.on_data_changed:
            self.on_data_changed()

    def _toggle_task(self, task_id: int, var: ctk.BooleanVar) -> None:
        self.service.toggle_task(task_id, var.get())
        self.refresh()
        if self.on_data_changed:
            self.on_data_changed()

    def _delete_task(self, task_id: int) -> None:
        self.service.remove_task(task_id)
        self.refresh()
        if self.on_data_changed:
            self.on_data_changed()

    def _priority_colors(self, priority: str) -> tuple:
        if priority == "Yüksek":
            return self.theme["DANGER"], self.theme["DANGER_BG"]
        if priority == "Düşük":
            return self.theme["SUCCESS"], self.theme["SUCCESS_BG"]
        return self.theme["WARNING"], self.theme["WARNING_BG"]

    def refresh(self) -> None:
        self.date_label.configure(text=format_turkish_date(self.current_date))
        progress = self.service.get_daily_progress(self.current_date)
        self.progress_label.configure(
            text=f"{progress['completed']} / {progress['total']} görev tamamlandı"
        )
        self.progress_bar.set(progress["ratio"])

        for child in self.list_frame.winfo_children():
            child.destroy()

        tasks = self.service.get_daily_tasks(self.current_date, self.active_filter)
        if not tasks:
            ctk.CTkLabel(
                self.list_frame,
                text="Bu tarih ve filtre için kayıtlı görev bulunmuyor.",
                font=self._font(13),
                text_color=self.theme["TEXT_MUTED"],
            ).grid(row=0, column=0, pady=36)
            return

        for idx, task in enumerate(tasks):
            row_card = ctk.CTkFrame(
                self.list_frame,
                fg_color=self.theme["BG_CARD_ALT"],
                corner_radius=10,
            )
            row_card.grid(row=idx, column=0, sticky="ew", padx=10, pady=5)
            row_card.grid_columnconfigure(1, weight=1)

            var = ctk.BooleanVar(value=task.is_done)
            chk = ctk.CTkCheckBox(
                row_card,
                text="",
                width=24,
                variable=var,
                checkbox_width=20,
                checkbox_height=20,
                fg_color=self.theme["ACCENT"],
                command=lambda tid=task.id, v=var: self._toggle_task(tid, v),
            )
            chk.grid(row=0, column=0, padx=(12, 6), pady=10)

            title_color = self.theme["TEXT_MUTED"] if task.is_done else self.theme["TEXT_PRIMARY"]
            title_font = self._font(13, "normal")
            ctk.CTkLabel(
                row_card,
                text=task.title,
                font=title_font,
                text_color=title_color,
                anchor="w",
            ).grid(row=0, column=1, sticky="ew", padx=4)

            ctk.CTkLabel(
                row_card,
                text=task.category,
                font=self._font(11),
                fg_color=self.theme["ACCENT_SOFT"],
                text_color=self.theme["TEXT_PRIMARY"],
                corner_radius=6,
                padx=8, pady=2,
            ).grid(row=0, column=2, padx=6)

            p_fg, p_bg = self._priority_colors(task.priority)
            ctk.CTkLabel(
                row_card,
                text=task.priority,
                font=self._font(11, "bold"),
                fg_color=p_bg,
                text_color=p_fg,
                corner_radius=6,
                padx=8, pady=2,
            ).grid(row=0, column=3, padx=6)

            ctk.CTkButton(
                row_card,
                text="Sil",
                width=46, height=28,
                fg_color="transparent",
                hover_color=self.theme["DANGER_BG"],
                text_color=self.theme["DANGER"],
                font=self._font(12),
                command=lambda tid=task.id: self._delete_task(tid),
            ).grid(row=0, column=4, padx=(4, 10))
