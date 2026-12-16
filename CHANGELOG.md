<!-- © 2026 3spC0d3x · GHOST//IDE · HWID — ver LICENSE -->
# Cambios

Todos los cambios importantes de HWID. Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido
- 12 pruebas unitarias con datos inventados (`tests/`): fórmula del HWID fija, registro nuevo/igual/parcial/cambiado, aceptar cambios, registro corrupto.
- GitHub Actions en Windows (Python 3.10 y 3.13): compila, pasa las pruebas y hace una lectura real en la máquina de GitHub sin mostrar los valores. Insignia en el README.
- README en inglés (la versión en español pasa a `README.es.md`).
- Análisis de seguridad con CodeQL y actualizaciones de Dependabot para las GitHub Actions.

## [1.0.0] - 2026-12-10

### Añadido
- Lectura de CPU, placa, BIOS, SMBIOS UUID, MachineGuid, discos y MACs (PowerShell CIM + registro de Windows), solo lectura.
- Huellas `HWID_stable` y `HWID_full` (SHA-256).
- Registro local `hwid_registro.json` con detección de cambios por colores (nuevo, igual, cambiado, parcial) y opción de fijar la lectura (`--aceptar` / botón FIJAR).
- Consola con intro animada (`--no-anim`, `--json`) y ventana GHOST//IDE.
- `HWID.exe` en Releases con su SHA-256 y commits firmados.

[Sin publicar]: https://github.com/3spC0d3x/HWID/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/3spC0d3x/HWID/releases/tag/v1.0.0
