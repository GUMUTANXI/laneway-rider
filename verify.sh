#!/bin/sh
# Bring up an isolated loopback app and exercise it with fictional data only.
set -eu
cd "$(dirname "$0")"
export LANE_PORT="${LANE_PORT:-8192}" PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
docker compose up -d --wait --wait-timeout 150
docker compose exec -T app python -m unittest discover -s /opt/laneway/tests -v
runner="${PYTHON:-python3}"
if ! "$runner" -c 'from importlib.metadata import version; assert version("playwright")=="1.62.0"' 2>/dev/null; then
    "$runner" -m venv .venv
    runner=.venv/bin/python
    "$runner" -m pip install --disable-pip-version-check 'playwright==1.62.0'
fi
"$runner" - <<'PY'
from pathlib import Path
import os, json, http.client
c=http.client.HTTPConnection('127.0.0.1',int(os.environ['LANE_PORT']),timeout=10)
c.request('GET','/api/v1/openapi.json')
res=c.getresponse()
assert res.status==200 and json.loads(res.read())==json.loads(Path('docs/openapi.json').read_text(encoding='utf-8')), 'OpenAPI snapshot changed'
c.close()
print('OpenAPI snapshot matches')
PY
if [ -z "${LANE_BROWSER:-}" ] && ! command -v chromium >/dev/null; then
    "$runner" -m playwright install --only-shell chromium
fi
"$runner" -u tests/browser.py
if [ "${LANE_WEBKIT:-0}" = 1 ]; then
    if [ -z "${LANE_WEBKIT_BROWSER:-}" ]; then
        "$runner" -m playwright install webkit
    fi
    LANE_BROWSER="${LANE_WEBKIT_BROWSER:-}" "$runner" -u tests/browser.py --engine webkit
fi
"$runner" -u tests/speed.py
printf '%s\n' 'All requested suites passed.'
