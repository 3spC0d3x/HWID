#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-FileCopyrightText: 2026 3spC0d3x <https://github.com/3spC0d3x>
# SPDX-License-Identifier: LicenseRef-3spC0d3x-All-Rights-Reserved
# GHOST//IDE · HWID — obra original de 3spC0d3x. Prohibido redistribuir o
# eliminar este aviso sin permiso del autor (ver LICENSE).
"""
serial_checker_gui.py - Interfaz de ventana estilo GHOST//IDE para serial_checker.

Usa la misma lógica de lectura que serial_checker.py (collect / build_hwids),
solo cambia la presentación: una ventana HUD oscura en lugar de la terminal.
No modifica nada del sistema: solo consulta.

Sin dependencias externas (tkinter viene con Python en Windows).

Uso:
    pythonw serial_checker_gui.py             # con pantalla de arranque animada
    pythonw serial_checker_gui.py --no-anim   # sin animaciones
"""

__author__ = "3spC0d3x"
__copyright__ = "Copyright (c) 2026 3spC0d3x. Todos los derechos reservados."
__license__ = "LicenseRef-3spC0d3x-All-Rights-Reserved"
__url__ = "https://github.com/3spC0d3x"
__version__ = "1.0.0"

import json
import os
import random
import sys
import textwrap
import threading
import tkinter as tk
from tkinter import filedialog
import tkinter.font as tkfont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serial_checker as sc  # noqa: E402

# --------------------------------------------------------------------------
#  PALETA GHOST//IDE
# --------------------------------------------------------------------------
BG = "#030509"
WINE1 = "#4b0e1c"
WINE2 = "#1b0910"
PANEL = "#0a0c12"
PANEL2 = "#0d1018"
FIELD = "#05070b"
LINE = "#3a1420"      # bordes granate
LINE2 = "#1b1d28"     # separadores discretos
RED = "#ff405c"
CYAN = "#55f6ff"
YELLOW = "#f5e642"
TEXT = "#e6e8ee"
MUT = "#7d8294"
BAR_OFF = "#2a0f17"
GREEN = "#3dff8b"     # igual que el registro
BLUE = "#4d7cff"      # cambiado respecto al registro

# color por estado de comparación con el registro (ver serial_checker.compare_registro)
ST_COL = {"new": TEXT, "same": GREEN, "changed": BLUE, "kept": RED}
REG_MSG = {
    "new": (TEXT, "SIN REGISTRO PREVIO", "Primera ejecución: lectura guardada como referencia."),
    "same": (GREEN, "IGUAL QUE EL REGISTRO", "Todo coincide. Registro sobrescrito con la fecha de esta comprobación."),
    "changed": (BLUE, "TODO HA CAMBIADO", "Ningún componente coincide. Se conserva el registro anterior."),
    "partial": (RED, "CAMBIO PARCIAL", "Algunos componentes han cambiado y otros no. Se conserva el registro anterior."),
}

ANIM = "--no-anim" not in sys.argv
FRAME_MS = 30
TOP_H = 64           # alto reservado para la barra superior


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def blend(a, b, t):
    """Mezcla el color a hacia b en proporción t (0..1)."""
    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    return "#%02x%02x%02x" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def bg_at(y):
    """Color del degradado de fondo a la altura y (vino oscuro -> negro)."""
    if y <= 220:
        return blend(WINE1, WINE2, y / 220)
    if y <= 520:
        return blend(WINE2, BG, (y - 220) / 300)
    return BG


def pick_font(candidates, fallback):
    fams = set(tkfont.families())
    for name in candidates:
        if name in fams:
            return name
    return fallback


SCALARS = [
    ("CPU", "CPU_ProcessorId"),
    ("PLACA BASE", "BaseBoard_Serial"),
    ("BIOS", "BIOS_Serial"),
    ("SMBIOS UUID", "SMBIOS_UUID"),
    ("MACHINE GUID", "MachineGuid"),
]
FIELDS = SCALARS + [("DISCOS", "Disk_Serials"), ("MAC(S)", "MAC_Addresses")]

BOOT_LINES = ["INIT GHOST//IDE CORE", "LINK HARDWARE BUS", "ARM SCAN MODULE", "QUERY CIM + REGISTRY"]


def value_text(info, key):
    v = info.get(key, "")
    return ", ".join(v) if isinstance(v, list) else (v or "")


