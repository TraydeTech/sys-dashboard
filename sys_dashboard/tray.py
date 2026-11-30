"""Launches tray indicator as a separate GTK3 process."""

import os
import sys
import subprocess
import tempfile

STATS_FILE = os.path.join(tempfile.gettempdir(), "sys_dashboard_stats.txt")
_AVAILABLE = True


class TrayIcon:
    def __init__(self):
        self._proc = None

    def start(self, window, app):
        tray_script = os.path.join(
            os.path.dirname(__file__), "tray_process.py"
        )
        try:
            self._proc = subprocess.Popen(
                [sys.executable, tray_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as e:
            print(f"Tray não iniciado: {e}")

    def update(self, temp: float, cpu: float):
        try:
            with open(STATS_FILE, "w") as f:
                f.write(f"{temp},{cpu}")
        except Exception:
            pass

    def stop(self):
        if self._proc:
            try:
                self._proc.terminate()
            except Exception:
                pass
