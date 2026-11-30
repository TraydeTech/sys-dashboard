"""System metrics collector."""

import subprocess
import re
import psutil
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ThermalData:
    cpu_core0: float = 0.0
    cpu_core1: float = 0.0
    gpu: float = 0.0
    battery: float = 0.0
    fan_rpm: int = 0
    fan_min: int = 2000
    fan_max: int = 6200


@dataclass
class SystemData:
    cpu_percent: float = 0.0
    cpu_per_core: list = field(default_factory=list)
    cpu_freq_mhz: float = 0.0
    ram_used_gb: float = 0.0
    ram_total_gb: float = 0.0
    ram_percent: float = 0.0
    swap_used_gb: float = 0.0
    swap_total_gb: float = 0.0
    disk_used_gb: float = 0.0
    disk_total_gb: float = 0.0
    disk_percent: float = 0.0
    bat_voltage: float = 0.0
    bat_current_ma: float = 0.0
    bat_temp: float = 0.0
    bat_percent: Optional[float] = None
    bat_plugged: Optional[bool] = None
    thermal: ThermalData = field(default_factory=ThermalData)


def _parse_sensors() -> ThermalData:
    td = ThermalData()
    try:
        out = subprocess.check_output(["sensors"], text=True, timeout=3)
    except Exception:
        return td

    for line in out.splitlines():
        line = line.strip()
        m = re.search(r"Core 0:\s+\+([\d.]+)°C", line)
        if m:
            td.cpu_core0 = float(m.group(1))
        m = re.search(r"Core 1:\s+\+([\d.]+)°C", line)
        if m:
            td.cpu_core1 = float(m.group(1))
        m = re.search(r"temp1:\s+\+([\d.]+)°C", line)
        if m and td.gpu == 0.0:
            td.gpu = float(m.group(1))
        m = re.search(r"Exhaust\s*:\s+([\d]+) RPM.*min = ([\d]+) RPM.*max = ([\d]+) RPM", line)
        if m:
            td.fan_rpm = int(m.group(1))
            td.fan_min = int(m.group(2))
            td.fan_max = int(m.group(3))
        # battery temp from applesmc TB0T
        m = re.search(r"TB0T:\s+\+([\d.]+)°C", line)
        if m:
            td.battery = float(m.group(1))

    return td


def collect() -> SystemData:
    d = SystemData()

    d.cpu_percent = psutil.cpu_percent(interval=0.3)
    d.cpu_per_core = psutil.cpu_percent(interval=None, percpu=True)
    freq = psutil.cpu_freq()
    if freq:
        d.cpu_freq_mhz = freq.current

    mem = psutil.virtual_memory()
    d.ram_total_gb = mem.total / 1024**3
    d.ram_used_gb = mem.used / 1024**3
    d.ram_percent = mem.percent

    swap = psutil.swap_memory()
    d.swap_total_gb = swap.total / 1024**3
    d.swap_used_gb = swap.used / 1024**3

    disk = psutil.disk_usage("/")
    d.disk_total_gb = disk.total / 1024**3
    d.disk_used_gb = disk.used / 1024**3
    d.disk_percent = disk.percent

    bat = psutil.sensors_battery()
    if bat:
        d.bat_percent = bat.percent
        d.bat_plugged = bat.power_plugged

    # ACPI battery raw data
    try:
        acpi_out = subprocess.check_output(["sensors"], text=True, timeout=3)
        in_bat = False
        for line in acpi_out.splitlines():
            if "BAT0-acpi" in line:
                in_bat = True
            if in_bat:
                m = re.search(r"in0:\s+([\d.]+) V", line)
                if m:
                    d.bat_voltage = float(m.group(1))
                m = re.search(r"curr1:\s+([\d.]+) mA", line)
                if m:
                    d.bat_current_ma = float(m.group(1))
                m = re.search(r"temp:\s+\+([\d.]+)°C", line)
                if m:
                    d.bat_temp = float(m.group(1))
                if line.strip() == "" and in_bat and d.bat_voltage > 0:
                    break
    except Exception:
        pass

    d.thermal = _parse_sensors()
    return d
