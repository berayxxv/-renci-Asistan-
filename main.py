# Fatma - Tema, Genel Bakis ve Ana Uygulama
"""Gazi Ogrenci Asistani baslatici giris noktasi."""

from ui.app import GaziAssistantApp


def main() -> None:
    app = GaziAssistantApp()
    app.mainloop()


if __name__ == "__main__":
    main()
