#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-FileCopyrightText: 2026 3spC0d3x <https://github.com/3spC0d3x>
# SPDX-License-Identifier: LicenseRef-3spC0d3x-All-Rights-Reserved
# GHOST//IDE · HWID — obra original de 3spC0d3x. Prohibido redistribuir o
# eliminar este aviso sin permiso del autor (ver LICENSE).
"""
serial_checker.py - Lector de identificadores de hardware (Windows)
                    con intro animada estilo GHOST//IDE.

Lee los seriales / identificadores de los componentes principales del equipo
y calcula varios HWID combinados (hash SHA-256) listos para un sistema de
licencias anclado al hardware.

No modifica nada del sistema: solo consulta. Por debajo usa PowerShell + CIM
(Get-CimInstance), que funciona en Windows 10/11 actuales sin depender de
'wmic' (que Microsoft retiró) ni de paquetes externos.

Uso:
    python serial_checker.py            # con intro animada
    python serial_checker.py --no-anim  # sin animación
    python serial_checker.py --json     # salida JSON pura (sin animación)
    python serial_checker.py --aceptar  # fija la lectura actual como registro aunque haya cambios

Cada ejecución compara la lectura con hwid_registro.json (junto al script):
blanco = sin registro, verde = igual, azul = cambiado, rojo = se mantiene
mientras otros componentes sí han cambiado (cambio parcial).
"""

__author__ = "3spC0d3x"
__copyright__ = "Copyright (c) 2026 3spC0d3x. Todos los derechos reservados."
__license__ = "LicenseRef-3spC0d3x-All-Rights-Reserved"
__url__ = "https://github.com/3spC0d3x"
__version__ = "1.0.0"

import json
import sys
import os
import time
import hashlib
import shutil
import subprocess

try:
    import winreg
except ImportError:
    winreg = None


# --------------------------------------------------------------------------
#  PALETA GHOST//IDE  (RGB para ANSI truecolor)
# --------------------------------------------------------------------------
RED     = (255, 64, 92)    # rojo neón  -> avisos, líneas activas, bordes
CYAN    = (85, 246, 255)   # cian       -> datos, estados activos
YELLOW  = (245, 230, 66)   # amarillo   -> acciones / valores importantes (HWID)
TEXT    = (230, 232, 236)  # gris muy claro -> texto principal
DIM     = (120, 125, 135)  # gris apagado   -> texto secundario
WINE    = (122, 27, 46)    # granate        -> bordes / separadores discretos
GREEN   = (61, 255, 139)   # verde neón     -> igual que el registro
BLUE    = (77, 124, 255)   # azul           -> cambiado respecto al registro

# color por estado de comparación con el registro
STATUS_COLOR = {"new": TEXT, "same": GREEN, "changed": BLUE, "kept": RED}

RESET = "\x1b[0m"


def fg(rgb, text, bold=False):
    r, g, b = rgb
    b_ = "\x1b[1m" if bold else ""
    return f"{b_}\x1b[38;2;{r};{g};{b}m{text}{RESET}"


# --------------------------------------------------------------------------
#  Soporte de terminal
# --------------------------------------------------------------------------
def enable_windows_vt():
    """Activa el procesamiento de secuencias ANSI en la consola de Windows."""
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        # STD_OUTPUT_HANDLE = -11 ; ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass  # si falla, simplemente se verá sin color


def term_width(default=56):
    try:
        w = shutil.get_terminal_size().columns
        return max(40, min(w, 72))
    except Exception:
        return default


def anim_enabled():
    return (
        "--json" not in sys.argv
        and "--no-anim" not in sys.argv
        and sys.stdout.isatty()
    )


def _sleep(t):
    try:
        time.sleep(t)
    except KeyboardInterrupt:
        raise SystemExit(130)


# --------------------------------------------------------------------------
#  Animación de intro
# --------------------------------------------------------------------------
def banner(width):
    inner = width - 2
    title = " GHOST//IDE "
    sub = "HARDWARE SERIAL SCANNER"
    line_top = "┌─[" + fg(RED, title, bold=True) + "]" + fg(WINE, "─" * (inner - len(title) - 3))
    print(fg(WINE, "") + line_top + fg(WINE, "┐"))
    pad = inner - len(sub) - 1
    print(fg(WINE, "│ ") + fg(CYAN, sub) + " " * pad + fg(WINE, "│"))
    print(fg(WINE, "└" + "─" * inner + "┘"))
    print(fg(DIM, f"  v{__version__} · by ") + fg(YELLOW, __author__) + fg(DIM, " · " + __url__))