class App:
    def __init__(self, root):
        self.root = root
        root.title(f"GHOST//IDE · HWID v{__version__} — by {__author__}")
        root.configure(bg=BG)
        root.geometry("980x720")
        root.minsize(560, 520)

        self.f_disp = pick_font(["Bahnschrift SemiCondensed", "Bahnschrift", "Arial Narrow",
                                 "DejaVu Sans Condensed", "Liberation Sans Narrow"], "TkDefaultFont")
        self.f_mono = pick_font(["Consolas", "Cascadia Mono", "JetBrains Mono", "DejaVu Sans Mono",
                                 "Liberation Mono"], "TkFixedFont")
        self.mono10 = tkfont.Font(family=self.f_mono, size=10)
        self.char_w = max(1, self.mono10.measure("0"))
        self.line_h = self.mono10.metrics("linespace") + 2

        self.c = tk.Canvas(root, bg=BG, highlightthickness=0, bd=0)
        self.c.pack(fill="both", expand=True)

        # estado
        self.phase = "boot"          # boot | ready | error
        self.tab = "scan"            # scan | json
        self.info, self.hwids, self.error = None, None, ""
        self.cmp = None              # comparación con hwid_registro.json
        self.result = None           # lo deja el hilo de lectura
        self.typed = 0 if ANIM else sum(len(s) for s in BOOT_LINES)
        self.progress = 0.0
        self.reveal = 0 if ANIM else 10 ** 6
        self.ready_wait = 0
        self.glitch = 0
        self.next_glitch = random.randint(90, 180)
        self.toast, self.toast_t = "", 0
        self.scroll, self.content_h = 0, 0
        self.buttons, self.hover = [], None
        self.size = (0, 0)

        self.c.bind("<Configure>", self.on_resize)
        self.c.bind("<Motion>", self.on_motion)
        self.c.bind("<Button-1>", self.on_click)
        self.c.bind("<Leave>", lambda e: self.set_hover(None))
        root.bind("<MouseWheel>", self.on_wheel)
        root.bind("<Button-4>", lambda e: self.scroll_by(-60))
        root.bind("<Button-5>", lambda e: self.scroll_by(60))
        root.bind("<F5>", lambda e: self.rescan())
        root.bind("<Control-c>", lambda e: self.copy(self.hwids and self.hwids["HWID_stable"], "HWID ESTABLE"))

        self.start_scan()
        self.root.after(FRAME_MS, self.tick)

    # ------------------------------------------------------------ datos
    def start_scan(self):
        self.result = None

        def work():
            try:
                info = sc.collect()
                self.result = ("ok", info, sc.build_hwids(info))
            except Exception as exc:  # noqa: BLE001
                self.result = ("error", str(exc), None)

        threading.Thread(target=work, daemon=True).start()

    def rescan(self):
        if self.phase == "boot":
            return
        self.phase, self.progress, self.ready_wait = "boot", 0.0, 0
        self.reveal = 0 if ANIM else 10 ** 6
        self.scroll = 0
        self.start_scan()
        self.draw()

    def as_json(self):
        return json.dumps({**self.info, **self.hwids}, ensure_ascii=False, indent=2) if self.info else ""

    def copy(self, text, what):
        if not text:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.show_toast(what + " COPIADO")

    def save_json(self):
        if not self.info:
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Guardar informe JSON",
                                            defaultextension=".json", initialfile="hwid.json",
                                            filetypes=[("JSON", "*.json")])
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.as_json())
            self.show_toast("JSON GUARDADO")

    def accept_registro(self):
        """Fija la lectura actual como nueva referencia (sobrescribe el registro)."""
        if not self.info:
            return
        try:
            self.cmp = sc.check_registro(self.info, self.hwids, accept=True)
            self.cmp = sc.check_registro(self.info, self.hwids)   # ahora todo coincide -> verde
            self.show_toast("REGISTRO ACTUALIZADO")
        except Exception as exc:  # noqa: BLE001
            self.show_toast("NO SE PUDO GUARDAR: " + str(exc)[:40])

    def show_toast(self, msg):
        self.toast, self.toast_t = msg, 70
        self.draw()

    # ------------------------------------------------------------ bucle
    def tick(self):
        dirty = False
        if self.phase == "boot":
            total = sum(len(s) for s in BOOT_LINES)
            if self.typed < total:
                self.typed = min(total, self.typed + 2)
            elif self.result is None:
                self.progress += (0.9 - self.progress) * 0.06
            else:
                self.progress = min(1.0, self.progress + (0.08 if ANIM else 1))
                if self.progress >= 1.0:
                    self.ready_wait += 1
                    if self.ready_wait > (8 if ANIM else 0):
                        self.finish_scan()
            dirty = True
        elif self.phase == "ready" and self.reveal < 10 ** 6:
            self.reveal += 9
            if self.reveal > 900:
                self.reveal = 10 ** 6
            dirty = True
        if ANIM:
            if self.glitch:
                self.glitch -= 1
                dirty = True
            else:
                self.next_glitch -= 1
                if self.next_glitch <= 0:
                    self.glitch, self.next_glitch = 4, random.randint(110, 220)
                    dirty = True
        if self.toast_t:
            self.toast_t -= 1
            dirty = True
        if dirty:
            self.draw()
        self.root.after(FRAME_MS, self.tick)

    def finish_scan(self):
        kind, a, b = self.result
        if kind == "ok":
            self.info, self.hwids, self.phase = a, b, "ready"
            try:
                self.cmp = sc.check_registro(a, b)
            except Exception as exc:  # noqa: BLE001
                self.cmp = sc.compare_registro(a, b, None)
                self.cmp.update(saved=False, save_error=str(exc), path=sc.REGISTRO_PATH)
        else:
            self.error, self.phase = a, "error"

    # ------------------------------------------------------------ eventos
    def on_resize(self, e):
        if (e.width, e.height) != self.size:
            self.size = (e.width, e.height)
            self.draw_bg()
            self.draw()

    def hit(self, x, y):
        for (x1, y1, x2, y2, bid, _cb) in reversed(self.buttons):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return bid
        return None

    def set_hover(self, bid):
        if bid != self.hover:
            self.hover = bid
            self.c.configure(cursor="hand2" if bid else "")
            self.draw()

    def on_motion(self, e):
        self.set_hover(self.hit(e.x, e.y))

    def on_click(self, e):
        bid = self.hit(e.x, e.y)
        for (_x1, _y1, _x2, _y2, b, cb) in self.buttons:
            if b == bid:
                cb()
                break

    def on_wheel(self, e):
        self.scroll_by(-int(e.delta / 120) * 60)

    def scroll_by(self, dy):
        h = self.c.winfo_height()
        max_scroll = max(0, self.content_h - (h - TOP_H))
        new = max(0, min(max_scroll, self.scroll + dy))
        if new != self.scroll:
            self.scroll = new
            self.draw()

    # ------------------------------------------------------------ dibujo base
    @staticmethod
    def clipped(x1, y1, x2, y2, cut, corners=("tr", "bl")):
        pts = [x1, y1]
        if "tr" in corners:
            pts += [x2 - cut, y1, x2, y1 + cut]
        else:
            pts += [x2, y1]
        pts += [x2, y2]
        if "bl" in corners:
            pts += [x1 + cut, y2, x1, y2 - cut]
        else:
            pts += [x1, y2]
        return pts

    def draw_bg_band(self, y_from, y_to, tag):
        w = self.c.winfo_width()
        c = self.c
        for y in range(y_from, y_to, 4):
            col = bg_at(y)
            c.create_rectangle(0, y, w, y + 4, fill=col, outline="", tags=tag)
            # scanline tenue
            c.create_line(0, y, w, y, fill=blend(col, "#ffffff", 0.025), tags=tag)
        # rejilla 48px muy tenue en rojo
        for x in range(0, w, 48):
            for seg in range(y_from - y_from % 48, y_to, 48):
                ys, ye = max(seg, y_from), min(seg + 48, y_to)
                if ye > ys:
                    c.create_line(x, ys, x, ye, fill=blend(bg_at(seg + 24), RED, 0.06), tags=tag)
        for y in range(y_from - y_from % 48, y_to, 48):
            if y >= y_from:
                c.create_line(0, y, w, y, fill=blend(bg_at(y), RED, 0.06), tags=tag)

    def draw_bg(self):
        self.c.delete("bg")
        self.draw_bg_band(0, self.c.winfo_height() + 4, "bg")
        self.c.tag_lower("bg")

    def panel(self, x1, y1, x2, y2, title=None, tag_txt=None, accent=LINE):
        c = self.c
        # sombra luminosa contenida
        c.create_polygon(self.clipped(x1 - 2, y1 - 2, x2 + 2, y2 + 2, 14), fill="",
                         outline=blend(BG, RED, 0.10), tags="fg")
        c.create_polygon(self.clipped(x1, y1, x2, y2, 12), fill=PANEL, outline=accent, tags="fg")
        if title:
            c.create_text(x1 + 16, y1 + 20, text=title.upper(), anchor="w", fill=TEXT,
                          font=(self.f_disp, 14, "bold"), tags="fg")
            if tag_txt:
                c.create_text(x2 - 22, y1 + 21, text=tag_txt, anchor="e", fill=RED,
                              font=(self.f_mono, 8), tags="fg")
            c.create_line(x1 + 16, y1 + 38, x2 - 16, y1 + 38, fill=LINE2, tags="fg")
            c.create_line(x1 + 16, y1 + 38, x1 + 64, y1 + 38, fill=RED, tags="fg")
            return y1 + 50
        return y1 + 16

    def button(self, x, y, label, cb, bid, kind="", w=None):
        c = self.c
        f = (self.f_mono, 9, "bold")
        tw = tkfont.Font(family=self.f_mono, size=9, weight="bold").measure(label)
        w = w or tw + 36
        h = 32
        hov = self.hover == bid
        if kind == "main":
            fill, out, fg_ = (blend(YELLOW, "#ffffff", 0.12) if hov else YELLOW), YELLOW, "#16140a"
            c.create_polygon(self.clipped(x - 2, y - 2, x + w + 2, y + h + 2, 10), fill="",
                             outline=blend(BG, YELLOW, 0.35), tags="fg")
        elif kind == "warn":
            fill, out, fg_ = (blend(PANEL2, RED, 0.12) if hov else PANEL2), RED, RED
        else:
            fill, out, fg_ = PANEL2, (CYAN if hov else LINE), (CYAN if hov else TEXT)
        c.create_polygon(self.clipped(x, y, x + w, y + h, 8), fill=fill, outline=out, tags="fg")
        c.create_text(x + w / 2, y + h / 2, text=label, fill=fg_, font=f, tags="fg")
        self.buttons.append((x, y, x + w, y + h, bid, cb))
        return x + w

    def title_text(self, x, y, size, anchor="w"):
        """GHOST//IDE con las barras en rojo y glitch ocasional."""
        c = self.c
        font = (self.f_disp, size, "bold")
        fobj = tkfont.Font(family=self.f_disp, size=size, weight="bold")
        parts = [("GHOST", TEXT), ("//", RED), ("IDE", TEXT)]
        total = sum(fobj.measure(p) for p, _ in parts)
        x0 = x - total / 2 if anchor == "center" else x
        if self.glitch:
            off = random.choice([2, 3, -2])
            c.create_text(x0 - off, y, text="GHOST//IDE", anchor="w", fill=RED, font=font, tags="fg")
            c.create_text(x0 + off, y + 1, text="GHOST//IDE", anchor="w", fill=CYAN, font=font, tags="fg")
            # franja de corte horizontal
            band_y = y + random.randint(-size // 2, size // 2)
            c.create_rectangle(x0 - 6, band_y, x0 + total + 6, band_y + 2, fill=blend(BG, CYAN, 0.5),
                               outline="", tags="fg")
        cx = x0
        for p, col in parts:
            c.create_text(cx, y, text=p, anchor="w", fill=col, font=font, tags="fg")
            cx += fobj.measure(p)
        return x0 + total

    # ------------------------------------------------------------ dibujo principal
    def draw(self):
        c = self.c
        w, h = c.winfo_width(), c.winfo_height()
        if w < 10:
            return
        c.delete("fg")
        self.buttons = []
        m = 12 if w < 700 else 18

        if self.phase == "boot":
            self.scroll = 0
            self.draw_boot(w, h, m)
        else:
            y = TOP_H + 8 - self.scroll
            y_end = self.draw_ready(w, m, y) if self.phase == "ready" else self.draw_error(w, m, y)
            self.content_h = y_end + self.scroll - TOP_H + 16
            max_scroll = max(0, self.content_h - (h - TOP_H))
            if self.scroll > max_scroll:
                self.scroll = max_scroll
            # el contenido que se desplaza bajo la barra queda oculto por el fondo
            buttons_visible = [b for b in self.buttons if b[3] > TOP_H]
            self.buttons = buttons_visible
            self.draw_bg_band(0, TOP_H, "fg")
            self.draw_scrollbar(w, h)
        self.draw_topbar(w, m)
        if self.toast_t:
            self.draw_toast(w, h)

    def draw_topbar(self, w, m):
        c = self.c
        x1, y1, x2, y2 = m, 10, w - m, 54
        c.create_polygon([x1, y1, x2 - 14, y1, x2, y1 + 14, x2, y2, x1, y2],
                         fill=blend(PANEL, WINE2, 0.25), outline=LINE, tags="fg")
        status, col = {"boot": ("ESCANEANDO", YELLOW), "ready": ("LISTO", CYAN),
                       "error": ("ERROR", RED)}[self.phase]
        c.create_rectangle(x1 + 14, 28, x1 + 22, 36, fill=col, outline=col, tags="fg")
        end = self.title_text(x1 + 34, 32, 17)
        if w >= 640:
            c.create_text(end + 16, 27, text="HARDWARE SERIAL SCANNER", anchor="w", fill=MUT,
                          font=(self.f_mono, 8), tags="fg")
            c.create_text(end + 16, 40, text="BY ", anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg")
            c.create_text(end + 16 + tkfont.Font(family=self.f_mono, size=8).measure("BY "), 40, text=__author__,
                          anchor="w", fill=YELLOW, font=(self.f_mono, 8, "bold"), tags="fg")
        c.create_text(x2 - 22, 33, text=status, anchor="e", fill=col, font=(self.f_mono, 9, "bold"), tags="fg")
        if w >= 520:
            c.create_text(x2 - 22 - tkfont.Font(family=self.f_mono, size=9, weight="bold").measure(status) - 10,
                          33, text="ESTADO", anchor="e", fill=MUT, font=(self.f_mono, 8), tags="fg")

    def draw_scrollbar(self, w, h):
        view = h - TOP_H
        if self.content_h <= view:
            return
        track_y1, track_y2 = TOP_H + 6, h - 6
        frac = view / self.content_h
        bar_h = max(30, (track_y2 - track_y1) * frac)
        pos = self.scroll / max(1, self.content_h - view)
        by = track_y1 + (track_y2 - track_y1 - bar_h) * pos
        self.c.create_line(w - 5, track_y1, w - 5, track_y2, fill=LINE2, tags="fg")
        self.c.create_rectangle(w - 7, by, w - 3, by + bar_h, fill=RED, outline="", tags="fg")

    def draw_toast(self, w, h):
        c = self.c
        tw = tkfont.Font(family=self.f_mono, size=9, weight="bold").measure(self.toast) + 40
        x1, y1 = w - tw - 24, h - 58
        c.create_polygon(self.clipped(x1, y1, x1 + tw, y1 + 34, 8), fill=PANEL, outline=CYAN, tags="fg")
        c.create_rectangle(x1 + 12, y1 + 14, x1 + 18, y1 + 20, fill=CYAN, outline="", tags="fg")
        c.create_text(x1 + 26, y1 + 17, text=self.toast, anchor="w", fill=CYAN,
                      font=(self.f_mono, 9, "bold"), tags="fg")

    # ------------------------------------------------------------ pantalla de inicio
    def draw_boot(self, w, h, m):
        c = self.c
        pw = min(600, w - 2 * m)
        ph = 330
        x1 = (w - pw) / 2
        y1 = max(TOP_H + 10, (h - ph) / 2 + 10)
        x2, y2 = x1 + pw, y1 + ph
        self.panel(x1, y1, x2, y2, accent=LINE)
        c.create_text(x1 + 22, y1 + 22, text="SISTEMA // ARRANQUE", anchor="w", fill=RED,
                      font=(self.f_mono, 8), tags="fg")
        self.title_text(x1 + 22, y1 + 62, 30)
        c.create_text(x1 + 24, y1 + 94, text="HARDWARE SERIAL SCANNER", anchor="w", fill=CYAN,
                      font=(self.f_mono, 10), tags="fg")
        c.create_text(x2 - 24, y1 + 22, text=f"v{__version__} · BY {__author__}", anchor="e", fill=YELLOW,
                      font=(self.f_mono, 8, "bold"), tags="fg")
        c.create_line(x1 + 22, y1 + 114, x2 - 22, y1 + 114, fill=LINE2, tags="fg")

        # líneas de arranque tecleadas
        left = self.typed
        ly = y1 + 136
        for line in BOOT_LINES:
            shown = line[:max(0, left)]
            left -= len(line)
            if not shown:
                break
            c.create_text(x1 + 24, ly, text=">", anchor="w", fill=MUT, font=(self.f_mono, 10), tags="fg")
            c.create_text(x1 + 42, ly, text=shown, anchor="w", fill=TEXT, font=(self.f_mono, 10), tags="fg")
            if len(shown) == len(line):
                c.create_text(x2 - 24, ly, text="[ OK ]", anchor="e", fill=CYAN,
                              font=(self.f_mono, 10, "bold"), tags="fg")
            else:
                cx = x1 + 42 + self.mono10.measure(shown) + 2
                c.create_rectangle(cx, ly - 7, cx + 7, ly + 7, fill=CYAN, outline="", tags="fg")
            ly += 24

        # barra de escaneo rojo/cian
        by = y2 - 52
        c.create_text(x1 + 24, by + 7, text="SCAN", anchor="w", fill=MUT, font=(self.f_mono, 9), tags="fg")
        bx1, bx2 = x1 + 70, x2 - 72
        seg = 8
        n = max(1, int((bx2 - bx1) / seg))
        filled = int(n * self.progress)
        for i in range(n):
            col = (RED if i % 2 == 0 else CYAN) if i < filled else BAR_OFF
            c.create_rectangle(bx1 + i * seg, by, bx1 + i * seg + 5, by + 14, fill=col, outline="", tags="fg")
        c.create_text(x2 - 24, by + 7, text=f"{int(self.progress * 100):3d}%", anchor="e", fill=TEXT,
                      font=(self.f_mono, 10, "bold"), tags="fg")

    # ------------------------------------------------------------ resultados
    def draw_tabs(self, x, y):
        c = self.c
        tabs = [("scan", "ESCANEO"), ("json", "JSON")]
        for key, label in tabs:
            tw = 120
            active = self.tab == key
            hov = self.hover == "tab_" + key
            out = CYAN if active else (blend(LINE, CYAN, 0.5) if hov else LINE)
            c.create_polygon(self.clipped(x, y, x + tw, y + 32, 8, ("tr",)), fill=PANEL2 if active else PANEL,
                             outline=out, tags="fg")
            if active:
                c.create_line(x + 1, y + 31, x + tw - 1, y + 31, fill=CYAN, width=2, tags="fg")
            c.create_text(x + tw / 2, y + 16, text=label, fill=CYAN if active else (TEXT if hov else MUT),
                          font=(self.f_mono, 9, "bold"), tags="fg")
            self.buttons.append((x, y, x + tw, y + 32, "tab_" + key, lambda k=key: self.set_tab(k)))
            x += tw + 6
        return y + 32

    def set_tab(self, key):
        self.tab, self.scroll = key, 0
        self.draw()

    def draw_stats(self, x1, x2, y):
        c = self.c
        info = self.info
        read = sum(1 for _l, k in FIELDS if value_text(info, k))
        mode = self.cmp["mode"] if self.cmp else "new"
        reg_col, reg_txt = {"new": (TEXT, "NUEVO"), "same": (GREEN, "IGUAL"),
                            "changed": (BLUE, "CAMBIO"), "partial": (RED, "PARCIAL")}[mode]
        stats = [("LEÍDOS", f"{read}/{len(FIELDS)}", CYAN), ("DISCOS", str(len(info["Disk_Serials"])), CYAN),
                 ("MACS", str(len(info["MAC_Addresses"])), CYAN), ("REGISTRO", reg_txt, reg_col)]
        cols = 4 if x2 - x1 >= 560 else 2
        gap = 8
        tw = (x2 - x1 - gap * (cols - 1)) / cols
        th = 62
        for i, (label, val, col) in enumerate(stats):
            r, k = divmod(i, cols)
            sx, sy = x1 + k * (tw + gap), y + r * (th + gap)
            c.create_rectangle(sx, sy, sx + tw, sy + th, fill=blend(PANEL, BG, 0.3), outline=LINE2, tags="fg")
            c.create_line(sx, sy, sx + 18, sy, fill=col, tags="fg")
            c.create_text(sx + 12, sy + 16, text=label, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg")
            c.create_text(sx + 12, sy + 42, text=val, anchor="w", fill=col, font=(self.f_disp, 22, "bold"), tags="fg")
        rows = (len(stats) + cols - 1) // cols
        return y + rows * th + (rows - 1) * gap

    # ---- filas: (etiqueta, valor, color, descripción | None, tachado)
    def build_hw_rows(self):
        info, cmp = self.info, self.cmp or sc.compare_registro(self.info, self.hwids, None)
        col = lambda st: ST_COL.get(st, CYAN)  # noqa: E731
        rows = [(label, info[key], col(cmp["fields"].get(key)), None, False) for label, key in SCALARS]
        disks = info.get("Disk_Details") or [{"serial": s} for s in info["Disk_Serials"]]
        if not disks:
            rows.append(("DISCOS", "", TEXT, None, False))
        for i, d in enumerate(disks, 1):
            rows.append((f"DISCO {i}", d["serial"], col(cmp["disks"].get(d["serial"])), sc.disk_label(d), False))
        for d in cmp["removed_disks"]:
            desc = "YA NO DETECTADO" + (" · " + sc.disk_label(d) if d.get("model") else "")
            rows.append(("DISCO RETIRADO", d.get("serial", ""), BLUE, desc, True))
        macs = info.get("MAC_Details") or [{"mac": m} for m in info["MAC_Addresses"]]
        if not macs:
            rows.append(("MAC(S)", "", TEXT, None, False))
        for i, m in enumerate(macs, 1):
            rows.append((f"MAC {i}", m["mac"], col(cmp["macs"].get(m["mac"].upper())), sc.mac_label(m), False))
        for m in cmp["removed_macs"]:
            desc = "YA NO DETECTADA" + (" · " + sc.mac_label(m) if (m.get("name") or m.get("conn")) else "")
            rows.append(("MAC RETIRADA", m.get("mac", ""), BLUE, desc, True))
        return rows

    def build_hwid_rows(self):
        st = (self.cmp or {}).get("hwids", {})
        return [("ESTABLE", self.hwids["HWID_stable"], ST_COL.get(st.get("HWID_stable"), YELLOW), None, False),
                ("COMPLETO", self.hwids["HWID_full"], ST_COL.get(st.get("HWID_full"), YELLOW), None, False)]

    def _row_geom(self, x1, x2):
        label_w = 128 if x2 - x1 >= 520 else 104
        vx = x1 + 16 + label_w + 18
        return label_w, vx, max(8, int((x2 - 16 - vx) / self.char_w))

    def _row_lines(self, value, desc, max_chars):
        lines = textwrap.wrap(value or "(VACÍO)", width=max_chars, break_long_words=True,
                              break_on_hyphens=False) or [""]
        dlines = textwrap.wrap(desc, width=max_chars + 8) if desc else []
        return lines, dlines

    def panel_measure(self, x1, x2, rows):
        _lw, _vx, max_chars = self._row_geom(x1, x2)
        total = 46
        for _l, value, _c, desc, _s in rows:
            lines, dlines = self._row_lines(value, desc, max_chars)
            total += len(lines) * self.line_h + len(dlines) * 15 + 14
        return total + 10

    def rows_block(self, x1, x2, y, rows, budget):
        """Dibuja filas etiqueta | valor (+ descripción) con ajuste de línea y revelado progresivo."""
        c = self.c
        label_w, vx, max_chars = self._row_geom(x1, x2)
        for label, value, colr, desc, strike in rows:
            shown = value if value else "(VACÍO)"
            vis = shown[:max(0, budget)]
            budget -= len(shown)
            lines, dlines = self._row_lines(value, desc, max_chars)
            row_h = len(lines) * self.line_h + len(dlines) * 15 + 14
            mid = y + 7 + self.line_h / 2
            # marcador de estado + etiqueta
            c.create_rectangle(x1 + 16, mid - 3, x1 + 21, mid + 2, fill=colr, outline="", tags="fg")
            c.create_text(x1 + 28, mid, text=label, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg")
            c.create_text(x1 + 16 + label_w, mid, text="│", anchor="w", fill=LINE, font=(self.f_mono, 10), tags="fg")
            font = (self.f_mono, 10, "overstrike") if strike else self.mono10
            pos = 0
            for i, ln in enumerate(lines):
                part = vis[pos:pos + len(ln)]
                pos += len(ln)
                while pos < len(shown) and shown[pos] == " ":
                    pos += 1
                if part:
                    c.create_text(vx, mid + i * self.line_h, text=part, anchor="w", fill=colr, font=font, tags="fg")
            dy = y + 7 + len(lines) * self.line_h + 6
            for ln in dlines:
                c.create_text(vx, dy, text=ln, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg")
                dy += 15
            c.create_line(x1 + 16, y + row_h, x2 - 16, y + row_h, fill=LINE2, tags="fg")
            y += row_h
        return y, budget

    def draw_registro(self, x1, x2, y):
        """Panel con el resultado de la comparación con hwid_registro.json."""
        c = self.c
        cmp = self.cmp
        if not cmp:
            return y
        col, head, text = REG_MSG[cmp["mode"]]
        if cmp["mode"] in ("changed", "partial") and cmp.get("saved"):
            text = "Nueva lectura fijada como referencia."
        extra = []
        if cmp["mode"] == "partial":
            extra.append(f"{cmp['n_changed']} CAMBIADO(S) · {cmp['n_same']} SE MANTIENEN")
        if cmp.get("first_saved"):
            extra.append("REGISTRO DESDE " + cmp["first_saved"].replace("T", " "))
        if cmp.get("save_error"):
            extra.append("NO SE PUDO GUARDAR: " + cmp["save_error"])
        max_chars = max(8, int((x2 - x1 - 40) / self.char_w))
        tlines = textwrap.wrap(text, width=max_chars)
        show_btn = cmp["mode"] in ("changed", "partial") and not cmp.get("saved")
        ph = 50 + 26 + len(tlines) * self.line_h + len(extra) * 16 + 34 + (46 if show_btn else 0)
        self.panel(x1, y, x2, y + ph, "Registro", "// " + os.path.basename(cmp.get("path", "hwid_registro.json")),
                   accent=blend(LINE, col, 0.35))
        ly = y + 62
        c.create_rectangle(x1 + 20, ly - 5, x1 + 30, ly + 5, fill=col, outline="", tags="fg")
        c.create_text(x1 + 40, ly, text=head, anchor="w", fill=col, font=(self.f_disp, 15, "bold"), tags="fg")
        ly += 24
        for ln in tlines:
            c.create_text(x1 + 20, ly, text=ln, anchor="w", fill=TEXT, font=self.mono10, tags="fg")
            ly += self.line_h
        for ln in extra:
            c.create_text(x1 + 20, ly + 2, text=ln, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg")
            ly += 16
        # leyenda de colores
        ly += 12
        lx = x1 + 20
        for color, lab in [(TEXT, "SIN REGISTRO"), (GREEN, "IGUAL"), (BLUE, "CAMBIADO"),
                           (RED, "SE MANTIENE (CAMBIO PARCIAL)")]:
            fw = tkfont.Font(family=self.f_mono, size=8).measure(lab)
            if lx + 16 + fw > x2 - 16:
                lx, ly = x1 + 20, ly + 16
            c.create_rectangle(lx, ly - 4, lx + 8, ly + 4, fill=color, outline="", tags="fg")
            c.create_text(lx + 14, ly, text=lab, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg")
            lx += 14 + fw + 18
        if show_btn:
            self.button(x1 + 20, ly + 18, "FIJAR COMO NUEVO REGISTRO", self.accept_registro, "accept", kind="main")
        return max(y + ph, ly + 30)

    def draw_ready(self, w, m, y):
        x1, x2 = m, w - m - 8
        y = self.draw_tabs(x1, y) + 12
        if self.tab == "json":
            return self.draw_json(x1, x2, y)

        y = self.draw_stats(x1, x2, y) + 14
        y = self.draw_registro(x1, x2, y) + 14
        budget = self.reveal

        hw_rows = self.build_hw_rows()
        top = y
        ys = self.panel_measure(x1, x2, hw_rows)
        self.panel(x1, top, x2, top + ys, "Identificadores de hardware", "// SOLO LECTURA")
        y, budget = self.rows_block(x1, x2, top + 46, hw_rows, budget)
        y = top + ys + 14

        hw = self.build_hwid_rows()
        top = y
        ph = self.panel_measure(x1, x2, hw) + 52
        self.panel(x1, top, x2, top + ph, "HWID combinado", "// SHA-256", accent=blend(LINE, YELLOW, 0.25))
        y, budget = self.rows_block(x1, x2, top + 46, hw, budget)
        bx = x1 + 16
        bx = self.button(bx, y + 10, "COPIAR ESTABLE", lambda: self.copy(self.hwids["HWID_stable"], "HWID ESTABLE"),
                         "cp_stable") + 8
        self.button(bx, y + 10, "COPIAR COMPLETO", lambda: self.copy(self.hwids["HWID_full"], "HWID COMPLETO"),
                    "cp_full")
        y = top + ph
        self.c.create_text(x1 + 16, y + 16, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg",
                           text="ESTABLE = CPU + PLACA + SMBIOS + MACHINEGUID  ·  COMPLETO += DISCOS + MACS")
        y += 34
        return self.draw_actions(x1, y)

    def draw_actions(self, x1, y):
        bx = self.button(x1, y, "RE-ESCANEAR  [F5]", self.rescan, "rescan", kind="main") + 10
        bx = self.button(bx, y, "COPIAR JSON", lambda: self.copy(self.as_json(), "JSON"), "cp_json") + 10
        self.button(bx, y, "GUARDAR JSON", self.save_json, "save_json")
        y += 48
        self.c.create_text(x1, y, anchor="w", fill=MUT, font=(self.f_mono, 8), tags="fg",
                           text=f"SOLO CONSULTA · NO MODIFICA EL SISTEMA  ·  © 2026 {__author__} · "
                                f"{__url__.replace('https://', '')}")
        return y + 10

    def draw_json(self, x1, x2, y):
        text = self.as_json()
        max_chars = max(8, int((x2 - x1 - 40) / self.char_w))
        lines = []
        for ln in text.splitlines():
            lines += textwrap.wrap(ln, width=max_chars, break_long_words=True, subsequent_indent="    ") or [""]
        ph = 46 + len(lines) * self.line_h + 24
        self.panel(x1, y, x2, y + ph, "Informe JSON", "// --json")
        ly = y + 56
        for ln in lines:
            key = ln.strip().startswith('"') and '":' in ln
            if key:
                k, rest = ln.split('":', 1)
                self.c.create_text(x1 + 20, ly, text=k + '":', anchor="w", fill=MUT, font=self.mono10, tags="fg")
                kx = x1 + 20 + self.mono10.measure(k + '":')
                col = YELLOW if "HWID" in k else CYAN
                self.c.create_text(kx, ly, text=rest, anchor="w", fill=col, font=self.mono10, tags="fg")
            else:
                self.c.create_text(x1 + 20, ly, text=ln, anchor="w",
                                   fill=CYAN if ln.strip().startswith('"') else MUT, font=self.mono10, tags="fg")
            ly += self.line_h
        return self.draw_actions(x1, y + ph + 14)

    def draw_error(self, w, m, y):
        x1, x2 = m, w - m - 8
        c = self.c
        max_chars = max(8, int((x2 - x1 - 40) / self.char_w))
        msg = textwrap.wrap(self.error or "Error desconocido", width=max_chars) or [""]
        hint = textwrap.wrap("Ejecútalo en Windows y, si algún campo sale vacío, prueba como Administrador.",
                             width=max_chars)
        ph = 50 + (len(msg) + len(hint)) * self.line_h + 74
        self.panel(x1, y, x2, y + ph, "Fallo de lectura", "// ERROR", accent=RED)
        ly = y + 56
        for ln in msg:
            c.create_text(x1 + 20, ly, text=ln, anchor="w", fill=RED, font=self.mono10, tags="fg")
            ly += self.line_h
        ly += 6
        for ln in hint:
            c.create_text(x1 + 20, ly, text=ln, anchor="w", fill=MUT, font=self.mono10, tags="fg")
            ly += self.line_h
        self.button(x1 + 20, ly + 10, "REINTENTAR", self.rescan, "retry", kind="warn")
        return y + ph


def dark_titlebar(root):
    """Barra de título oscura en Windows 10/11 (si el sistema lo permite)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        dwm = ctypes.windll.dwmapi
        on = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), 4)            # modo oscuro
        caption = ctypes.c_int(0x00120C0A)                                   # #0a0c12 (BGR)
        border = ctypes.c_int(0x0020143A)                                    # #3a1420 (BGR)
        text = ctypes.c_int(0x00EEE8E6)                                      # #e6e8ee (BGR)
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption), 4)
        dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border), 4)
        dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text), 4)
    except Exception:  # noqa: BLE001
        pass


def main():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # texto nítido en pantallas HiDPI
        except Exception:  # noqa: BLE001
            pass
    root = tk.Tk()
    dark_titlebar(root)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
