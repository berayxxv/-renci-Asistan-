# Fatma - Tema, Genel Bakis ve Ana Uygulama
"""Ana uygulama penceresi, yan menu navigasyonu ve modul entegrasyonu."""

from typing import Optional

import customtkinter as ctk

from planner.planner_service import PlannerService
from planner.planner_view import PlannerFrame
from storage.database import DatabaseManager
from ui.courses_view import CoursesFrame
from ui.dashboard_view import DashboardFrame
from ui.theme import THEME
from voice.speech_engine import VoiceListener


class GaziAssistantApp(ctk.CTk):
    """Gazi Universitesi Ogrenci Asistani masaustu uygulamasi."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Gazi Öğrenci Asistanı")
        self.geometry("1200x760")
        self.minsize(1020, 660)
        self.configure(fg_color=THEME["BG_MAIN"])

        self.db = DatabaseManager(db_path=db_path)
        self.db.seed_sample_data_if_empty()

        self.planner_service = PlannerService(self.db)
        self.voice_listener = VoiceListener()

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self.views: dict[str, ctk.CTkFrame] = {}

        self._build_shell()
        self.show_view("dashboard")

    def _font(self, size: int, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=THEME["FONT_FAMILY"], size=size, weight=weight)

    def _build_shell(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=230)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- Sol Kenar Cubugu ----
        sidebar = ctk.CTkFrame(
            self,
            fg_color=THEME["BG_SIDEBAR"],
            corner_radius=0,
            border_width=0,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_rowconfigure(5, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        brand_box = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand_box.grid(row=0, column=0, sticky="ew", padx=18, pady=(22, 18))

        ctk.CTkLabel(
            brand_box,
            text="GAZİ ÜNİVERSİTESİ",
            font=self._font(11, "bold"),
            text_color=THEME["ACCENT"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand_box,
            text="Öğrenci Asistanı",
            font=self._font(20, "bold"),
            text_color=THEME["TEXT_PRIMARY"],
        ).pack(anchor="w", pady=(2, 0))

        nav_items = [
            ("dashboard", "Genel Bakış"),
            ("courses", "Dersler & Notlar"),
            ("planner", "Günlük Planlayıcı"),
        ]

        for idx, (key, label) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {label}",
                anchor="w",
                height=42,
                corner_radius=10,
                fg_color="transparent",
                hover_color=THEME["ACCENT_SOFT"],
                text_color=THEME["TEXT_PRIMARY"],
                font=self._font(14, "bold"),
                command=lambda k=key: self.show_view(k),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=14, pady=4)
            self.nav_buttons[key] = btn

        # Alt kisim: Tema anahtari ve bilgi
        footer = ctk.CTkFrame(sidebar, fg_color="transparent")
        footer.grid(row=6, column=0, sticky="ew", padx=18, pady=18)

        self.theme_switch = ctk.CTkSwitch(
            footer,
            text="Açık Tema",
            font=self._font(12),
            text_color=THEME["TEXT_SECONDARY"],
            progress_color=THEME["ACCENT"],
            command=self._toggle_appearance,
        )
        self.theme_switch.pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(
            footer,
            text="Gazi Mutlak Not Sistemi\n6 Kişilik Modüler Proje",
            font=self._font(11),
            text_color=THEME["TEXT_MUTED"],
            justify="left",
        ).pack(anchor="w")

        # ---- Ana Icerik Alani ----
        self.content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.content_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        self.views["dashboard"] = DashboardFrame(
            self.content_area,
            db=self.db,
            planner_service=self.planner_service,
            theme=THEME,
            on_navigate=self.show_view,
        )
        self.views["courses"] = CoursesFrame(
            self.content_area,
            db=self.db,
            voice_listener=self.voice_listener,
            theme=THEME,
            on_data_changed=self.refresh_all,
        )
        self.views["planner"] = PlannerFrame(
            self.content_area,
            planner_service=self.planner_service,
            theme=THEME,
            on_data_changed=self.refresh_all,
        )

    def _toggle_appearance(self) -> None:
        mode = "light" if self.theme_switch.get() == 1 else "dark"
        ctk.set_appearance_mode(mode)

    def refresh_all(self) -> None:
        for view in self.views.values():
            if hasattr(view, "refresh"):
                view.refresh()

    def show_view(self, key: str) -> None:
        if key not in self.views:
            return
        for k, frame in self.views.items():
            if k == key:
                frame.grid(row=0, column=0, sticky="nsew")
                if hasattr(frame, "refresh"):
                    frame.refresh()
            else:
                frame.grid_forget()

        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=THEME["ACCENT"], text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=THEME["TEXT_PRIMARY"])
