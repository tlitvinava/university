"""
Лабораторная работа №4, задача 18.

Окно задачи 18: сравнение многоканальной СМО (M/M/c) и объединённой
одноканальной СМО (M/M/1 с в c раз большей интенсивностью обслуживания).

Используется только стандартная библиотека Python (tkinter + math),
по образцу графических оболочек лабораторных работ №1–№3.
"""

import os
import tkinter as tk
from tkinter import ttk, scrolledtext

from queueing import mmc_characteristics, mm1_characteristics


class Task18Window(tk.Toplevel):
    """Окно задачи 18 — сравнение M/M/c и объединённой M/M/1."""

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Задача 18 — Сравнение многоканальной и одноканальной СМО")
        self.geometry("840x700")

        self.last_report = None

        self._build_inputs()
        self._build_table()
        self._build_report()

    # ------------------------------------------------------------------ #
    # Построение интерфейса
    # ------------------------------------------------------------------ #
    def _build_inputs(self):
        frame = ttk.LabelFrame(self, text="Исходные данные", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=8)

        ttk.Label(frame, text="λ, заявок/ч:").grid(row=0, column=0, sticky="e", padx=5)
        self.lam_entry = ttk.Entry(frame, width=8)
        self.lam_entry.insert(0, "4")
        self.lam_entry.grid(row=0, column=1, sticky="w", padx=5)

        ttk.Label(frame, text="t_обсл, ч:").grid(row=0, column=2, sticky="e", padx=5)
        self.t_entry = ttk.Entry(frame, width=8)
        self.t_entry.insert(0, "0.5")
        self.t_entry.grid(row=0, column=3, sticky="w", padx=5)

        ttk.Label(frame, text="Число каналов c:").grid(row=0, column=4, sticky="e", padx=5)
        self.c_entry = ttk.Entry(frame, width=8)
        self.c_entry.insert(0, "3")
        self.c_entry.grid(row=0, column=5, sticky="w", padx=5)

        ttk.Button(frame, text="Рассчитать",
                   command=self.run).grid(row=0, column=6, padx=12)

        self.save_btn = ttk.Button(frame, text="Сохранить отчёт",
                                   command=self.save, state=tk.DISABLED)
        self.save_btn.grid(row=0, column=7, padx=5)

    def _build_table(self):
        frame = ttk.LabelFrame(self, text="Результаты", padding=5)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        cols = ("metric", "three", "one", "change", "verdict")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        self.tree.heading("metric", text="Показатель")
        self.tree.heading("three", text="Три канала (M/M/c)")
        self.tree.heading("one", text="Один канал (M/M/1)")
        self.tree.heading("change", text="Изменение")
        self.tree.heading("verdict", text="Вывод")
        self.tree.column("metric", width=230, anchor="w")
        self.tree.column("three", width=150, anchor="center")
        self.tree.column("one", width=150, anchor="center")
        self.tree.column("change", width=130, anchor="center")
        self.tree.column("verdict", width=100, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True)

    def _build_report(self):
        self.text = scrolledtext.ScrolledText(self, height=14, wrap=tk.WORD,
                                              font=("Consolas", 10))
        self.text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.text.insert(tk.END, "Введите исходные данные и нажмите «Рассчитать».")
        self.text.config(state=tk.DISABLED)

    # ------------------------------------------------------------------ #
    # Логика
    # ------------------------------------------------------------------ #
    def _show_error(self, msg):
        """Показать сообщение об ошибке в области отчёта."""
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, msg)
        self.text.config(state=tk.DISABLED)
        self.save_btn.config(state=tk.DISABLED)

    @staticmethod
    def _verdict(v_one, v_three):
        """Вердикт сравнения по критерию «меньше = лучше»."""
        delta = v_one - v_three
        if delta < -1e-12:
            return "выгодно"
        if delta > 1e-12:
            return "невыгодно"
        return "одинаково"

    def _fill_table(self, rho3, P03, Lq3, Wq3, W3, rho1, P01, Lq1, Wq1, W1):
        """Заполнить таблицу результатов."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        rows = [
            ("Загрузка ρ", f"{rho3:.6f}", f"{rho1:.6f}",
             f"{rho1 - rho3:+.6f}", "—"),
            ("Вероятность простоя P0", f"{P03:.6f}", f"{P01:.6f}",
             f"{P01 - P03:+.6f}", "—"),
            ("Lq — длина очереди, заяв.", f"{Lq3:.6f}", f"{Lq1:.6f}",
             f"{Lq1 - Lq3:+.6f}", self._verdict(Lq1, Lq3)),
            ("Wq — время в очереди, ч", f"{Wq3:.6f}", f"{Wq1:.6f}",
             f"{Wq1 - Wq3:+.6f}", self._verdict(Wq1, Wq3)),
            ("Wq — время в очереди, мин", f"{Wq3 * 60:.6f}", f"{Wq1 * 60:.6f}",
             f"{(Wq1 - Wq3) * 60:+.6f}", self._verdict(Wq1, Wq3)),
            ("W — время в СМО, ч", f"{W3:.6f}", f"{W1:.6f}",
             f"{W1 - W3:+.6f}", self._verdict(W1, W3)),
            ("W — время в СМО, мин", f"{W3 * 60:.6f}", f"{W1 * 60:.6f}",
             f"{(W1 - W3) * 60:+.6f}", self._verdict(W1, W3)),
        ]
        for row in rows:
            self.tree.insert("", "end", values=row)

    def _format_report(self, lam, t_serv, mu, c, mu_combined,
                       Lq3, Wq3, W3, rho3, P03, Lq1, Wq1, W1, rho1, P01):
        """Сформировать текстовый отчёт с итоговым выводом."""
        v_lq = self._verdict(Lq1, Lq3)
        v_wq = self._verdict(Wq1, Wq3)
        v_w = self._verdict(W1, W3)

        lines = [
            "=== ЗАДАЧА 18: сравнение M/M/c и объединённой M/M/1 ===",
            f"λ = {lam:.6f} заявок/ч,  t_обсл = {t_serv:.6f} ч",
            f"μ = 1/t_обсл = {mu:.6f} заявок/ч на канал,  c = {c}",
            f"Объединённый канал: μ_combined = c·μ = {mu_combined:.6f} заявок/ч",
            "",
            f"Загрузка ρ:  M/M/{c}: {rho3:.6f}   |   M/M/1: {rho1:.6f}",
            f"Вероятность простоя P0:  {P03:.6f}   |   {P01:.6f}",
            "",
            "--- Сравнение по критериям (меньше = лучше) ---",
            f"1) Lq: {Lq3:.6f} → {Lq1:.6f} заяв.   =>  {v_lq}",
            f"2) Wq: {Wq3 * 60:.6f} → {Wq1 * 60:.6f} мин  =>  {v_wq}",
            f"3) W:  {W3 * 60:.6f} → {W1 * 60:.6f} мин  =>  {v_w}",
            "",
            "--- Итоговый вывод ---",
            f"По Lq:  {v_lq}",
            f"По Wq:  {v_wq}",
            f"По W:   {v_w}",
            "",
            "Объединение каналов в один «быстрый» выгодно ТОЛЬКО по суммарному "
            "времени пребывания заявки в системе (W), но НЕ выгодно по длине "
            "очереди (Lq) и времени ожидания (Wq): один канал обслуживает заявки "
            "строго последовательно, а параллельные каналы обслуживают их "
            "одновременно.",
        ]
        return "\n".join(lines)

    def run(self):
        """Прочитать входные данные, выполнить расчёт и показать результат."""
        try:
            lam = float(self.lam_entry.get().replace(",", "."))
            t_serv = float(self.t_entry.get().replace(",", "."))
            c = int(self.c_entry.get())
            if lam <= 0:
                raise ValueError("λ должно быть > 0")
            if t_serv <= 0:
                raise ValueError("t_обсл должно быть > 0")
            if c < 1:
                raise ValueError("c должно быть целым и >= 1")
        except ValueError as exc:
            self._show_error(f"Ошибка ввода: {exc}")
            return

        mu = 1.0 / t_serv              # интенсивность обслуживания одного канала
        mu_combined = c * mu           # объединённый канал в c раз быстрее

        try:
            Lq3, Wq3, W3, rho3, P03 = mmc_characteristics(lam, mu, c)
            Lq1, Wq1, W1, rho1 = mm1_characteristics(lam, mu_combined)
        except ValueError as exc:
            self._show_error(f"Расчёт невозможен: {exc}")
            return

        P01 = 1.0 - rho1

        self._fill_table(rho3, P03, Lq3, Wq3, W3, rho1, P01, Lq1, Wq1, W1)

        report = self._format_report(lam, t_serv, mu, c, mu_combined,
                                     Lq3, Wq3, W3, rho3, P03,
                                     Lq1, Wq1, W1, rho1, P01)
        self.last_report = report
        self.save_btn.config(state=tk.NORMAL)

        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, report)
        self.text.config(state=tk.DISABLED)

    def save(self):
        """Сохранить отчёт в файл task18_report.txt рядом со скриптом."""
        if self.last_report is None:
            return
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, "task18_report.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.last_report)
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, f"\nСохранено: {path}\n")
        self.text.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    Task18Window(root)
    root.mainloop()