def type_line(prefix, status="OK", delay=0.012):
    """Imprime una línea de arranque con efecto de tecleo y estado final."""
    sys.stdout.write(fg(DIM, "  > "))
    for ch in prefix:
        sys.stdout.write(fg(TEXT, ch))
        sys.stdout.flush()
        _sleep(delay)
    sys.stdout.write(" " + fg(CYAN, f"[ {status} ]") + "\n")
    sys.stdout.flush()
    _sleep(0.05)


def scan_bar(width, steps=28):
    """Barra de escaneo que barre de rojo a cian."""
    inner = width - 8
    sys.stdout.write(fg(DIM, "  SCAN "))
    for i in range(steps + 1):
        filled = int(inner * i / steps)
        bar = ""
        for j in range(inner):
            if j < filled:
                bar += fg(RED if j % 2 == 0 else CYAN, "█")
            else:
                bar += fg(WINE, "░")
        pct = int(100 * i / steps)
        sys.stdout.write("\r" + fg(DIM, "  SCAN ") + bar + fg(TEXT, f" {pct:3d}%"))
        sys.stdout.flush()
        _sleep(0.025)
    sys.stdout.write("\n")


def intro(width):
    # limpia pantalla
    sys.stdout.write("\x1b[2J\x1b[H")
    print()
    banner(width)
    print()
    type_line("INIT GHOST//IDE CORE")
    type_line("LINK HARDWARE BUS")
    type_line("ARM SCAN MODULE")
    print()
    scan_bar(width)
    print()


# --------------------------------------------------------------------------
#  Recogida de datos
# --------------------------------------------------------------------------
PS_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
$o = [ordered]@{}
$o.CPU         = (Get-CimInstance Win32_Processor            | Select-Object -First 1 -ExpandProperty ProcessorId)
$o.BaseBoard   = (Get-CimInstance Win32_BaseBoard            | Select-Object -First 1 -ExpandProperty SerialNumber)
$o.BIOS        = (Get-CimInstance Win32_BIOS                 | Select-Object -First 1 -ExpandProperty SerialNumber)
$o.SMBIOS_UUID = (Get-CimInstance Win32_ComputerSystemProduct| Select-Object -First 1 -ExpandProperty UUID)
$o.Disks       = @(Get-CimInstance Win32_DiskDrive | Sort-Object Index |
                    ForEach-Object { [pscustomobject]@{
                        Serial = ("" + $_.SerialNumber).Trim()
                        Model  = ("" + $_.Model).Trim()
                        Size   = $_.Size } } |
                    Where-Object { $_.Serial })
$o.MACs        = @(Get-CimInstance Win32_NetworkAdapter -Filter "PhysicalAdapter=True" |
                    Where-Object { $_.MACAddress } |
                    ForEach-Object { [pscustomobject]@{
                        MAC  = $_.MACAddress
                        Name = ("" + $_.Name).Trim()
                        Conn = ("" + $_.NetConnectionID).Trim() } })
