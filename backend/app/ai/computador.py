"""Memória e placa de vídeo deste computador, para sugerir um modelo que caiba nele."""

import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

GIB = 1024**3
# Classe dos adaptadores de vídeo no registro do Windows.
ADAPTERS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"


@dataclass(frozen=True)
class Computador:
    memoria_gb: float
    # Zero quando não há placa dedicada ou quando não foi possível descobrir.
    video_gb: float
    placa: str


@lru_cache(maxsize=1)
def read_computer() -> Computador:
    video, name = _video()
    return Computador(round(_memory() / GIB, 1), round(video / GIB, 1), name)


def _memory() -> int:
    if sys.platform != "win32":
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = (
            ("length", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            *((name, ctypes.c_ulonglong) for name in ("total", "free", "page", "page_free")),
            *((name, ctypes.c_ulonglong) for name in ("virtual", "virtual_free", "extended")),
        )

    status = Status()
    status.length = ctypes.sizeof(status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.total


def _video() -> tuple[int, str]:
    found = _windows_adapters() if sys.platform == "win32" else _linux_adapters()
    return max(found, default=(0, ""))


def _linux_adapters() -> list[tuple[int, str]]:
    found = []
    for path in Path("/sys/class/drm").glob("card*/device/mem_info_vram_total"):
        try:
            found.append((int(path.read_text()), ""))
        except (OSError, ValueError):
            continue
    return found


def _windows_adapters() -> list[tuple[int, str]]:
    import winreg

    found = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ADAPTERS) as adapters:
            names = [winreg.EnumKey(adapters, i) for i in range(winreg.QueryInfoKey(adapters)[0])]
            for name in names:
                try:
                    with winreg.OpenKey(adapters, name) as adapter:
                        size = winreg.QueryValueEx(adapter, "HardwareInformation.qwMemorySize")[0]
                        label = winreg.QueryValueEx(adapter, "DriverDesc")[0]
                except OSError:
                    continue
                if isinstance(size, bytes):
                    size = int.from_bytes(size, "little")
                found.append((int(size), str(label)))
    except OSError:
        return found
    return found
