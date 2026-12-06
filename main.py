# Fatma - Tema, Genel Bakis ve Ana Uygulama
"""Gazi Ogrenci Asistani baslatici giris noktasi."""

import sys


def main() -> None:
    try:
        from ui.app import GaziAssistantApp
    except ModuleNotFoundError as exc:
        print(f"Eksik paket: {exc.name}")
        print("Lütfen önce VS Code terminalinde şu komutu çalıştırın:")
        print(r"  .\.venv\Scripts\pip.exe install -r requirements.txt")
        sys.exit(1)

    app = GaziAssistantApp()
    app.lift()
    app.attributes("-topmost", True)
    app.after(300, lambda: app.attributes("-topmost", False))
    app.focus_force()
    app.mainloop()


if __name__ == "__main__":
    main()
