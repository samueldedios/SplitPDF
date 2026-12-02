#!/bin/bash
# PDF Split Certificates - lanzador para macOS
# Uso: doble clic (o arrastra uno o varios PDF sobre este archivo).
# Si macOS lo bloquea la primera vez: clic derecho > Abrir, o ejecuta
#   chmod +x "PDF Split Certificates.command"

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
    echo
    echo "[ERROR] No se encontró Python 3."
    echo "        Instálalo desde https://www.python.org/downloads/"
    echo "        o con Homebrew:  brew install python3"
    echo
    read -r -p "Presione Enter para cerrar..." _
    exit 1
fi

"$PY" pdf_split_certificates.py "$@"
estado=$?

echo
read -r -p "Presione Enter para cerrar..." _
exit $estado
