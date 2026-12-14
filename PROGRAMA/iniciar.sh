#!/usr/bin/env bash
# HIPNO-LAB - iniciador do Linux e do macOS
cd "$(dirname "$0")" || exit 1
PY=".venv/bin/python"
if [ ! -x "$PY" ]; then
  SISPY=""
  for candidato in python3 python; do
    if command -v "$candidato" >/dev/null 2>&1 && "$candidato" -c 'import sys; sys.exit(sys.version_info < (3,10))' >/dev/null 2>&1; then
      SISPY="$candidato"
      break
    fi
  done
  if [ -z "$SISPY" ]; then
    echo "[ERRO] Python 3.10+ nao encontrado."
    if [ "$(uname)" = "Darwin" ]; then echo "  Instale: brew install python@3.12"; else echo "  Instale: sudo apt install python3 python3-venv"; fi
    exit 1
  fi
  "$SISPY" instalar.py || exit 1
  "$PY" instalar.py --verificar-inicio || exit 1
elif ! "$PY" instalar.py --verificar-inicio; then
  "$PY" instalar.py || exit 1
  "$PY" instalar.py --verificar-inicio || exit 1
fi
[ -f app/main.py ] || { echo "[ERRO] app/main.py ausente."; exit 1; }
echo "Abrindo o HIPNO-LAB..."
exec "$PY" app/main.py
