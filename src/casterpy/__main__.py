import sys
import webview
from pathlib import Path
from casterpy.api import Api


def main():
    api = Api()

    # D-Bus 서비스 시작 (Linux만 — macOS/Windows에서는 조용히 무시)
    try:
        from casterpy.dbus_service import start_dbus_service
        start_dbus_service(api)
    except ImportError:
        pass
    if getattr(sys, "frozen", False):
        # cx_Freeze: executable dir contains frontend/
        frontend_dir = Path(sys.executable).parent / "frontend"
    else:
        frontend_dir = Path(__file__).parent / "frontend"
    window = webview.create_window(
        "casterpy",
        url=str(frontend_dir / "index.html"),
        js_api=api,
        width=1100,
        height=750,
        min_size=(800, 600),
    )
    webview.start(debug=False)


if __name__ == "__main__":
    main()
