#!/bin/bash
# Запуск на Mac и Linux: bash run.sh
# Первый раз сам поставит всё нужное (Python и библиотеки), дальше запускается сразу.
cd "$(dirname "$0")" || exit 1

find_uv() {
  command -v uv 2>/dev/null && return
  for p in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do [ -x "$p" ] && { echo "$p"; return; }; done
  return 1
}

UV="$(find_uv)"
if [ -z "$UV" ]; then
  echo "Первый запуск: ставлю uv — он сам скачает Python и нужные библиотеки (пара минут)…"
  if command -v curl >/dev/null 2>&1; then curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
  elif command -v wget >/dev/null 2>&1; then wget -qO- https://astral.sh/uv/install.sh | sh >/dev/null 2>&1; fi
  UV="$(find_uv)"
fi

if [ -n "$UV" ]; then
  "$UV" run --no-project --quiet --python 3.12 --with-requirements requirements.txt python -m insights "$@"
  exit $?
fi

# Запасной путь — уже установленный Python 3.9+
PY="$(command -v python3 || command -v python)"
if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "Не получилось поставить Python автоматически."
  echo "Поставь Python 3.12 с https://www.python.org/downloads/ и запусти снова."
  exit 1
fi
echo "Использую $("$PY" --version 2>&1). Готовлю окружение…"
[ -d .venv ] || "$PY" -m venv .venv || exit 1
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || exit 1
.venv/bin/python -m insights "$@"