$o | ConvertTo-Json -Compress -Depth 4
"""


def run_powershell(script: str) -> str:
    # CREATE_NO_WINDOW: evita que se abra una consola de PowerShell desde la ventana / el .exe
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, creationflags=flags,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "fallo al invocar PowerShell")
    return completed.stdout.strip()


def read_machine_guid() -> str:
    if winreg is None:
        return ""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Cryptography") as k:
            value, _ = winreg.QueryValueEx(k, "MachineGuid")
            return str(value)
    except OSError:
        return ""


def collect() -> dict:
    raw = run_powershell(PS_SCRIPT)
    data = json.loads(raw) if raw else {}

    def norm(v):
        return (v or "").strip()

    def as_objs(v):
        if v is None:
            return []
        items = v if isinstance(v, list) else [v]
        return [x for x in items if isinstance(x, dict)]

    disks = []
    for d in as_objs(data.get("Disks")):
        serial = str(d.get("Serial") or "").strip()
        if not serial:
            continue
        try:
            size_gb = round(int(d.get("Size") or 0) / 1e9)
        except (TypeError, ValueError):
            size_gb = 0
        disks.append({"serial": serial, "model": str(d.get("Model") or "").strip(), "size_gb": size_gb})

    macs = []
    for m in as_objs(data.get("MACs")):
        mac = str(m.get("MAC") or "").strip()
        if mac:
            macs.append({"mac": mac, "name": str(m.get("Name") or "").strip(),
                         "conn": str(m.get("Conn") or "").strip()})

    return {
        "CPU_ProcessorId": norm(data.get("CPU")),
        "BaseBoard_Serial": norm(data.get("BaseBoard")),
        "BIOS_Serial": norm(data.get("BIOS")),
        "SMBIOS_UUID": norm(data.get("SMBIOS_UUID")),
        "MachineGuid": read_machine_guid(),
        # Las dos listas planas son las que entran en el HWID (igual que antes).
        "Disk_Serials": [d["serial"] for d in disks],
        "MAC_Addresses": [m["mac"] for m in macs],
        # Detalle solo informativo, para poder identificar cada disco / adaptador.
        "Disk_Details": disks,
        "MAC_Details": macs,
    }


# --------------------------------------------------------------------------
#  Descripciones cortas de discos y adaptadores
# --------------------------------------------------------------------------
_NOISE = ["(R)", "(TM)", "(r)", "(tm)", "®", "™", " Corporation", " Controller", " Adapter",
          " Network Connection", " Connection", " Family", " Series", " Device"]


def _clean(text: str) -> str:
    for n in _NOISE:
        text = text.replace(n, "")
    return " ".join(text.split())


def _cut(text: str, n: int = 40) -> str:
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def disk_label(d: dict) -> str:
    """Ej.: 'Samsung SSD 970 EVO Plus · 1 TB'."""
    model = _clean(d.get("model", "")) or "Disco"
    gb = d.get("size_gb") or 0
    size = (f"{gb / 1000:.1f}".rstrip("0").rstrip(".") + " TB") if gb >= 1000 else (f"{gb} GB" if gb else "")
    return _cut(model, 34) + (" · " + size if size else "")


def mac_label(m: dict) -> str:
    """Ej.: 'Ethernet · Intel Ethernet I219-V'."""
    name = _cut(_clean(m.get("name", "")), 34)
    conn = m.get("conn", "")
    if conn and name:
        return f"{conn} · {name}"
    return conn or name or "Adaptador"


def sha256(parts) -> str:
    joined = "|".join(p for p in parts if p)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest() if joined else ""


def build_hwids(info: dict) -> dict:
    stable_parts = [
        info["CPU_ProcessorId"], info["BaseBoard_Serial"],
        info["SMBIOS_UUID"], info["MachineGuid"],
    ]
    full_parts = stable_parts + info["Disk_Serials"] + info["MAC_Addresses"]
    return {
        "HWID_stable": sha256(stable_parts),
        "HWID_full": sha256(full_parts),
    }


# --------------------------------------------------------------------------
#  Registro local: guarda la lectura y la compara en la siguiente ejecución
# --------------------------------------------------------------------------
#  Estados por componente:
#    new     -> no había registro (primera ejecución)          -> blanco
#    same    -> igual que en el registro                       -> verde
#    changed -> distinto al registro / nuevo / retirado         -> azul
#    kept    -> no cambió, pero OTROS sí (cambio parcial)       -> rojo
#  Modos globales: new | same | changed (todo cambió) | partial (parte cambió)
#
#  El registro se sobrescribe cuando no hay cambios (actualiza last_check) o
#  si no existía. Si hay cambios se CONSERVA el registro anterior para que el
#  cambio se siga viendo, hasta que se acepte la nueva lectura (--aceptar en
#  consola o el botón FIJAR en la ventana).
def _app_dir() -> str:
    """Carpeta del programa: la del .exe si está empaquetado (PyInstaller), si no la del script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


REGISTRO_PATH = os.path.join(_app_dir(), "hwid_registro.json")
SCALAR_KEYS = ["CPU_ProcessorId", "BaseBoard_Serial", "BIOS_Serial", "SMBIOS_UUID", "MachineGuid"]


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def load_registro(path=None):
    path = path or REGISTRO_PATH
    try:
        with open(path, encoding="utf-8") as fh:
            reg = json.load(fh)
        return reg if isinstance(reg, dict) and isinstance(reg.get("info"), dict) else None
    except (OSError, ValueError):
        return None


