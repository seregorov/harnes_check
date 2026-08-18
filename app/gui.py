"""Tkinter GUI для оффлайн-сверки BOM ↔ TCL."""
from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.pipeline import BomSession, TclSession, compare, cpn_x_counts, load_bom, load_tcl
from harness_check import __version__
from harness_check.report.save import default_reports_root


class HarnessCheckApp(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=12)
        self.master = master
        self.bom: BomSession | None = None
        self.tcl: TclSession | None = None
        self.reports_root = default_reports_root()

        self.bom_path = tk.StringVar()
        self.tcl_path = tk.StringVar()
        self.mode = tk.StringVar(value="1")
        self.cpn = tk.StringVar()
        self.status = tk.StringVar(value="Выберите BOM и TCL")

        self._build()
        self.pack(fill=tk.BOTH, expand=True)

    def _build(self) -> None:
        self.master.title(f"Проверка тест-программ (offline) v{__version__}")
        self.master.minsize(720, 520)

        files = ttk.LabelFrame(self, text="Файлы", padding=8)
        files.grid(row=0, column=0, sticky=tk.EW, pady=(0, 8))
        files.columnconfigure(1, weight=1)

        ttk.Label(files, text="BOM (Excel):").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(files, textvariable=self.bom_path).grid(
            row=0, column=1, sticky=tk.EW, padx=4
        )
        ttk.Button(files, text="Обзор…", command=self._pick_bom).grid(row=0, column=2)

        mode_fr = ttk.Frame(files)
        mode_fr.grid(row=1, column=1, sticky=tk.W, pady=(6, 0))
        ttk.Label(files, text="Режим BOM:").grid(row=1, column=0, sticky=tk.W, pady=(6, 0))
        ttk.Radiobutton(
            mode_fr, text="1 — цветной", variable=self.mode, value="1",
            command=self._reload_bom_if_needed,
        ).pack(side=tk.LEFT)
        ttk.Radiobutton(
            mode_fr, text="2 — инженерский", variable=self.mode, value="2",
            command=self._reload_bom_if_needed,
        ).pack(side=tk.LEFT, padx=(12, 0))

        ttk.Label(files, text="TCL / TSL:").grid(row=2, column=0, sticky=tk.W, pady=(6, 0))
        ttk.Entry(files, textvariable=self.tcl_path).grid(
            row=2, column=1, sticky=tk.EW, padx=4, pady=(6, 0)
        )
        ttk.Button(files, text="Обзор…", command=self._pick_tcl).grid(
            row=2, column=2, pady=(6, 0)
        )

        params = ttk.LabelFrame(self, text="Параметры", padding=8)
        params.grid(row=1, column=0, sticky=tk.EW, pady=(0, 8))
        params.columnconfigure(1, weight=1)

        ttk.Label(params, text="Колонка CPN:").grid(row=0, column=0, sticky=tk.W)
        self.cpn_combo = ttk.Combobox(
            params, textvariable=self.cpn, state="readonly"
        )
        self.cpn_combo.grid(row=0, column=1, sticky=tk.EW, padx=4)

        actions = ttk.LabelFrame(self, text="Действия", padding=8)
        actions.grid(row=2, column=0, sticky=tk.EW, pady=(0, 8))
        ttk.Button(actions, text="Сверить", command=self._run_compare).pack(side=tk.LEFT)
        ttk.Button(
            actions, text="Найти программу…", command=self._open_inbox
        ).pack(side=tk.LEFT, padx=8)
        ttk.Button(
            actions, text="Открыть папку отчётов", command=self._open_reports
        ).pack(side=tk.LEFT, padx=8)
        ttk.Button(actions, text="Очистить", command=self._clear).pack(side=tk.LEFT)
        ttk.Label(actions, textvariable=self.status).pack(side=tk.LEFT, padx=12)

        summary_fr = ttk.LabelFrame(self, text="Сводка", padding=8)
        summary_fr.grid(row=3, column=0, sticky=tk.NSEW)
        summary_fr.columnconfigure(0, weight=1)
        summary_fr.rowconfigure(0, weight=1)

        self.summary = tk.Text(summary_fr, height=22, wrap=tk.WORD)
        self.summary.grid(row=0, column=0, sticky=tk.NSEW)
        scroll = ttk.Scrollbar(summary_fr, command=self.summary.yview)
        scroll.grid(row=0, column=1, sticky=tk.NS)
        self.summary.configure(yscrollcommand=scroll.set)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

    def _set_summary(self, text: str) -> None:
        self.summary.delete("1.0", tk.END)
        self.summary.insert(tk.END, text)

    def _clear(self) -> None:
        self.bom = None
        self.tcl = None
        self.bom_path.set("")
        self.tcl_path.set("")
        self.mode.set("1")
        self.cpn.set("")
        self.cpn_combo["values"] = ()
        self.status.set("Выберите BOM и TCL")
        self._set_summary("")

    def _pick_bom(self) -> None:
        path = filedialog.askopenfilename(
            title="Выберите BOM",
            filetypes=[
                ("Excel", "*.xlsx *.xls"),
                ("Все файлы", "*.*"),
            ],
        )
        if path:
            self.bom_path.set(path)
            self._load_bom()

    def _pick_tcl(self) -> None:
        path = filedialog.askopenfilename(
            title="Выберите TCL/TSL",
            filetypes=[
                ("TCL/TSL", "*.tcl *.tsl"),
                ("Все файлы", "*.*"),
            ],
        )
        if path:
            self.tcl_path.set(path)
            self._load_tcl()

    def _reload_bom_if_needed(self) -> None:
        if self.bom_path.get().strip():
            self._load_bom()

    def _load_bom(self) -> None:
        path = self.bom_path.get().strip()
        if not path:
            messagebox.showwarning("BOM", "Укажите путь к Excel-файлу BOM")
            return
        try:
            self.bom = load_bom(path, self.mode.get())
            counts = cpn_x_counts(self.bom)
            labels = [f"{col}  (X={n})" for col, n in counts]
            self.cpn_combo["values"] = labels
            if labels:
                self.cpn_combo.current(0)
                self.cpn.set(labels[0])
            else:
                self.cpn.set("")
            self.status.set(
                f"BOM: {self.bom.file_name} | строк: {self.bom.df.shape[0]} | "
                f"CPN: {len(counts)}"
            )
            self._set_summary(
                f"BOM загружен: {self.bom.file_name}\n"
                f"Режим: {self.bom.mode}\n"
                f"Строк: {self.bom.df.shape[0]}\n"
                f"Колонки CPN:\n"
                + "\n".join(f"  • {lab}" for lab in labels)
            )
        except Exception as exc:
            self.bom = None
            messagebox.showerror("Ошибка BOM", str(exc))
            self.status.set("Ошибка загрузки BOM")

    def _load_tcl(self) -> None:
        path = self.tcl_path.get().strip()
        if not path:
            messagebox.showwarning("TCL", "Укажите путь к TCL/TSL")
            return
        try:
            self.tcl = load_tcl(path)
            dup_n = sum(1 for rows in self.tcl.tcl_data.values() if len(rows) > 1)
            msg = (
                f"TCL: {self.tcl.file_name} | соединений: {self.tcl.tcl_all} | "
                f"уникальных: {len(self.tcl.tcl_data)} | "
                f"удалённых: {len(self.tcl.deleted)}"
            )
            if dup_n:
                msg += f" | дублей: {dup_n}"
            self.status.set(msg)
            prev = self.summary.get("1.0", tk.END).rstrip()
            self._set_summary((prev + "\n\n" if prev else "") + msg)
        except Exception as exc:
            self.tcl = None
            messagebox.showerror("Ошибка TCL", str(exc))
            self.status.set("Ошибка загрузки TCL")

    def _selected_cpn(self) -> str | None:
        raw = self.cpn.get().strip()
        if not raw:
            return None
        # Combobox показывает "NAME  (X=N)" — берём имя до "  (X="
        if "  (X=" in raw:
            return raw.split("  (X=", 1)[0]
        return raw

    def _run_compare(self) -> None:
        if self.bom is None:
            messagebox.showwarning("Сверка", "Сначала загрузите BOM")
            return
        if self.tcl is None:
            messagebox.showwarning("Сверка", "Сначала загрузите TCL")
            return
        cpn = self._selected_cpn()
        if not cpn:
            messagebox.showwarning("Сверка", "Выберите колонку CPN")
            return
        try:
            result = compare(self.bom, self.tcl, cpn, self.reports_root)
            self.status.set(
                f"OK: {result.perfect} | ошибок: {len(result.errors)} | "
                f"нет в TCL: {len(result.missing)}"
            )
            self._set_summary(result.summary)
        except Exception as exc:
            messagebox.showerror("Ошибка сверки", str(exc))
            self.status.set("Ошибка сверки")

    def _open_inbox(self) -> None:
        from app.inbox_dialog import InboxDialog

        InboxDialog(self.master)

    def _open_reports(self) -> None:
        path = Path(self.reports_root)
        path.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=False)
        else:
            subprocess.run(["xdg-open", str(path)], check=False)


def run_app() -> None:
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "clam" in style.theme_names():
            style.theme_use("clam")
    except tk.TclError:
        pass
    HarnessCheckApp(root)
    root.mainloop()
