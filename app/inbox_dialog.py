"""Диалог поиска писем по OrdID и скачивания вложений."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app.mail_inbox import (
    InboxError,
    InboxMessage,
    SaveResult,
    dest_dir_for_order,
    normalize_ordid,
    save_attachments,
    search_order_messages,
)
from app.settings import project_root


def _open_path(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


class InboxDialog(tk.Toplevel):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.title("Найти программу по заказу")
        self.minsize(720, 480)
        self.transient(master)

        self._messages: list[InboxMessage] = []
        self._busy = False
        self._last_dest: Path | None = None

        self.ordid = tk.StringVar()
        self.status = tk.StringVar(value="Введите номер заказа (OrdID)")

        self._build()

    def _build(self) -> None:
        top = ttk.Frame(self, padding=8)
        top.pack(fill=tk.X)
        ttk.Label(top, text="Номер заказа:").pack(side=tk.LEFT)
        entry = ttk.Entry(top, textvariable=self.ordid, width=16)
        entry.pack(side=tk.LEFT, padx=6)
        entry.bind("<Return>", lambda _e: self._start_search())
        self.find_btn = ttk.Button(top, text="Найти", command=self._start_search)
        self.find_btn.pack(side=tk.LEFT)
        self.save_btn = ttk.Button(
            top, text="Скачать выбранные", command=self._start_save, state=tk.DISABLED
        )
        self.save_btn.pack(side=tk.LEFT, padx=(12, 0))
        self.folder_btn = ttk.Button(
            top, text="Открыть папку", command=self._open_folder, state=tk.DISABLED
        )
        self.folder_btn.pack(side=tk.LEFT, padx=6)

        ttk.Label(self, textvariable=self.status, padding=(8, 0)).pack(fill=tk.X)

        paned = ttk.Panedwindow(self, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        mail_fr = ttk.LabelFrame(paned, text="Письма", padding=4)
        att_fr = ttk.LabelFrame(paned, text="Вложения выбранного письма", padding=4)
        paned.add(mail_fr, weight=2)
        paned.add(att_fr, weight=1)

        self.mail_tree = ttk.Treeview(
            mail_fr,
            columns=("date", "subject", "files"),
            show="headings",
            selectmode="browse",
            height=8,
        )
        self.mail_tree.heading("date", text="Дата")
        self.mail_tree.heading("subject", text="Тема")
        self.mail_tree.heading("files", text="Файлы")
        self.mail_tree.column("date", width=130, stretch=False)
        self.mail_tree.column("subject", width=420)
        self.mail_tree.column("files", width=80, stretch=False)
        mail_scroll = ttk.Scrollbar(mail_fr, command=self.mail_tree.yview)
        self.mail_tree.configure(yscrollcommand=mail_scroll.set)
        self.mail_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        mail_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.mail_tree.bind("<<TreeviewSelect>>", self._on_mail_select)

        self.att_list = tk.Listbox(att_fr, selectmode=tk.EXTENDED, height=6)
        att_scroll = ttk.Scrollbar(att_fr, command=self.att_list.yview)
        self.att_list.configure(yscrollcommand=att_scroll.set)
        self.att_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        att_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        entry.focus_set()

    def _selected_message(self) -> InboxMessage | None:
        sel = self.mail_tree.selection()
        if not sel:
            return None
        idx = int(sel[0])
        if 0 <= idx < len(self._messages):
            return self._messages[idx]
        return None

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.find_btn.configure(state=state)
        has_mail = bool(self._messages) and not busy
        self.save_btn.configure(state=tk.NORMAL if has_mail else tk.DISABLED)

    def _start_search(self) -> None:
        if self._busy:
            return
        try:
            oid = normalize_ordid(self.ordid.get())
        except InboxError as exc:
            messagebox.showwarning("Поиск", str(exc), parent=self)
            return
        self._set_busy(True)
        self.status.set(f"Поиск писем по заказу {oid}…")
        self.mail_tree.delete(*self.mail_tree.get_children())
        self.att_list.delete(0, tk.END)
        self._messages = []

        def worker() -> None:
            err: str | None = None
            found: list[InboxMessage] = []
            try:
                found = search_order_messages(oid)
            except InboxError as exc:
                err = str(exc)
            except Exception as exc:
                err = f"Ошибка поиска писем: {exc}"
            self.after(0, lambda: self._on_search_done(found, err, oid))

        threading.Thread(target=worker, daemon=True).start()

    def _on_search_done(
        self, found: list[InboxMessage], err: str | None, oid: str
    ) -> None:
        self._set_busy(False)
        if err:
            self.status.set("Ошибка поиска")
            messagebox.showerror("Почта", err, parent=self)
            return
        self._messages = found
        for i, msg in enumerate(found):
            n_files = len(msg.attachments)
            self.mail_tree.insert(
                "",
                tk.END,
                iid=str(i),
                values=(msg.date, msg.subject, n_files),
            )
        if found:
            self.mail_tree.selection_set("0")
            self._on_mail_select()
            self.save_btn.configure(state=tk.NORMAL)
            self.status.set(f"Найдено писем: {len(found)} (заказ {oid})")
        else:
            self.status.set(f"Письма по заказу {oid} не найдены")

    def _on_mail_select(self, _event: object | None = None) -> None:
        self.att_list.delete(0, tk.END)
        msg = self._selected_message()
        if msg is None:
            return
        for att in msg.attachments:
            self.att_list.insert(tk.END, att.filename)
        if msg.attachments:
            self.att_list.selection_set(0, tk.END)

    def _start_save(self) -> None:
        if self._busy:
            return
        msg = self._selected_message()
        if msg is None:
            messagebox.showwarning("Скачать", "Выберите письмо", parent=self)
            return
        if not msg.attachments:
            messagebox.showinfo("Скачать", "У письма нет вложений", parent=self)
            return
        selected = [self.att_list.get(i) for i in self.att_list.curselection()]
        names = selected or [a.filename for a in msg.attachments]
        try:
            oid = normalize_ordid(self.ordid.get())
        except InboxError as exc:
            messagebox.showwarning("Скачать", str(exc), parent=self)
            return
        dest = dest_dir_for_order(oid, project_root())
        self._set_busy(True)
        self.status.set("Сохранение вложений…")

        def worker() -> None:
            err: str | None = None
            result = SaveResult(saved=[])
            try:
                result = save_attachments(msg.attachments, dest, names)
            except OSError as exc:
                err = f"Не удалось сохранить файлы: {exc}"
            except Exception as exc:
                err = f"Ошибка сохранения: {exc}"
            self.after(0, lambda: self._on_save_done(result, dest, err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_save_done(
        self, result: SaveResult, dest: Path, err: str | None
    ) -> None:
        self._set_busy(False)
        if self._messages:
            self.save_btn.configure(state=tk.NORMAL)
        if err:
            self.status.set("Ошибка сохранения")
            messagebox.showerror("Скачать", err, parent=self)
            return
        self._last_dest = dest
        self.folder_btn.configure(state=tk.NORMAL)
        n = len(result.saved)
        x = len(result.extracted)
        status = f"Сохранено файлов: {n} → {dest}"
        lines = [f"Сохранено файлов: {n}", str(dest)]
        if x:
            status = f"Сохранено: {n}, распаковано: {x} → {dest}"
            lines.append(f"Распаковано из zip: {x}")
        if result.unzip_errors:
            lines.append("Не удалось распаковать:")
            lines.extend(f"  {e}" for e in result.unzip_errors)
        self.status.set(status)
        messagebox.showinfo("Скачать", "\n".join(lines), parent=self)

    def _open_folder(self) -> None:
        if self._last_dest is None:
            try:
                oid = normalize_ordid(self.ordid.get())
            except InboxError:
                return
            self._last_dest = dest_dir_for_order(oid, project_root())
        try:
            _open_path(self._last_dest)
        except OSError as exc:
            messagebox.showerror("Папка", str(exc), parent=self)
