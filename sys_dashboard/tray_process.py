"""Tray indicator process — runs standalone with GTK3 + AyatanaAppIndicator3."""

import sys
import os
import tempfile
import signal

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("AyatanaAppIndicator3", "0.1")
from gi.repository import Gtk, AyatanaAppIndicator3 as AppIndicator, GLib
from PIL import Image, ImageDraw, ImageFont


def _temp_color(temp):
    if temp < 60:   return (52, 199, 122)
    elif temp < 75: return (244, 194, 13)
    elif temp < 85: return (255, 115, 0)
    return (230, 46, 46)


def _make_icon(temp, cpu):
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = _temp_color(temp)
    draw.ellipse([2, 2, 62, 62], fill=(30, 30, 46, 210))
    span = int(270 * min(temp / 100.0, 1.0))
    draw.arc([7, 7, 57, 57], start=-225, end=-225 + span, fill=color, width=7)
    draw.rectangle([10, 52, 54, 58], fill=(40, 40, 60, 180))
    bar_w = int(44 * min(cpu / 100.0, 1.0))
    if bar_w > 0:
        draw.rectangle([10, 52, 10 + bar_w, 58], fill=(96, 191, 255, 220))
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    label = f"{temp:.0f}°"
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text(((size-tw)/2, (size-th)/2 - 5), label, fill=color, font=font)
    path = os.path.join(tempfile.gettempdir(), "sys_dashboard_tray.png")
    img.save(path)
    return path


# stats file written by main process
STATS_FILE = os.path.join(tempfile.gettempdir(), "sys_dashboard_stats.txt")


def read_stats():
    try:
        with open(STATS_FILE) as f:
            temp, cpu = f.read().strip().split(",")
            return float(temp), float(cpu)
    except Exception:
        return 0.0, 0.0


def main():
    indicator = AppIndicator.Indicator.new(
        "sys-dashboard",
        _make_icon(0, 0),
        AppIndicator.IndicatorCategory.HARDWARE,
    )
    indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)

    menu = Gtk.Menu()
    item_quit = Gtk.MenuItem(label="Fechar Dashboard")
    item_quit.connect("activate", lambda *_: Gtk.main_quit())
    menu.append(item_quit)
    menu.show_all()
    indicator.set_menu(menu)

    def update():
        temp, cpu = read_stats()
        path = _make_icon(temp, cpu)
        indicator.set_icon_full(path, f"CPU {cpu:.0f}% · Temp {temp:.0f}°C")
        return True

    GLib.timeout_add(2000, update)
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    Gtk.main()


if __name__ == "__main__":
    main()
