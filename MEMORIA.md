# MEMORIA — HWID

Solo hechos verificados que no se deducen del código ni de `git log`.
El modelo de amenaza y el estado general están en `README.md` (no duplicar aquí).

## Arquitectura
- 2026-12-10: grafo solo-código: 115 nodos, 247 relaciones; nodo central `App`
  (GUI, 44 relaciones).

## Decisiones técnicas
- 2026-12-10: `*.exe`, `build/`, `dist/`, `hwid.json`, `hwid_registro.json`
  excluidos de git (binarios y datos de hardware personales).
- 2026-12-10: autoría 3spC0d3x: LICENSE (todos los derechos reservados), NOTICE.md,
  SECURITY.md, cabeceras SPDX, crédito en la ventana, metadatos del .exe
  (version_info.txt) y HWID.exe.sha256 generado por build-exe.cmd.

## Convenciones
- Sin dependencias externas (tkinter de la librería estándar).

## Errores conocidos y soluciones verificadas
- 

## Pendiente
- Ver la sección "Pendiente" de `README.md`.
