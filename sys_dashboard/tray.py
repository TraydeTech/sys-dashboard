"""System tray icon with live stats."""

import threading
from gi.repository import GLib

try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    _AVAILABLE = True
except Exception:
    _AVAILABLE = False


def _temp_color(temp: float) -> tuple:
    if temp < 60:
        return (52, 199, 122)    # green
    elif temp < 75:
        return (244, 194, 13)    # yellow
    elif temp < 85:
        return (255, 115, 0)     # orange
    return (230, 46, 46)         # red


def _make_icon(temp: float, cpu: float) -> "Image.Image":
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    color = _temp_color(temp)

    # background circle
    draw.ellipse([2, 2, 62, 62], fill=(30, 30, 46, 220))

    # arc for temperature (gauge style)
    span = int(270 * min(temp / 100.0, 1.0))
    draw.arc([6, 6, 58, 58], start=-225, end=-225 + span,
             fill=color, width=6)

    # CPU bar at bottom
    bar_w = int(44 * min(cpu / 100.0, 1.0))
    draw.rectangle([10, 52, 54, 58], fill=(40, 40, 60, 200))
    if bar_w > 0:
        draw.rectangle([10, 52, 10 + bar_w, 58], fill=(96, 191, 255, 230))

    # temp label center
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    label = f"{temp:.0f}°"
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((size - tw) / 2, (size - th) / 2 - 4), label, fill=color, font=font)

    return img


class TrayIcon:
    def __init__(self):
        self._icon = None
        self._thread = None
        self._window = None
        self._app = None
        self._temp = 0.0
        self._cpu = 0.0

    def start(self, window, app):
        if not _AVAILABLE:
            return
        self._window = window
        self._app = app

        def toggle(icon, item):
            def _do():
                if self._window.is_visible():
                    self._window.hide()
                else:
                    self._window.present()
                return False
            GLib.idle_add(_do)

        def quit_app(icon, item):
            def _do():
                icon.stop()
                self._app.quit()
                return False
            GLib.idle_add(_do)

        menu = pystray.Menu(
            pystray.MenuItem("Mostrar/Ocultar", toggle),
            pystray.MenuItem("Sair", quit_app),
        )

        self._icon = pystray.Icon(
            "sys-dashboard",
            _make_icon(self._temp, self._cpu),
            self._tooltip(),
            menu,
        )

        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()

    def _tooltip(self) -> str:
        return f"Sys Dashboard — CPU: {self._cpu:.0f}% · Temp: {self._temp:.0f}°C"

    def update(self, temp: float, cpu: float):
        self._temp = temp
        self._cpu = cpu
        if self._icon:
            try:
                self._icon.icon = _make_icon(temp, cpu)
                self._icon.title = self._tooltip()
            except Exception:
                pass

    def stop(self):
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
