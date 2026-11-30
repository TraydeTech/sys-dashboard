"""Custom GTK4 widgets."""

import math
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk


class TempGauge(Gtk.DrawingArea):
    """Circular temperature gauge."""

    def __init__(self, size=70):
        super().__init__()
        self._value = 0.0
        self._max = 105.0
        self._label = "0°C"
        self.set_size_request(size, size)
        self.set_draw_func(self._draw)

    def set_temp(self, temp: float, max_temp: float = 105.0):
        self._value = temp
        self._max = max_temp
        self._label = f"{temp:.0f}°"
        self.queue_draw()

    def _color(self, ratio):
        if ratio < 0.55:
            return (0.20, 0.78, 0.47)   # green
        elif ratio < 0.72:
            return (0.96, 0.76, 0.05)   # yellow
        elif ratio < 0.85:
            return (1.00, 0.45, 0.00)   # orange
        else:
            return (0.90, 0.18, 0.18)   # red

    def _draw(self, area, cr, w, h):
        cx, cy = w / 2, h / 2
        r = min(w, h) / 2 - 4

        ratio = min(self._value / self._max, 1.0) if self._max > 0 else 0.0
        c = self._color(ratio)

        # background arc
        cr.set_source_rgba(1, 1, 1, 0.08)
        cr.set_line_width(5)
        cr.arc(cx, cy, r, 0.75 * math.pi, 2.25 * math.pi)
        cr.stroke()

        # value arc
        if ratio > 0:
            cr.set_source_rgb(*c)
            cr.set_line_width(5)
            start = 0.75 * math.pi
            end = start + ratio * 1.5 * math.pi
            cr.arc(cx, cy, r, start, end)
            cr.stroke()

        # label
        cr.set_source_rgb(*c)
        cr.select_font_face("monospace", 0, 1)
        cr.set_font_size(13)
        ext = cr.text_extents(self._label)
        cr.move_to(cx - ext.width / 2, cy + ext.height / 2)
        cr.show_text(self._label)


class MiniBar(Gtk.DrawingArea):
    """Horizontal mini progress bar with color coding."""

    def __init__(self, height=10):
        super().__init__()
        self._value = 0.0
        self._bar_height = height
        self.set_size_request(60, height)
        self.set_vexpand(False)
        self.set_hexpand(True)
        self.set_draw_func(self._draw)

    def set_value(self, ratio: float):
        self._value = max(0.0, min(1.0, ratio))
        self.queue_draw()

    def _color(self, ratio):
        if ratio < 0.6:
            return (0.20, 0.78, 0.47)
        elif ratio < 0.80:
            return (0.96, 0.76, 0.05)
        elif ratio < 0.92:
            return (1.00, 0.45, 0.00)
        else:
            return (0.90, 0.18, 0.18)

    def _draw(self, area, cr, w, h):
        r = h / 2
        # background
        cr.set_source_rgba(1, 1, 1, 0.08)
        cr.arc(r, r, r, math.pi / 2, 3 * math.pi / 2)
        cr.arc(w - r, r, r, -math.pi / 2, math.pi / 2)
        cr.close_path()
        cr.fill()

        # fill
        fw = max(0.0, (w - 2) * self._value)
        if fw > 0:
            c = self._color(self._value)
            cr.set_source_rgb(*c)
            fr = min(r, fw / 2)
            cr.arc(1 + fr, r, fr, math.pi / 2, 3 * math.pi / 2)
            end_x = 1 + fw
            fr2 = min(r, fw / 2)
            cr.arc(end_x - fr2, r, fr2, -math.pi / 2, math.pi / 2)
            cr.close_path()
            cr.fill()
