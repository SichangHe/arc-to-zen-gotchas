#!/bin/bash
# Sideload signed AMO .xpi files into a Zen/Firefox profile without touching the (signed) app bundle.
# usage: sideload_xpi.sh PROFILE_DIR FILE.xpi...
# Sideloaded add-ons land in the overflow menu, not the toolbar.
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,4p' "$0"; exit 1; }
P=$1; shift
mkdir -p "$P/extensions"
for x in "$@"; do
  id=$(unzip -p "$x" manifest.json | python3 -c 'import json,sys; m=json.load(sys.stdin); s=m.get("browser_specific_settings") or m.get("applications") or {}; print(s["gecko"]["id"])')
  cp "$x" "$P/extensions/$id.xpi"
  echo "installed $id"
done
grep -q 'extensions.autoDisableScopes' "$P/user.js" 2>/dev/null ||
  echo 'user_pref("extensions.autoDisableScopes", 0);' >> "$P/user.js"
