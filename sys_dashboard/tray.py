"""System tray via AyatanaAppIndicator3 (native GNOME top bar)."""

import os
import tempfile
import threading
from gi.repository import GLib

try:
    import gi
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
    _AVAILABLE = True
except Exception:
    try:
        gi.require_version("AppIndicator3", "0.1")
        from gi.repository import AppIndicator3 as AppIndicator
        _AVAILABLE = True
    except Exception:
        _AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    _PIL = True
except Exception:
    _PIL = False



def _temp_color(temp: float) -> tuple:
    if temp < 60:
        return (52, 199, 122)
    elif temp < 75:
        return (244, 194, 13)
    elif temp < 85:
        return (255, 115, 0)
    return (230, 46, 46)


def _make_icon_file(temp: float, cpu: float) -> str:
    """Render icon to a temp PNG file and return its path."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    color = _temp_color(temp)

    # dark circle background
    draw.ellipse([2, 2, 62, 62], fill=(30, 30, 46, 210))

    # temperature arc
    span = int(270 * min(temp / 100.0, 1.0))
    draw.arc([7, 7, 57, 57], start=-225, end=-225 + span, fill=color, width=7)

    # CPU bar at bottom
    draw.rectangle([10, 52, 54, 58], fill=(40, 40, 60, 180))
    bar_w = int(44 * min(cpu / 100.0, 1.0))
    if bar_w > 0:
        draw.rectangle([10, 52, 10 + bar_w, 58], fill=(96, 191, 255, 220))

    # temp label
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        font = ImageFont.load_default()

    label = f"{temp:.0f}°"
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - tw) / 2, (size - th) / 2 - 5), label,
              fill=color, font=font)

    path = os.path.join(tempfile.gettempdir(), "sys_dashboard_tray.png")
    img.save(path)
    return path


class TrayIcon:
    def __init__(self):
        self._indicator = None
        self._window = None
        self._app = None
        self._icon_path = None

    def start(self, window, app):
        if not _AVAILABLE or not _PIL:
            return
        self._window = window
        self._app = app

        # render initial icon
        self._icon_path = _make_icon_file(0.0, 0.0)

        self._indicator = AppIndicator.Indicator.new(
            "sys-dashboard",
            self._icon_path,
            AppIndicator.IndicatorCategory.HARDWARE,
        )
        self._indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)

        # AppIndicator needs a Gtk3 menu
        import gi as _gi
        try:
            _gi.require_version("Gtk", "3.0")
        except Exception:
            pass
        from gi.repository import Gtk as Gtk3

        menu = Gtk3.Menu()

        item_show = Gtk3.MenuItem(label="Mostrar / Ocultar")
        item_show.connect("activate", self._toggle)
        menu.append(item_show)

        item_quit = Gtk3.MenuItem(label="Sair")
        item_quit.connect("activate", self._quit)
        menu.append(item_quit)

        menu.show_all()
        self._indicator.set_menu(menu)

    def _toggle(self, *_):
        def _do():
            if self._window.is_visible():
                self._window.hide()
            else:
                self._window.present()
            return False
        GLib.idle_add(_do)

    def _quit(self, *_):
        def _do():
            self._app.quit()
            return False
        GLib.idle_add(_do)

    def update(self, temp: float, cpu: float):
        if not self._indicator or not _PIL:
            return
        try:
            path = _make_icon_file(temp, cpu)
            self._indicator.set_icon_full(path, f"CPU {cpu:.0f}% · {temp:.0f}°C")
        except Exception:
            pass

    def stop(self):
        pass
