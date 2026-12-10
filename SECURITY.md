# Seguridad

## Fuente oficial
El único origen oficial de HWID es **https://github.com/3spC0d3x**.
No descargues `HWID.exe` de ningún otro sitio.

## Verificar el ejecutable
Compara la huella del archivo descargado con la publicada en la release:

```powershell
Get-FileHash .\HWID.exe -Algorithm SHA256
```

Si no coincide, no lo ejecutes.

## Qué hace (y qué no)
- Solo **lee** identificadores de hardware con PowerShell/CIM y el registro de Windows.
- No modifica el sistema, no envía nada por red y no necesita permisos de administrador.
- Guarda `hwid_registro.json` junto al programa. Ese archivo contiene identificadores
  de tu equipo: **no lo compartas ni lo subas a ningún repositorio**.

## Informar de un problema
Abre un *issue* privado (Security → *Report a vulnerability*) en el repositorio oficial.
