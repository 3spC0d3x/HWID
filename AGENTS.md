# AGENTS.md — HWID

Reglas comunes: `D:\IA\_sistema\AGENTE-BASE.md` (léelas una vez por sesión).
Hechos del proyecto: `MEMORIA.md`. Contexto y modelo de amenaza: `README.md`.

## Qué es
Proyecto **defensivo** para probar y blindar un sistema de licencias anclado a
HWID. No se construyen spoofers ni herramientas de evasión.

## Estructura
- `serial_checker.py`: lector de HWID en consola (`--no-anim`, `--json`,
  `--aceptar`). Calcula `HWID_stable` y `HWID_full` (SHA-256).
- `serial_checker_gui.py`: ventana tkinter estilo GHOST//IDE (clase `App`,
  nodo central). Lanzar con `HWID-GUI.cmd`.
- `build-exe.cmd`: genera `HWID.exe` con PyInstaller.
- `hwid_registro.json` / `hwid.json`: datos de hardware de ESTE PC (ignorados
  en git, no compartir).

## Cómo se ejecuta y prueba
- Consola: `py -3 serial_checker.py --no-anim --json`
- Sintaxis: `py -3 -m py_compile serial_checker.py serial_checker_gui.py`
- Tests: `py -3 -m unittest discover -s tests -v` (datos inventados). CI en
  GitHub Actions (`.github/workflows/ci.yml`, Windows).

## Contexto con Graphify
- `graphify query "<pregunta>" --budget 800`
- Centrales: `App`, `main()`, `collect()`, `check_registro()`, `compare_registro()`.

## Reglas específicas
- Respeta el estilo visual GHOST//IDE descrito en `README.md`.
- `D:\IA\Proyectos\HWID` es una copia antigua del README; este es el activo.
