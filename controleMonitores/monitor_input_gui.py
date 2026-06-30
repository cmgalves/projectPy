#!/usr/bin/env python3
"""Interface desktop para trocar entrada de monitor (DP/HDMI) via DDC/CI."""

from __future__ import annotations

import ctypes
import sys
import traceback
import tkinter as tk
from tkinter import messagebox, ttk

from monitor_input_switch import (
    INPUT_LABELS,
    INPUT_VALUES,
    Monitor,
    MonitorError,
    close_monitors,
    enumerate_monitors,
    get_input_source,
    set_input_source,
)


DISPLAY_INPUTS = ["dp", "hdmi1", "hdmi2", "auto"]


def _show_fatal_error(title: str, exc: BaseException) -> None:
    details = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))

    try:
        messagebox.showerror(title, details)
    except tk.TclError:
        try:
            ctypes.windll.user32.MessageBoxW(0, details, title, 0x10)
        except Exception:
            pass

    print(details, file=sys.stderr)


class MonitorControlApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Controle de Monitores")
        self.geometry("780x450")
        self.minsize(700, 380)

        self.monitors: list[Monitor] = []
        self.input_var = tk.StringVar(value="hdmi1")
        self.status_var = tk.StringVar(value="Pronto")

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.refresh_monitors()

    def report_callback_exception(self, exc, val, tb):
        _show_fatal_error("Erro inesperado", val)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=14)
        root.pack(fill=tk.BOTH, expand=True)

        controls = ttk.Frame(root)
        controls.pack(fill=tk.X)

        ttk.Label(controls, text="Entrada:").pack(side=tk.LEFT)

        input_selector = ttk.Combobox(
            controls,
            textvariable=self.input_var,
            values=DISPLAY_INPUTS,
            width=12,
            state="readonly",
        )
        input_selector.pack(side=tk.LEFT, padx=(8, 16))

        ttk.Button(
            controls,
            text="Atualizar monitores",
            command=self.refresh_monitors,
        ).pack(side=tk.LEFT)

        ttk.Button(
            controls,
            text="Aplicar no selecionado",
            command=self.apply_selected,
        ).pack(side=tk.LEFT, padx=8)

        ttk.Button(
            controls,
            text="Aplicar em todos",
            command=self.apply_all,
        ).pack(side=tk.LEFT)

        ttk.Button(
            controls,
            text="DP",
            command=lambda: self.quick_switch("dp"),
        ).pack(side=tk.RIGHT)

        ttk.Button(
            controls,
            text="HDMI1",
            command=lambda: self.quick_switch("hdmi1"),
        ).pack(side=tk.RIGHT, padx=8)

        table_frame = ttk.Frame(root)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(12, 0))

        self.tree = ttk.Treeview(
            table_frame,
            columns=("index", "descricao", "entrada"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("index", text="Indice")
        self.tree.heading("descricao", text="Monitor")
        self.tree.heading("entrada", text="Entrada atual")

        self.tree.column("index", width=70, anchor="center")
        self.tree.column("descricao", width=470, anchor="w")
        self.tree.column("entrada", width=170, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        status = ttk.Label(root, textvariable=self.status_var, anchor="w")
        status.pack(fill=tk.X, pady=(10, 0))

    def _set_status(self, text: str) -> None:
        self.status_var.set(text)

    def _selected_input_value(self) -> int:
        key = self.input_var.get().lower().strip()
        if key not in INPUT_VALUES:
            raise MonitorError(f"Entrada invalida: {key}")
        return INPUT_VALUES[key]

    def _refresh_table(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for monitor in self.monitors:
            current = get_input_source(monitor)
            if current is None:
                label = "desconhecido"
            else:
                label = f"{INPUT_LABELS.get(current, 'custom')} (0x{current:02X})"

            self.tree.insert(
                "",
                tk.END,
                iid=str(monitor.index),
                values=(monitor.index, monitor.description, label),
            )

    def refresh_monitors(self) -> None:
        close_monitors(self.monitors)
        self.monitors = []

        try:
            self.monitors = enumerate_monitors()
            self._refresh_table()
            self._set_status(f"{len(self.monitors)} monitor(es) carregado(s)")
        except MonitorError as exc:
            self._set_status("Falha ao carregar monitores")
            messagebox.showerror("Erro", str(exc))

    def _get_selected_monitor(self) -> Monitor:
        selected = self.tree.selection()
        if not selected:
            raise MonitorError("Selecione um monitor na tabela")

        selected_index = int(selected[0])
        for monitor in self.monitors:
            if monitor.index == selected_index:
                return monitor

        raise MonitorError("Monitor selecionado nao encontrado")

    def apply_selected(self) -> None:
        try:
            monitor = self._get_selected_monitor()
            value = self._selected_input_value()
            set_input_source(monitor, value)
            self._refresh_table()
            self._set_status(f"Monitor {monitor.index} alterado para {self.input_var.get()}")
        except MonitorError as exc:
            messagebox.showerror("Erro", str(exc))

    def apply_all(self) -> None:
        try:
            value = self._selected_input_value()
            if not self.monitors:
                raise MonitorError("Nenhum monitor disponivel")

            for monitor in self.monitors:
                set_input_source(monitor, value)

            self._refresh_table()
            self._set_status(f"Todos os monitores alterados para {self.input_var.get()}")
        except MonitorError as exc:
            messagebox.showerror("Erro", str(exc))

    def quick_switch(self, input_name: str) -> None:
        self.input_var.set(input_name)
        self.apply_selected()

    def _on_close(self) -> None:
        close_monitors(self.monitors)
        self.destroy()


def main() -> int:
    app = MonitorControlApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except MonitorError as exc:
        _show_fatal_error("Erro ao iniciar", exc)
        raise SystemExit(1)
    except Exception as exc:
        _show_fatal_error("Erro ao iniciar", exc)
        raise SystemExit(1)
