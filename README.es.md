<!-- © 2026 3spC0d3x · GHOST//IDE · HWID — obra original, ver LICENSE -->
<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/banner-movil.es.svg">
    <img src="assets/banner.es.svg" alt="HWID — Hardware Serial Scanner, by 3spC0d3x" width="100%">
  </picture>
</p>

<p align="center">
  <img alt="autor" src="https://img.shields.io/badge/BY-3spC0d3x-ffffff?style=for-the-badge&labelColor=000000">
  <img alt="versión" src="https://img.shields.io/badge/VERSION-1.0.0-2b2b2b?style=for-the-badge&labelColor=000000">
  <img alt="plataforma" src="https://img.shields.io/badge/WINDOWS-10%20%2F%2011-2b2b2b?style=for-the-badge&labelColor=000000">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-STDLIB%20ONLY-2b2b2b?style=for-the-badge&labelColor=000000">
  <a href="https://github.com/3spC0d3x/HWID/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/HWID/ci.yml?branch=main&label=TESTS&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
  <a href="https://github.com/3spC0d3x/HWID/actions/workflows/codeql.yml"><img alt="codeql" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/HWID/codeql.yml?branch=main&label=CODEQL&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
  <img alt="licencia" src="https://img.shields.io/badge/LICENCIA-ALL%20RIGHTS%20RESERVED-2b2b2b?style=for-the-badge&labelColor=000000">
</p>

<p align="center"><a href="README.md">English</a> · <b>Español</b></p>

<p align="center"><code>// LECTOR DE IDENTIFICADORES DE HARDWARE · HWID SHA-256 · DETECCIÓN DE CAMBIOS //</code></p>

---

## `01 /` Qué es

**HWID** lee los identificadores de hardware de un equipo Windows y calcula una huella
**SHA-256** lista para anclar licencias al hardware. Cada ejecución se compara con la anterior
y te marca, por colores, qué ha cambiado.

> Solo **consulta**. No modifica el sistema, no envía nada por red y no necesita administrador.

<p align="center">
  <img src="assets/screenshot.png" alt="Ventana GHOST//IDE de HWID (datos de ejemplo)" width="760"><br>
  <sub><code>CAPTURA CON DATOS DE EJEMPLO</code></sub>
</p>

## `02 /` Qué lee

| Componente | Fuente | Entra en el HWID |
|---|---|---|
| `CPU` | `Win32_Processor.ProcessorId` | estable + completo |
| `PLACA BASE` | `Win32_BaseBoard.SerialNumber` | estable + completo |
| `BIOS` | `Win32_BIOS.SerialNumber` | — (solo informativo) |
| `SMBIOS UUID` | `Win32_ComputerSystemProduct.UUID` | estable + completo |
| `MACHINE GUID` | `HKLM\SOFTWARE\Microsoft\Cryptography` | estable + completo |
| `DISCO n` | `Win32_DiskDrive` (serial · modelo · tamaño) | completo |
| `MAC n` | `Win32_NetworkAdapter` físicos (MAC · adaptador) | completo |

- **`HWID_stable`** = CPU + placa + SMBIOS UUID + MachineGuid → recomendado para licencias.
- **`HWID_full`** = estable + discos + MACs → más único, pero cambia si cambias disco o tarjeta de red.

## `03 /` Registro y colores

Cada ejecución compara la lectura con `hwid_registro.json` (junto al programa):

| Color | Significado |
|---|---|
| ⬜ **Blanco** | No había registro: primera ejecución, se crea. |
| 🟩 **Verde** | Igual que el registro. Se sobrescribe con la fecha de comprobación. |
| 🟦 **Azul** | Ha cambiado (o se ha retirado: aparece ~~tachado~~). |
| 🟥 **Rojo** | No ha cambiado, pero **otros sí** → cambio parcial, posible manipulación. |

Si hay cambios, el registro anterior **se conserva** hasta que lo aceptes
(**FIJAR COMO NUEVO REGISTRO** en la ventana o `--aceptar` en consola).

