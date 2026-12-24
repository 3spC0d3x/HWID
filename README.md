<!-- © 2026 3spC0d3x · GHOST//IDE · HWID — original work, see LICENSE -->
<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/banner-movil.svg">
    <img src="assets/banner.svg" alt="HWID — Hardware Serial Scanner, by 3spC0d3x" width="100%">
  </picture>
</p>

<p align="center">
  <img alt="author" src="https://img.shields.io/badge/BY-3spC0d3x-ffffff?style=for-the-badge&labelColor=000000">
  <img alt="version" src="https://img.shields.io/badge/VERSION-1.0.0-2b2b2b?style=for-the-badge&labelColor=000000">
  <img alt="platform" src="https://img.shields.io/badge/WINDOWS-10%20%2F%2011-2b2b2b?style=for-the-badge&labelColor=000000">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-STDLIB%20ONLY-2b2b2b?style=for-the-badge&labelColor=000000">
  <a href="https://github.com/3spC0d3x/HWID/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/HWID/ci.yml?branch=main&label=TESTS&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
  <a href="https://github.com/3spC0d3x/HWID/actions/workflows/codeql.yml"><img alt="codeql" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/HWID/codeql.yml?branch=main&label=CODEQL&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
  <img alt="license" src="https://img.shields.io/badge/LICENSE-ALL%20RIGHTS%20RESERVED-2b2b2b?style=for-the-badge&labelColor=000000">
</p>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a></p>

<p align="center"><code>// HARDWARE IDENTIFIER READER · SHA-256 HWID · CHANGE DETECTION //</code></p>

---

## `01 /` What it is

**HWID** reads the hardware identifiers of a Windows machine and computes a **SHA-256**
fingerprint ready to bind licenses to hardware. Every run is compared with the previous one
and colour-codes what has changed.

> It only **reads**. It doesn't modify the system, sends nothing over the network and doesn't need admin rights.

<p align="center">
  <img src="assets/screenshot.png" alt="HWID GHOST//IDE window (sample data)" width="760"><br>
  <sub><code>SCREENSHOT WITH SAMPLE DATA</code></sub>
</p>

## `02 /` What it reads

| Component | Source | Part of the HWID |
|---|---|---|
| `CPU` | `Win32_Processor.ProcessorId` | stable + full |
| `MOTHERBOARD` | `Win32_BaseBoard.SerialNumber` | stable + full |
| `BIOS` | `Win32_BIOS.SerialNumber` | — (informational only) |
| `SMBIOS UUID` | `Win32_ComputerSystemProduct.UUID` | stable + full |
| `MACHINE GUID` | `HKLM\SOFTWARE\Microsoft\Cryptography` | stable + full |
| `DISK n` | `Win32_DiskDrive` (serial · model · size) | full |
| `MAC n` | physical `Win32_NetworkAdapter` (MAC · adapter) | full |

- **`HWID_stable`** = CPU + motherboard + SMBIOS UUID + MachineGuid → recommended for licensing.
- **`HWID_full`** = stable + disks + MACs → more unique, but changes if you swap a disk or network card.

## `03 /` Baseline and colours

Every run compares the reading with `hwid_registro.json` (next to the program):

| Colour | Meaning |
|---|---|
| ⬜ **White** | No baseline yet: first run, it gets created. |
| 🟩 **Green** | Same as the baseline. It's rewritten with the check date. |
| 🟦 **Blue** | Changed (or removed: shown ~~struck through~~). |
| 🟥 **Red** | Unchanged, but **others did change** → partial change, possible tampering. |

If something changed, the previous baseline **is kept** until you accept the new reading
(**FIJAR COMO NUEVO REGISTRO** in the window or `--aceptar` in the console).

> ⚠️ `hwid_registro.json` holds **your** machine's identifiers. Don't share or upload it.

## `04 /` How to use it

**Executable** — download `HWID.exe` from [**Releases**](../../releases) and double-click it.

**From source** (Windows Python 3, no dependencies):

```powershell
pythonw serial_checker_gui.py          # GHOST//IDE window   (or double-click HWID-GUI.cmd)
python  serial_checker.py              # console with animated intro
python  serial_checker.py --no-anim    # console without animation
python  serial_checker.py --json       # plain JSON for integrations
python  serial_checker.py --aceptar    # accept the current reading as the new baseline
```

**Build the .exe** — double-click `build-exe.cmd` → produces `HWID.exe` and `HWID.exe.sha256`.

**Tests** — `python -m unittest discover -s tests -v` (made-up data, never your hardware). They run automatically
on **GitHub Actions** (Windows) on every change, together with a real read on GitHub's machine; the **TESTS**
badge above shows the result. **CodeQL** scans the code for security issues. Version history in [CHANGELOG.md](CHANGELOG.md).

## `05 /` Authorship and verification

HWID is an original work by **[3spC0d3x](https://github.com/3spC0d3x)**. The only official source is
this GitHub profile. To check that your copy is legitimate:

- [x] Every source file starts with `SPDX-FileCopyrightText: 2026 3spC0d3x`.
- [x] The window shows **BY 3spC0d3x** and the footer `© 2026 3spC0d3x`.
- [x] `HWID.exe` → *Properties → Details* → 3spC0d3x copyright.
- [x] The `.exe` hash matches the release's `HWID.exe.sha256`:
      `Get-FileHash .\HWID.exe -Algorithm SHA256`
- [x] Commits and tags carry GitHub's **Verified** badge.

More in [`NOTICE.md`](NOTICE.md) and [`SECURITY.md`](SECURITY.md).

## `06 /` Context and roadmap

A **defensive** project: testing and hardening a HWID-bound licensing system. A 100 % client-side
lock isn't bulletproof (WMI/registry hooks, patching the comparison, cloning the local store), so
the strategy combines:

1. Several identifier sources (never trust just one).
2. Server-side revocation checks (signed responses, expiring *lease*).
3. Anti-tamper and instrumentation detection.

- [x] HWID reader in the console and GHOST//IDE window
- [x] Local baseline with colour-coded change detection
- [x] Unit tests and CI on Windows
- [ ] Integration into the license client
- [ ] Test bench (Frida / Detours) against the license module
- [ ] Server-side revocation
- [ ] Anti-tamper + hook detection

> It is not, and never will be, a *spoofer* or an evasion tool.

## `07 /` GHOST//IDE style

| Token | Colour | Use |
|---|---|---|
| Background | `#030509` | near-black base with a wine gradient `#4b0e1c → #1b0910` |
| Panel | `#0a0c12` | angular cards, maroon borders `#3a1420` |
| Neon red | `#ff405c` | warnings, active lines |
| Cyan | `#55f6ff` | data, active states |
| Neon yellow | `#f5e642` | key actions and the HWID |

Condensed headings, monospaced data, spaced uppercase labels, faint grid and scanlines.
Always dark surfaces; neon only as an accent.

---

<p align="center">
  <code>© 2026 3spC0d3x · ALL RIGHTS RESERVED</code><br>
  <sub>Copying, redistributing or publishing it as your own without written permission is not allowed. See <a href="LICENSE">LICENSE</a>.</sub>
</p>
