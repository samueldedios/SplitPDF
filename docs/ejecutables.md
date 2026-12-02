# Ejecutables de Windows, macOS y Linux

Cómo se generan los binarios y cómo se publican. Para el detalle del entorno,
consulta [desarrollo.md](desarrollo.md).

## 1. Idea general

PyInstaller **no compila para otros sistemas**: cada binario se genera en su
propio sistema operativo. Por eso el proyecto usa dos vías:

| Vía | Cuándo | Resultado |
|---|---|---|
| `python build.py` en tu máquina | desarrollo y pruebas | binario del sistema actual en `dist/` |
| GitHub Actions | cada etiqueta `v*` | Windows x64, Linux x64, macOS ARM64 y (opcional) macOS Intel |

## 2. Windows

```powershell
py -3 -m pip install --upgrade pyinstaller
py build.py
```

Genera `dist\PDF-Split_Certificates.exe`: un solo archivo, sin Python, con
interfaz web y motor PDF incluidos.

La variante en carpeta se compila con `--carpeta`:

```powershell
py build.py --carpeta
```

Genera `dist\PDF-Split_Certificates\` (ejecutable + `_internal\`) y
`dist\PDF-Split_Certificates-portable.zip`. **Es la versión recomendada en
Windows**: al no autoextraerse, evita la mayor parte de los avisos de antivirus.

- Icono: `assets/pdf_split_certificates.ico`.
- Versión y metadatos: `assets/version_info.txt` (ProductName «PDF Split
  Certificates», versión 3.4.0.0).
- **Aviso**: el `.exe` va sin firmar. Windows SmartScreen puede pedir
  confirmación («Más información» > «Ejecutar de todas formas») y algunos
  antivirus marcan los ejecutables de PyInstaller como sospechosos por
  comportamiento (se descomprimen en `%TEMP%` al arrancar). No es una
  infección; verifica el SHA-256 publicado en la versión.

Para evitar esa clase de falsos positivos:

1. **Usar el ZIP en carpeta** (`--carpeta`): no hay autoextracción, así que el
   heurístico de comportamiento no tiene qué marcar.
2. **Firmar** el binario con un certificado Authenticode (OV/EV). Es la única
   solución definitiva para SmartScreen: `signtool sign /fd sha256 /tr <timestamp> /td sha256 /a dist\PDF-Split_Certificates.exe`.
3. Enviar el falso positivo a Microsoft (Microsoft Defender) y al fabricante
   del antivirus.

## 3. macOS

```bash
python3 -m pip install --upgrade pyinstaller
python3 build.py
```

Genera `dist/PDF-Split_Certificates` (binario de consola). Para repartirlo:

```bash
# App bundle mínimo (opcional)
pyinstaller --onefile --windowed --name "PDF Split Certificates" \
  --add-data "separador/web:separador/web" \
  --icon assets/pdf_split_certificates.icns pdf_split_certificates.py

# Comprimir conservando el permiso de ejecución
ditto -c -k --keepParent dist/PDF-Split_Certificates PDF-Split_Certificates-macos-arm64.zip
```

Notas:

- **Arquitectura**: en Apple Silicon compila ARM64; para Intel usa un runner
  Intel (`macos-15-intel` en el CI) o `--target-arch x86_64` con el Python
  universal adecuado.
- **Gatekeeper**: sin firma, macOS bloquea el binario descargado. El usuario
  puede abrirlo con clic derecho > Abrir, o `xattr -d com.apple.quarantine`.
  Para distribución pública: firmar con Developer ID y notarizar
  (`xcrun notarytool submit … && xcrun stapler staple …`).
- Alternativa sin binario: `chmod +x "PDF Split Certificates.command"` y usar el
  lanzador que ejecuta el código con el Python del sistema.

## 4. Linux

```bash
python3 -m pip install --upgrade pyinstaller
python3 build.py
```

Genera `dist/PDF-Split_Certificates` y `dist/pdf-split-certificates-linux.tar.gz`
con el binario dentro (el `.tar.gz` conserva el permiso de ejecución).

- Para que funcione en la mayoría de distribuciones, compila en una base
  antigua (el CI usa Ubuntu 22.04): las `glibc` nuevas no corren en sistemas
  viejos.
- Alternativas: `pipx install .`, el lanzador `pdf-split-certificates.sh` o un
  paquete `AppImage`/`flatpak` (no incluido).

## 5. Publicar la versión

1. Sube `__version__` y `version_info.txt`, y anota el cambio en `CHANGELOG.md`.
2. Etiqueta y sube: `git tag -a v3.3 -m "PDF Split Certificates 3.3" && git push origin main --tags`.
3. El flujo `CI` compila los binarios y deja los artefactos:
   `pdf-split-certificates-{windows-x64,linux-x64,macos-arm64,macos-x64}`.
4. Crea la versión en GitHub y adjunta los binarios con nombres estables:
   `PDF-Split_Certificates.exe`, `PDF-Split_Certificates-linux-x64.tar.gz`,
   `PDF-Split_Certificates-macos-arm64.zip`, `PDF-Split_Certificates-macos-x64.zip`.
5. Publica `SHA256SUMS.txt` para que cualquiera verifique la descarga:

   ```bash
   sha256sum PDF-Split_Certificates* > SHA256SUMS.txt
   ```