def save_registro(info: dict, hwids: dict, path=None, previous=None) -> None:
    path = path or REGISTRO_PATH
    now = _now_iso()
    data = {
        "version": 1,
        "first_saved": (previous or {}).get("first_saved", now) if previous else now,
        "last_check": now,
        "info": info,
        "hwids": hwids,
    }
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def compare_registro(info: dict, hwids: dict, reg) -> dict:
    """Compara la lectura actual con el registro y devuelve el estado de cada componente."""
    res = {"mode": "new", "fields": {}, "disks": {}, "macs": {}, "hwids": {},
           "removed_disks": [], "removed_macs": [], "n_changed": 0, "n_same": 0}
    if not reg:
        res["fields"] = {k: "new" for k in SCALAR_KEYS}
        res["disks"] = {d: "new" for d in info["Disk_Serials"]}
        res["macs"] = {m.upper(): "new" for m in info["MAC_Addresses"]}
        res["hwids"] = {k: "new" for k in hwids}
        return res

    old = reg["info"]
    same_units, changed = [], 0

    for k in SCALAR_KEYS:
        a, b = info.get(k, ""), old.get(k, "")
        if a == b:
            res["fields"][k] = "same"
            if a:                       # dos vacíos no cuentan como coincidencia
                same_units.append(("fields", k))
        else:
            res["fields"][k] = "changed"
            changed += 1

    def compare_list(cur, prev, bucket, details_old, key, removed_bucket, norm=lambda s: s):
        nonlocal changed
        prev_n = {norm(p) for p in prev}
        cur_n = {norm(c) for c in cur}
        for c in cur:
            if norm(c) in prev_n:
                res[bucket][norm(c)] = "same"
                same_units.append((bucket, norm(c)))
            else:
                res[bucket][norm(c)] = "changed"
                changed += 1
        for d in details_old:
            if norm(d.get(key, "")) not in cur_n:
                res[removed_bucket].append(d)
                changed += 1
        # retirados que solo estaban en la lista plana (registros sin detalle)
        known = {norm(d.get(key, "")) for d in details_old}
        for p in prev:
            if norm(p) not in cur_n and norm(p) not in known:
                res[removed_bucket].append({key: p})
                changed += 1

    compare_list(info["Disk_Serials"], old.get("Disk_Serials", []), "disks",
                 old.get("Disk_Details", []), "serial", "removed_disks")
    compare_list(info["MAC_Addresses"], old.get("MAC_Addresses", []), "macs",
                 old.get("MAC_Details", []), "mac", "removed_macs", norm=lambda s: s.upper())

    res["n_changed"], res["n_same"] = changed, len(same_units)
    if changed == 0:
        res["mode"] = "same"
    elif not same_units:
        res["mode"] = "changed"
    else:
        res["mode"] = "partial"
        for bucket, k in same_units:
            res[bucket][k] = "kept"
        for k in SCALAR_KEYS:          # vacíos que coinciden también se marcan
            if res["fields"][k] == "same":
                res["fields"][k] = "kept"

    old_h = reg.get("hwids", {})
    for k, v in hwids.items():
        if v == old_h.get(k):
            res["hwids"][k] = "kept" if res["mode"] == "partial" else "same"
        else:
            res["hwids"][k] = "changed"
    return res


def check_registro(info: dict, hwids: dict, path=None, accept: bool = False) -> dict:
    """Lee el registro, compara y guarda según la política descrita arriba."""
    path = path or REGISTRO_PATH
    reg = load_registro(path)
    res = compare_registro(info, hwids, reg)
    res["path"] = path
    res["first_saved"] = (reg or {}).get("first_saved", "")
    res["last_check"] = (reg or {}).get("last_check", "")
    res["saved"], res["save_error"] = False, ""
    if res["mode"] in ("new", "same") or accept:
        try:
            save_registro(info, hwids, path, previous=reg if res["mode"] == "same" else None)
            res["saved"] = True
        except OSError as exc:
            res["save_error"] = str(exc)
    return res


# --------------------------------------------------------------------------
#  Informe con estilo
# --------------------------------------------------------------------------
def sep(width, char="─"):
    print(fg(WINE, char * width))


def field(label, value, width, color=CYAN, animate=False):
    label_fmt = fg(DIM, f"  {label:<16}")
    shown = value if value else "(vacío)"
    col = color
    if animate:
        sys.stdout.write(label_fmt + fg(DIM, "│ "))
        for ch in str(shown):
            sys.stdout.write(fg(col, ch))
            sys.stdout.flush()
            _sleep(0.004)
        sys.stdout.write("\n")
    else:
        print(label_fmt + fg(DIM, "│ ") + fg(col, str(shown)))


