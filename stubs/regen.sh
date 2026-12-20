#!/usr/bin/env bash
# Regenerate the stubs of picogame and picogame3d from a CircuitPython release.
# Usage: stubs/regen.sh /path/to/circuitpython TAG      (e.g. 11.0.0)
# Needs: pip install isort black adafruit-circuitpython-typing   (PYTHON=... to use a venv)
set -euo pipefail
CP="${1:?path to a circuitpython checkout}"
TAG="${2:?release tag, e.g. 11.0.0}"
HERE="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git -C "$CP" archive "$TAG" shared-bindings/picogame shared-bindings/picogame3d tools/extract_pyi.py | tar -x -C "$TMP"
cd "$TMP"                         # extract_pyi.py takes a relative path only
for m in picogame picogame3d; do
    "${PYTHON:-python3}" tools/extract_pyi.py "shared-bindings/$m" "out/$m"
    mkdir -p "$HERE/$m-stubs"
    cp "out/$m/__init__.pyi" "$HERE/$m-stubs/__init__.pyi"
    touch "$HERE/$m-stubs/py.typed"
done
