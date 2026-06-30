#!/usr/bin/env python3
"""Controla a entrada de monitores via DDC/CI no Windows.

Exemplos:
  python monitor_input_switch.py list
  python monitor_input_switch.py set --monitor 1 --input hdmi1
  python monitor_input_switch.py set --name Dell --input dp
  python monitor_input_switch.py set --all --input hdmi1
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import sys
from dataclasses import dataclass
from typing import Iterable, List


DXVA2 = ctypes.WinDLL("Dxva2.dll")
USER32 = ctypes.WinDLL("User32.dll")

BYTE = ctypes.c_ubyte
DWORD = wintypes.DWORD
BOOL = wintypes.BOOL
HANDLE = wintypes.HANDLE
LPARAM = wintypes.LPARAM


class PHYSICAL_MONITOR(ctypes.Structure):
    _fields_ = [
        ("hPhysicalMonitor", HANDLE),
        ("szPhysicalMonitorDescription", wintypes.WCHAR * 128),
    ]


MONITORENUMPROC = ctypes.WINFUNCTYPE(
    BOOL,
    HANDLE,  # HMONITOR
    HANDLE,  # HDC
    ctypes.POINTER(wintypes.RECT),
    LPARAM,
)


USER32.EnumDisplayMonitors.argtypes = [
    HANDLE,
    ctypes.POINTER(wintypes.RECT),
    MONITORENUMPROC,
    LPARAM,
]
USER32.EnumDisplayMonitors.restype = BOOL

DXVA2.GetNumberOfPhysicalMonitorsFromHMONITOR.argtypes = [
    HANDLE,
    ctypes.POINTER(DWORD),
]
DXVA2.GetNumberOfPhysicalMonitorsFromHMONITOR.restype = BOOL

DXVA2.GetPhysicalMonitorsFromHMONITOR.argtypes = [
    HANDLE,
    DWORD,
    ctypes.POINTER(PHYSICAL_MONITOR),
]
DXVA2.GetPhysicalMonitorsFromHMONITOR.restype = BOOL

DXVA2.DestroyPhysicalMonitor.argtypes = [HANDLE]
DXVA2.DestroyPhysicalMonitor.restype = BOOL

DXVA2.GetVCPFeatureAndVCPFeatureReply.argtypes = [
    HANDLE,
    BYTE,
    ctypes.POINTER(DWORD),
    ctypes.POINTER(DWORD),
    ctypes.POINTER(DWORD),
]
DXVA2.GetVCPFeatureAndVCPFeatureReply.restype = BOOL

DXVA2.SetVCPFeature.argtypes = [HANDLE, BYTE, DWORD]
DXVA2.SetVCPFeature.restype = BOOL


VCP_INPUT_SOURCE = 0x60

INPUT_VALUES = {
    "auto": 0x00,
    "vga": 0x01,
    "dvi": 0x03,
    "dp": 0x0F,
    "dp2": 0x10,
    "hdmi1": 0x11,
    "hdmi2": 0x12,
}

INPUT_LABELS = {value: name for name, value in INPUT_VALUES.items()}


@dataclass
class Monitor:
    index: int
    handle: HANDLE
    description: str


class MonitorError(RuntimeError):
    pass


def _raise_last_error(prefix: str) -> None:
    raise MonitorError(f"{prefix}. Codigo Windows: {ctypes.get_last_error()}")


def enumerate_monitors() -> List[Monitor]:
    hmonitors: List[HANDLE] = []

    @MONITORENUMPROC
    def callback(hmonitor: HANDLE, _hdc: HANDLE, _rect, _lparam: LPARAM) -> BOOL:
        hmonitors.append(hmonitor)
        return True

    if not USER32.EnumDisplayMonitors(None, None, callback, 0):
        _raise_last_error("Falha ao enumerar monitores")

    monitors: List[Monitor] = []

    for hmonitor in hmonitors:
        count = DWORD(0)
        if not DXVA2.GetNumberOfPhysicalMonitorsFromHMONITOR(hmonitor, ctypes.byref(count)):
            continue

        if count.value == 0:
            continue

        arr_type = PHYSICAL_MONITOR * count.value
        arr = arr_type()

        if not DXVA2.GetPhysicalMonitorsFromHMONITOR(hmonitor, count, arr):
            continue

        for physical in arr:
            monitors.append(
                Monitor(
                    index=len(monitors),
                    handle=physical.hPhysicalMonitor,
                    description=physical.szPhysicalMonitorDescription.strip(),
                )
            )

    if not monitors:
        raise MonitorError(
            "Nenhum monitor DDC/CI encontrado. Verifique se o DDC/CI esta ligado no menu OSD do monitor."
        )

    return monitors


def close_monitors(monitors: Iterable[Monitor]) -> None:
    for monitor in monitors:
        if monitor.handle:
            DXVA2.DestroyPhysicalMonitor(monitor.handle)


def get_input_source(monitor: Monitor) -> int | None:
    code_type = DWORD(0)
    current = DWORD(0)
    maximum = DWORD(0)

    ok = DXVA2.GetVCPFeatureAndVCPFeatureReply(
        monitor.handle,
        BYTE(VCP_INPUT_SOURCE),
        ctypes.byref(code_type),
        ctypes.byref(current),
        ctypes.byref(maximum),
    )
    if not ok:
        return None
    return int(current.value)


def set_input_source(monitor: Monitor, source_value: int) -> None:
    ok = DXVA2.SetVCPFeature(monitor.handle, BYTE(VCP_INPUT_SOURCE), DWORD(source_value))
    if not ok:
        _raise_last_error(f"Falha ao alterar entrada no monitor {monitor.index}")


def parse_input(value: str) -> int:
    lowered = value.lower()
    if lowered in INPUT_VALUES:
        return INPUT_VALUES[lowered]

    if lowered.startswith("0x"):
        return int(lowered, 16)

    return int(lowered)


def find_targets(monitors: List[Monitor], args: argparse.Namespace) -> List[Monitor]:
    if args.all:
        return monitors

    if args.monitor is not None:
        selected = [m for m in monitors if m.index == args.monitor]
        if not selected:
            raise MonitorError(f"Monitor indice {args.monitor} nao encontrado")
        return selected

    if args.name:
        token = args.name.lower()
        selected = [m for m in monitors if token in m.description.lower()]
        if not selected:
            raise MonitorError(f"Nenhum monitor com nome contendo: {args.name}")
        return selected

    if len(monitors) == 1:
        return monitors

    raise MonitorError("Escolha um alvo com --monitor, --name ou --all")


def cmd_list(monitors: List[Monitor], _args: argparse.Namespace) -> int:
    for m in monitors:
        current = get_input_source(m)
        if current is None:
            current_label = "desconhecido"
        else:
            current_label = f"{INPUT_LABELS.get(current, 'custom')} (0x{current:02X})"

        print(f"[{m.index}] {m.description} | entrada atual: {current_label}")

    return 0


def cmd_set(monitors: List[Monitor], args: argparse.Namespace) -> int:
    value = parse_input(args.input)
    targets = find_targets(monitors, args)

    for m in targets:
        set_input_source(m, value)
        print(f"Alterado monitor [{m.index}] {m.description} para 0x{value:02X}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Troca entrada de monitor (DP/HDMI) via DDC/CI no Windows"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="Lista monitores e entrada atual")
    p_list.set_defaults(func=cmd_list)

    p_set = sub.add_parser("set", help="Define entrada de monitor")
    p_set.add_argument("--input", required=True, help="dp, hdmi1, hdmi2 ou valor como 0x11")
    p_set.add_argument("--monitor", type=int, help="Indice do monitor (veja no list)")
    p_set.add_argument("--name", help="Parte do nome do monitor")
    p_set.add_argument("--all", action="store_true", help="Aplica para todos os monitores")
    p_set.set_defaults(func=cmd_set)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    monitors = enumerate_monitors()
    try:
        return args.func(monitors, args)
    finally:
        close_monitors(monitors)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except MonitorError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        raise SystemExit(1)
