#!/usr/bin/env bash
# HIPNO-LAB - iniciador do Linux e do macOS
# Uso: ./iniciar.sh   (na 1a vez: chmod +x iniciar.sh)
cd "$(dirname "$0")" || exit 1
PY=".venv/bin/python"
if [ ! -x "$PY" ]; then
  SISPY="$(command -v python3 || command -v python)"
  if [ -z "$SISPY" ]; then
    echo "[ERRO] Python 3.10+ nao encontrado."
    if [ "$(uname)" = "Darwin" ]; then echo "  Instale:  brew install python@3.12"; else echo "  Instale:  sudo apt install python3 python3-venv"; fi
    exit 1
  fi
  "$SISPY" instalar.py || exit 1
else
  "$PY" instalar.py || exit 1
fi
echo
echo "Abrindo o HIPNO-LAB..."
exec "$PY" app/main.py
