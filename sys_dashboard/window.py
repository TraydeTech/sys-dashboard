"""Main dashboard window."""

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from .collector import collect
from .widgets import TempGauge, MiniBar

try:
    from .tray import TrayIcon
    _TRAY_AVAILABLE = True
except Exception:
    _TRAY_AVAILABLE = False

CSS = """
.card-title {
    font-size: 10px;
    font-weight: bold;
    color: #666;
    letter-spacing: 1.5px;
}
.big-value {
    font-size: 28px;
    font-weight: bold;
    font-family: monospace;
    color: #f0f0f4;
}
.med-value {
    font-size: 18px;
    font-weight: bold;
    font-family: monospace;
    color: #f0f0f4;
}
.small-value {
    font-size: 13px;
    font-weight: bold;
    font-family: monospace;
    color: #d0d0d8;
}
.unit-label {
    font-size: 11px;
    color: #888;
}
.temp-green  { color: #34C77A; }
.temp-yellow { color: #F4C20D; }
.temp-orange { color: #FF7300; }
.temp-red    { color: #E62E2E; }
.fan-label {
    font-size: 22px;
    font-weight: bold;
    font-family: monospace;
    color: #60BFFF;
}
.bat-ok   { color: #34C77A; }
.bat-warn { color: #F4C20D; }
.bat-low  { color: #E62E2E; }
"""

REFRESH_MS = 2000


def _temp_class(t):
    if t < 60:
        return "temp-green"
    elif t < 75:
        return "temp-yellow"
    elif t < 85:
        return "temp-orange"
    return "temp-red"


def _section_label(text):
    lbl = Gtk.Label(label=text)
    lbl.add_css_class("card-title")
    lbl.set_halign(Gtk.Align.START)
    lbl.set_margin_bottom(6)
    return lbl


def _card():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    box.add_css_class("card")
    box.set_margin_bottom(10)
    return box