> ⚠️ `hwid_registro.json` contiene identificadores de **tu** equipo. No lo compartas ni lo subas.

## `04 /` Cómo se usa

**Ejecutable** — descarga `HWID.exe` desde [**Releases**](../../releases) y dale doble clic.

**Desde el código** (Python 3 de Windows, sin dependencias):

```powershell
pythonw serial_checker_gui.py          # ventana GHOST//IDE   (o doble clic en HWID-GUI.cmd)
python  serial_checker.py              # consola con intro animada
python  serial_checker.py --no-anim    # consola sin animación
python  serial_checker.py --json       # JSON puro para integrarlo
python  serial_checker.py --aceptar    # fija la lectura actual como registro
```

**Compilar el .exe** — doble clic en `build-exe.cmd` → genera `HWID.exe` y `HWID.exe.sha256`.

**Pruebas** — `python -m unittest discover -s tests -v` (datos inventados, nunca tu hardware). Se ejecutan solas
en **GitHub Actions** (Windows) con cada cambio, junto con una lectura real en la máquina de GitHub; la insignia
**TESTS** de arriba muestra el resultado. Historial de versiones en [CHANGELOG.md](CHANGELOG.md).

## `05 /` Autoría y verificación

HWID es obra original de **[3spC0d3x](https://github.com/3spC0d3x)**. La única fuente oficial es
su perfil de GitHub. Para comprobar que tienes una copia legítima:

- [x] Cada archivo de código empieza con `SPDX-FileCopyrightText: 2026 3spC0d3x`.
- [x] La ventana muestra **BY 3spC0d3x** y el pie `© 2026 3spC0d3x`.
- [x] `HWID.exe` → *Propiedades → Detalles* → copyright de 3spC0d3x.
- [x] La huella del `.exe` coincide con el `HWID.exe.sha256` de la release:
      `Get-FileHash .\HWID.exe -Algorithm SHA256`
- [x] Los commits y tags llevan la insignia **Verified** de GitHub.

Más detalles en [`NOTICE.md`](NOTICE.md) y [`SECURITY.md`](SECURITY.md).

## `06 /` Contexto y hoja de ruta

Proyecto **defensivo**: probar y blindar un sistema de licencias anclado a HWID. Un bloqueo
100 % en cliente no es infalible (hooks a WMI/registro, parcheo de la comparación, clonado del
almacén local), así que la estrategia combina:

1. Varias fuentes de identificador (no fiarse de una sola).
2. Validación de la revocación contra servidor (respuestas firmadas, *lease* con caducidad).
3. Anti-tamper y detección de instrumentación.

- [x] Lector de HWID en consola y ventana GHOST//IDE
- [x] Registro local con detección de cambios por colores
- [x] Pruebas unitarias y CI en Windows
- [ ] Integración en el cliente de licencias
- [ ] Banco de pruebas (Frida / Detours) contra el módulo de licencias
- [ ] Revocación contra servidor
- [ ] Anti-tamper + detección de hooks

> No es, ni será, un *spoofer* ni una herramienta de evasión.

## `07 /` Estilo GHOST//IDE

| Token | Color | Uso |
|---|---|---|
| Fondo | `#030509` | base casi negra con degradado vino `#4b0e1c → #1b0910` |
| Panel | `#0a0c12` | tarjetas angulares, bordes granate `#3a1420` |
| Rojo neón | `#ff405c` | avisos, líneas activas |
| Cian | `#55f6ff` | datos, estados activos |
| Amarillo neón | `#f5e642` | acciones importantes y el HWID |

Títulos condensados, datos en monoespaciada, etiquetas en mayúsculas espaciadas, rejilla y
scanlines tenues. Superficies siempre oscuras; el neón solo como acento.

---

<p align="center">
  <code>© 2026 3spC0d3x · TODOS LOS DERECHOS RESERVADOS</code><br>
  <sub>Prohibido copiar, redistribuir o publicar como propio sin permiso escrito. Ver <a href="LICENSE">LICENSE</a>.</sub>
</p>
