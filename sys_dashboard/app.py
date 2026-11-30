"""Application entry point."""

import sys
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio

from .window import MainWindow


class SysDashboardApp(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id="io.github.traydetech.sys-dashboard",
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        self.connect("activate", self._on_activate)

    def _on_activate(self, app):
        win = MainWindow(app=app)
        win.present()


def main():
    app = SysDashboardApp()
    return app.run(sys.argv)
