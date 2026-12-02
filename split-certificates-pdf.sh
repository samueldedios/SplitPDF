#!/usr/bin/env bash
# Split Certificates PDF - lanzador para Linux
# Uso:  ./split-certificates-pdf.sh [archivo.pdf ...]
#       (o arrastra el PDF sobre el .sh desde tu gestor de archivos, si lo permite)
# Si no tiene permiso de ejecución:  chmod +x split-certificates-pdf.sh

cd "$(dirname "$0")" || exit 1
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

PY=""
for candidato in python3 python3.13 python3.12 python3.11 python3.10 python3.9 python3.8; do
    if command -v "$candidato" >/dev/null 2>&1; then
        PY="$candidato"
        break
    fi
done

if [ -z "$PY" ]; then
    echo "[ERROR] No se encontró Python 3. Instálalo con el gestor de paquetes de tu distribución:"
    echo "        Debian/Ubuntu:  sudo apt install python3 python3-tk"
    echo "        Fedora:         sudo dnf install python3 python3-tkinter"
    echo "        Arch:           sudo pacman -S python tk"
    exit 1
fi

"$PY" split_certificates_pdf.py "$@"
estado=$?

if [ -t 0 ]; then
    echo
    read -r -p "Presione Enter para cerrar..." _
fi
exit $estado
