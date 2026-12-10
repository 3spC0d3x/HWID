# MEMORIA — HWID

Solo hechos verificados que no se deducen del código ni de `git log`.
El modelo de amenaza y el estado general están en `README.md` (no duplicar aquí).

## Arquitectura
- 2026-12-10: grafo solo-código: 115 nodos, 247 relaciones; nodo central `App`
  (GUI, 44 relaciones).

## Decisiones técnicas
- 2026-12-10: `*.exe`, `build/`, `dist/`, `hwid.json`, `hwid_registro.json`
  excluidos de git (binarios y datos de hardware personales).

## Convenciones
- Sin dependencias externas (tkinter de la librería estándar).

## Errores conocidos y soluciones verificadas
- 

## Pendiente
- Ver la sección "Pendiente" de `README.md`.