def _inner(spacing=8, top=12, bottom=12, start=14, end=14):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    box.set_margin_top(top)
    box.set_margin_bottom(bottom)
    box.set_margin_start(start)
    box.set_margin_end(end)
    return box


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("Sys Dashboard")
        self.set_default_size(380, 820)
        self.set_resizable(True)
        self.set_size_request(300, 500)
        self._timer_id = None
        self._dark = True
        self._tray = None
        self._temp_alerted = False

        self._apply_css()
        self._apply_theme()
        self._build_ui()
        self._refresh()
        self._timer_id = GLib.timeout_add(REFRESH_MS, self._on_timer)
        self._init_tray(app)

    def _apply_css(self):
        provider = Gtk.CssProvider()
        provider.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _apply_theme(self):
        mgr = Adw.StyleManager.get_default()
        if self._dark:
            mgr.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        else:
            mgr.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)

    def _init_tray(self, app):
        if not _TRAY_AVAILABLE:
            return
        try:
            self._tray = TrayIcon()
            self._tray.start(self, app)
        except Exception:
            self._tray = None
        self.connect("destroy", lambda _: self._tray and self._tray.stop())

    # ── UI builder ────────────────────────────────────────────────

    def _build_ui(self):
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)
        self.set_content(scroll)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.set_margin_top(10)
        root.set_margin_bottom(24)
        root.set_margin_start(12)
        root.set_margin_end(12)
        scroll.set_child(root)

        root.append(self._build_header())
        root.append(_section_label("TEMPERATURA"))
        root.append(self._build_temp_card())
        root.append(_section_label("COOLER"))
        root.append(self._build_fan_card())
        root.append(_section_label("CPU"))
        root.append(self._build_cpu_card())
        root.append(_section_label("MEMÓRIA"))
        root.append(self._build_ram_card())
        root.append(_section_label("DISCO"))
        root.append(self._build_disk_card())
        root.append(_section_label("BATERIA"))
        root.append(self._build_bat_card())
        root.append(self._build_footer())

    def _build_header(self):
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.set_margin_bottom(14)

        icon = Gtk.Label(label="⬡")
        icon.add_css_class("title-2")
        hdr.append(icon)

        title = Gtk.Label(label="Sys Dashboard")
        title.add_css_class("title-3")
        title.set_hexpand(True)
        title.set_halign(Gtk.Align.START)
        hdr.append(title)

        self._status_dot = Gtk.Label()
        self._status_dot.set_markup('<span color="#34C77A">●</span>')
        hdr.append(self._status_dot)

        theme_btn = Gtk.Button(label="☀")
        theme_btn.add_css_class("flat")
        theme_btn.set_tooltip_text("Alternar tema")
        theme_btn.connect("clicked", self._toggle_theme)
        self._theme_btn = theme_btn
        hdr.append(theme_btn)

        min_btn = Gtk.Button(label="⎯")
        min_btn.add_css_class("flat")
        min_btn.connect("clicked", lambda _: self.minimize())
        hdr.append(min_btn)

        close_btn = Gtk.Button(label="✕")
        close_btn.add_css_class("flat")
        close_btn.connect("clicked", lambda _: self.close())
        hdr.append(close_btn)

        return hdr

    def _build_temp_card(self):
        card = _card()
        inner = _inner()

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.set_homogeneous(True)

        for attr, label in [
            ("_gauge_cpu0", "Core 0"),
            ("_gauge_cpu1", "Core 1"),
            ("_gauge_gpu",  "GPU"),
        ]:
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            col.set_halign(Gtk.Align.CENTER)
            gauge = TempGauge(size=72)
            col.append(gauge)
            lbl = Gtk.Label(label=label)
            lbl.add_css_class("unit-label")
            col.append(lbl)
            row.append(col)
            setattr(self, attr, gauge)

        inner.append(row)

        sep = Gtk.Separator()
        sep.set_margin_top(6)
        sep.set_margin_bottom(6)
        inner.append(sep)

        # detail row
        detail = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        detail.set_homogeneous(True)

        for attr, label in [
            ("_lbl_cpu0", "Core 0"),
            ("_lbl_cpu1", "Core 1"),
            ("_lbl_gpu",  "GPU"),
        ]:
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            col.set_halign(Gtk.Align.CENTER)
            val = Gtk.Label(label="--°C")
            val.add_css_class("small-value")
            col.append(val)
            sub = Gtk.Label(label=label)
            sub.add_css_class("unit-label")
            col.append(sub)
            detail.append(col)
            setattr(self, attr, val)

        inner.append(detail)
        card.append(inner)
        return card

    def _build_fan_card(self):
        card = _card()
        inner = _inner()

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        col_left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        col_left.set_hexpand(True)

        self._lbl_fan_rpm = Gtk.Label(label="-- RPM")
        self._lbl_fan_rpm.add_css_class("fan-label")
        self._lbl_fan_rpm.set_halign(Gtk.Align.START)
        col_left.append(self._lbl_fan_rpm)

        self._bar_fan = MiniBar(height=8)
        col_left.append(self._bar_fan)

        self._lbl_fan_range = Gtk.Label(label="min 2000 · max 6200")
        self._lbl_fan_range.add_css_class("unit-label")
        self._lbl_fan_range.set_halign(Gtk.Align.START)
        col_left.append(self._lbl_fan_range)

        row.append(col_left)

        self._lbl_fan_pct = Gtk.Label(label="0%")
        self._lbl_fan_pct.add_css_class("med-value")
        self._lbl_fan_pct.set_valign(Gtk.Align.CENTER)
        row.append(self._lbl_fan_pct)

        inner.append(row)
        card.append(inner)
        return card

    def _build_cpu_card(self):
        card = _card()
        inner = _inner()

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self._lbl_cpu_pct = Gtk.Label(label="0%")
        self._lbl_cpu_pct.add_css_class("big-value")
        self._lbl_cpu_pct.set_valign(Gtk.Align.CENTER)
        top_row.append(self._lbl_cpu_pct)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        right.set_hexpand(True)
        right.set_valign(Gtk.Align.CENTER)

        self._bar_cpu = MiniBar(height=10)
        right.append(self._bar_cpu)

        self._lbl_cpu_freq = Gtk.Label(label="-- MHz")
        self._lbl_cpu_freq.add_css_class("unit-label")
        self._lbl_cpu_freq.set_halign(Gtk.Align.END)
        right.append(self._lbl_cpu_freq)

        top_row.append(right)
        inner.append(top_row)

        sep = Gtk.Separator()
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        inner.append(sep)

        # per-core bars
        self._cpu_core_bars = []
        self._cpu_core_labels = []
        cores_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for i in range(2):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            lbl = Gtk.Label(label=f"Core {i}")
            lbl.add_css_class("unit-label")
            lbl.set_width_chars(6)
            lbl.set_halign(Gtk.Align.START)
            row.append(lbl)
            bar = MiniBar(height=8)
            row.append(bar)
            val = Gtk.Label(label="0%")
            val.add_css_class("small-value")
            val.set_width_chars(5)
            val.set_halign(Gtk.Align.END)
            row.append(val)
            cores_box.append(row)
            self._cpu_core_bars.append(bar)
            self._cpu_core_labels.append(val)

        inner.append(cores_box)
        card.append(inner)
        return card

    def _build_ram_card(self):
        card = _card()
        inner = _inner()

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self._lbl_ram_pct = Gtk.Label(label="0%")
        self._lbl_ram_pct.add_css_class("big-value")
        self._lbl_ram_pct.set_valign(Gtk.Align.CENTER)
        top_row.append(self._lbl_ram_pct)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        right.set_hexpand(True)
        right.set_valign(Gtk.Align.CENTER)

        self._bar_ram = MiniBar(height=10)
        right.append(self._bar_ram)

        self._lbl_ram_detail = Gtk.Label(label="-- / -- GB")
        self._lbl_ram_detail.add_css_class("unit-label")
        self._lbl_ram_detail.set_halign(Gtk.Align.END)
        right.append(self._lbl_ram_detail)

        top_row.append(right)
        inner.append(top_row)

        sep = Gtk.Separator()
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        inner.append(sep)

        swap_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        swap_lbl = Gtk.Label(label="Swap")
        swap_lbl.add_css_class("unit-label")
        swap_lbl.set_width_chars(6)
        swap_lbl.set_halign(Gtk.Align.START)
        swap_row.append(swap_lbl)
        self._bar_swap = MiniBar(height=8)
        swap_row.append(self._bar_swap)
        self._lbl_swap = Gtk.Label(label="-- / -- GB")
        self._lbl_swap.add_css_class("small-value")
        self._lbl_swap.set_halign(Gtk.Align.END)
        swap_row.append(self._lbl_swap)
        inner.append(swap_row)

        card.append(inner)
        return card

    def _build_disk_card(self):
        card = _card()
        inner = _inner()

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self._lbl_disk_pct = Gtk.Label(label="0%")
        self._lbl_disk_pct.add_css_class("big-value")
        self._lbl_disk_pct.set_valign(Gtk.Align.CENTER)
        top_row.append(self._lbl_disk_pct)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        right.set_hexpand(True)
        right.set_valign(Gtk.Align.CENTER)

        self._bar_disk = MiniBar(height=10)
        right.append(self._bar_disk)

        self._lbl_disk_detail = Gtk.Label(label="-- / -- GB")
        self._lbl_disk_detail.add_css_class("unit-label")
        self._lbl_disk_detail.set_halign(Gtk.Align.END)
        right.append(self._lbl_disk_detail)

        top_row.append(right)
        inner.append(top_row)
        card.append(inner)
        return card

    def _build_bat_card(self):
        card = _card()
        inner = _inner()

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self._lbl_bat_pct = Gtk.Label(label="--")
        self._lbl_bat_pct.add_css_class("big-value")
        self._lbl_bat_pct.set_valign(Gtk.Align.CENTER)
        top_row.append(self._lbl_bat_pct)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        right.set_hexpand(True)
        right.set_valign(Gtk.Align.CENTER)

        self._bar_bat = MiniBar(height=10)
        right.append(self._bar_bat)

        self._lbl_bat_status = Gtk.Label(label="--")
        self._lbl_bat_status.add_css_class("unit-label")
        self._lbl_bat_status.set_halign(Gtk.Align.END)
        right.append(self._lbl_bat_status)

        top_row.append(right)
        inner.append(top_row)

        sep = Gtk.Separator()
        sep.set_margin_top(4)
        sep.set_margin_bottom(4)
        inner.append(sep)

        detail_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        detail_row.set_homogeneous(True)

        for attr, lbl_text in [
            ("_lbl_bat_volt", "Tensão"),
            ("_lbl_bat_curr", "Corrente"),
            ("_lbl_bat_temp", "Temp"),
        ]:
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            col.set_halign(Gtk.Align.CENTER)
            val = Gtk.Label(label="--")
            val.add_css_class("small-value")
            col.append(val)
            sub = Gtk.Label(label=lbl_text)
            sub.add_css_class("unit-label")
            col.append(sub)
            detail_row.append(col)
            setattr(self, attr, val)

        inner.append(detail_row)
        card.append(inner)
        return card

    def _build_footer(self):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        row.set_margin_top(4)

        self._lbl_update = Gtk.Label(label="")
        self._lbl_update.add_css_class("dim-label")
        self._lbl_update.set_hexpand(True)
        self._lbl_update.set_halign(Gtk.Align.START)
        row.append(self._lbl_update)

        btn = Gtk.Button(label="↻")
        btn.add_css_class("flat")
        btn.connect("clicked", lambda _: self._refresh())
        row.append(btn)
        return row

    # ── Data refresh ──────────────────────────────────────────────

    def _refresh(self):
        from datetime import datetime
        d = collect()
        t = d.thermal

        # temps
        self._gauge_cpu0.set_temp(t.cpu_core0)
        self._gauge_cpu1.set_temp(t.cpu_core1)
        self._gauge_gpu.set_temp(t.gpu, max_temp=95.0)

        for lbl, val in [
            (self._lbl_cpu0, t.cpu_core0),
            (self._lbl_cpu1, t.cpu_core1),
            (self._lbl_gpu,  t.gpu),
        ]:
            lbl.set_label(f"{val:.0f}°C")
            for c in ["temp-green", "temp-yellow", "temp-orange", "temp-red"]:
                lbl.remove_css_class(c)
            lbl.add_css_class(_temp_class(val))

        # temperature alert
        max_temp = max(t.cpu_core0, t.cpu_core1, t.gpu)
        if max_temp >= 80 and not self._temp_alerted:
            self._temp_alerted = True
            import subprocess
            subprocess.Popen([
                "notify-send",
                "--urgency=critical",
                "--icon=dialog-warning",
                "⚠ Temperatura Alta!",
                f"Temperatura atingiu {max_temp:.0f}°C — verifique o sistema.",
            ])
        elif max_temp < 75:
            self._temp_alerted = False

        # fan
        rpm = t.fan_rpm
        fan_range = t.fan_max - t.fan_min
        fan_ratio = (rpm - t.fan_min) / fan_range if fan_range > 0 else 0.0
        fan_ratio = max(0.0, min(1.0, fan_ratio))
        self._lbl_fan_rpm.set_label(f"{rpm:,} RPM")
        self._bar_fan.set_value(fan_ratio)
        self._lbl_fan_pct.set_label(f"{fan_ratio*100:.0f}%")
        self._lbl_fan_range.set_label(f"min {t.fan_min:,} · max {t.fan_max:,}")

        # cpu
        self._lbl_cpu_pct.set_label(f"{d.cpu_percent:.0f}%")
        self._bar_cpu.set_value(d.cpu_percent / 100)
        if d.cpu_freq_mhz > 0:
            self._lbl_cpu_freq.set_label(f"{d.cpu_freq_mhz:.0f} MHz")
        for i, (bar, lbl) in enumerate(zip(self._cpu_core_bars, self._cpu_core_labels)):
            if i < len(d.cpu_per_core):
                v = d.cpu_per_core[i]
                bar.set_value(v / 100)
                lbl.set_label(f"{v:.0f}%")

        # ram
        self._lbl_ram_pct.set_label(f"{d.ram_percent:.0f}%")
        self._bar_ram.set_value(d.ram_percent / 100)
        self._lbl_ram_detail.set_label(f"{d.ram_used_gb:.1f} / {d.ram_total_gb:.1f} GB")
        if d.swap_total_gb > 0:
            swap_ratio = d.swap_used_gb / d.swap_total_gb
            self._bar_swap.set_value(swap_ratio)
            self._lbl_swap.set_label(f"{d.swap_used_gb:.1f} / {d.swap_total_gb:.1f} GB")

        # disk
        self._lbl_disk_pct.set_label(f"{d.disk_percent:.0f}%")
        self._bar_disk.set_value(d.disk_percent / 100)
        self._lbl_disk_detail.set_label(f"{d.disk_used_gb:.0f} / {d.disk_total_gb:.0f} GB")

        # battery
        if d.bat_percent is not None:
            bp = d.bat_percent
            self._lbl_bat_pct.set_label(f"{bp:.0f}%")
            self._bar_bat.set_value(bp / 100)
            for c in ["bat-ok", "bat-warn", "bat-low"]:
                self._lbl_bat_pct.remove_css_class(c)
            if bp >= 50:
                self._lbl_bat_pct.add_css_class("bat-ok")
            elif bp >= 20:
                self._lbl_bat_pct.add_css_class("bat-warn")
            else:
                self._lbl_bat_pct.add_css_class("bat-low")

            if d.bat_plugged is not None:
                self._lbl_bat_status.set_label("Carregando" if d.bat_plugged else "Bateria")
        else:
            self._lbl_bat_pct.set_label("N/D")

        self._lbl_bat_volt.set_label(f"{d.bat_voltage:.2f}V" if d.bat_voltage else "--")
        self._lbl_bat_curr.set_label(f"{d.bat_current_ma:.0f}mA" if d.bat_current_ma else "--")
        self._lbl_bat_temp.set_label(f"{t.battery:.1f}°C" if t.battery else "--")

        # footer
        self._lbl_update.set_label(f"Atualizado: {datetime.now().strftime('%H:%M:%S')}")

        # tray
        if self._tray:
            max_temp = max(t.cpu_core0, t.cpu_core1, t.gpu)
            try:
                self._tray.update(max_temp, d.cpu_percent)
            except Exception:
                pass

        return True

    def _on_timer(self):
        self._refresh()
        return True

    def _toggle_theme(self, _=None):
        self._dark = not self._dark
        self._apply_theme()
        self._theme_btn.set_label("☀" if self._dark else "🌙")
