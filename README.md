# HWID

Proyecto propio para probar y blindar un sistema de licencias anclado a HWID.
Trabajo defensivo: no se construyen spoofers ni herramientas de evasión.

## Modelo de amenaza
El cliente corre en la máquina del atacante. Vectores reales en modo usuario:
- Hookear las APIs que leen el HWID (WMI/CIM, GetVolumeInformation, registro).
- Parchear la comparación en el binario.
- Clonar o manipular el almacén local de key / estado de revocación.

Un HWID-lock solo en cliente no es infalible. Lo hace poco rentable de atacar:
1. Varias fuentes de identificador.
2. Revocación validada contra servidor (la defensa principal).
3. Anti-tamper + detección de instrumentación/hooks + ofuscación.

## Estado
- `serial_checker.py`: lector de HWID (CPU ProcessorId, placa, BIOS, SMBIOS UUID,
  MachineGuid, discos, MACs). Calcula `HWID_stable` y `HWID_full` (SHA-256).
  Flags `--no-anim` y `--json`. Ubicación: `D:\IA\HWID\serial_checker.py`.

- `serial_checker_gui.py`: misma lectura en una ventana estilo GHOST//IDE (tkinter, sin
  dependencias). Arranque animado, pestañas ESCANEO/JSON, copiar HWID, guardar JSON, F5 re-escanea.
  Lanzar con `HWID-GUI.cmd` o `pythonw serial_checker_gui.py [--no-anim]`.

- Registro `hwid_registro.json` (junto al script): cada ejecución compara la lectura con él.
  Blanco = sin registro previo · verde = igual · azul = cambiado (o retirado) ·
  rojo = se mantiene mientras otros sí cambiaron (cambio parcial).
  Se sobrescribe si no hay cambios o no existía; si hay cambios se conserva el anterior
  hasta aceptarlo (`--aceptar` en consola o botón FIJAR en la ventana).
- Discos y MACs se listan uno por línea con descripción corta (modelo/tamaño, adaptador).
  El HWID se calcula igual que antes (solo seriales y MACs).

## Pendiente
1. Integrar la lógica de serial_checker en el cliente de licencias.
2. Harness de pruebas (Frida / Detours) contra el módulo de licencias.
3. Revocación contra servidor (respuestas firmadas, nonce, lease con caducidad).
4. Anti-tamper + detección de hooks.

## Estilo visual GHOST//IDE
Fondo #030509, paneles #0a0c12 translúcidos con bordes granate finos.
Acentos: rojo #ff405c (avisos), cian #55f6ff (datos), amarillo #f5e642 (acciones/HWID).
Títulos condensados, datos y etiquetas en monoespaciada, etiquetas en mayúsculas espaciadas.
Rejilla y scanlines tenues, tarjetas de bordes angulares, superficies siempre oscuras.