def print_report(info, hwids, width, animate=False, cmp=None):
    cmp = cmp or compare_registro(info, hwids, None)
    col = lambda st: STATUS_COLOR.get(st, CYAN)  # noqa: E731

    print(fg(RED, "  ▌") + fg(TEXT, " IDENTIFICADORES DE HARDWARE", bold=True))
    sep(width)
    for label, key in [("CPU", "CPU_ProcessorId"), ("PLACA BASE", "BaseBoard_Serial"), ("BIOS", "BIOS_Serial"),
                       ("SMBIOS UUID", "SMBIOS_UUID"), ("MACHINE GUID", "MachineGuid")]:
        field(label, info[key], width, color=col(cmp["fields"].get(key)), animate=animate)

    disks = info.get("Disk_Details") or [{"serial": s} for s in info["Disk_Serials"]]
    if not disks:
        field("DISCOS", "", width, animate=animate)
    for i, d in enumerate(disks, 1):
        field(f"DISCO {i}", d["serial"], width, color=col(cmp["disks"].get(d["serial"])), animate=animate)
        print(fg(DIM, f"  {'':<16}  └ {disk_label(d)}"))
    for d in cmp["removed_disks"]:
        field("DISCO RETIRADO", d.get("serial", ""), width, color=BLUE, animate=animate)
        if d.get("model"):
            print(fg(DIM, f"  {'':<16}  └ {disk_label(d)}"))

    macs = info.get("MAC_Details") or [{"mac": m} for m in info["MAC_Addresses"]]
    if not macs:
        field("MAC(S)", "", width, animate=animate)
    for i, m in enumerate(macs, 1):
        field(f"MAC {i}", m["mac"], width, color=col(cmp["macs"].get(m["mac"].upper())), animate=animate)
        print(fg(DIM, f"  {'':<16}  └ {mac_label(m)}"))
    for m in cmp["removed_macs"]:
        field("MAC RETIRADA", m.get("mac", ""), width, color=BLUE, animate=animate)
        if m.get("name") or m.get("conn"):
            print(fg(DIM, f"  {'':<16}  └ {mac_label(m)}"))
    print()
    print(fg(RED, "  ▌") + fg(TEXT, " HWID COMBINADO (SHA-256)", bold=True))
    sep(width)
    field("ESTABLE",  hwids["HWID_stable"], width, color=col(cmp["hwids"].get("HWID_stable")), animate=animate)
    field("COMPLETO", hwids["HWID_full"],   width, color=col(cmp["hwids"].get("HWID_full")), animate=animate)
    sep(width)
    print(fg(DIM, "  estable = CPU+placa+SMBIOS+MachineGuid · completo += disco+MAC"))
    print()
    print_registro(cmp)


REGISTRO_MSG = {
    "new": (TEXT, "SIN REGISTRO PREVIO · REGISTRO CREADO"),
    "same": (GREEN, "IGUAL QUE EL REGISTRO · REGISTRO ACTUALIZADO"),
    "changed": (BLUE, "TODO HA CAMBIADO · REGISTRO ANTERIOR CONSERVADO"),
    "partial": (RED, "CAMBIO PARCIAL · REGISTRO ANTERIOR CONSERVADO"),
}


def print_registro(cmp):
    color, msg = REGISTRO_MSG[cmp["mode"]]
    if cmp["mode"] in ("changed", "partial") and cmp.get("saved"):
        msg = msg.replace("REGISTRO ANTERIOR CONSERVADO", "NUEVA LECTURA FIJADA")
    print(fg(RED, "  ▌") + fg(TEXT, " REGISTRO", bold=True) + fg(DIM, "  " + os.path.basename(cmp.get("path", ""))))
    print("  " + fg(color, msg, bold=True))
    if cmp["mode"] == "partial":
        print(fg(DIM, f"  {cmp['n_changed']} cambiado(s) · {cmp['n_same']} se mantienen"))
    if cmp["mode"] in ("changed", "partial") and not cmp.get("saved"):
        print(fg(DIM, "  Para aceptar esta lectura como nueva referencia: --aceptar"))
    if cmp.get("save_error"):
        print(fg(RED, "  No se pudo guardar el registro: " + cmp["save_error"]))
    print("  " + fg(TEXT, "■") + fg(DIM, " sin registro  ") + fg(GREEN, "■") + fg(DIM, " igual  ") +
          fg(BLUE, "■") + fg(DIM, " cambiado  ") + fg(RED, "■") + fg(DIM, " se mantiene (cambio parcial)"))


# --------------------------------------------------------------------------
#  main
# --------------------------------------------------------------------------
def main() -> int:
    animate = anim_enabled()
    width = term_width()

    if animate:
        enable_windows_vt()
        intro(width)

    try:
        info = collect()
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        print("Sugerencia: ejecútalo en Windows y, si algún campo sale vacío, "
              "prueba como Administrador.", file=sys.stderr)
        return 1

    hwids = build_hwids(info)
    cmp = check_registro(info, hwids, accept="--aceptar" in sys.argv)

    if "--json" in sys.argv:
        print(json.dumps({**info, **hwids, "registro": {"mode": cmp["mode"], "saved": cmp["saved"]}},
                         ensure_ascii=False, indent=2))
    else:
        if not animate:
            enable_windows_vt()  # color sin animación
            print()
            banner(width)
            print()
        print_report(info, hwids, width, animate=animate, cmp=cmp)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
