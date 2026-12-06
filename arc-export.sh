#!/bin/bash
# Arc read-only export (authored by agents unless marked 🧑)
# Copies Arc's data into one archive on the Desktop. Changes nothing in Arc.
# Run with Arc quit: bash arc-export.sh
set -euo pipefail

SRC="$HOME/Library/Application Support/Arc"
[ -d "$SRC" ] || { echo "Arc data not found at $SRC"; exit 1; }
if pgrep -xq Arc; then echo "Please quit Arc first (Cmd+Q), then rerun."; exit 1; fi

STAMP=$(date +%Y%m%d-%H%M%S)
OUT="$HOME/Desktop/arc-export-$STAMP"
mkdir -p "$OUT"

# Sidebar (Spaces, pinned tabs, open tabs), archive, and window state
for f in "$SRC"/Storable*.json; do [ -e "$f" ] && cp -p "$f" "$OUT/"; done

# Per-profile data: history, logins (encrypted), cookies, site storage, settings
cd "$SRC/User Data"
for p in Default "Profile "*; do
  [ -d "$p" ] || continue
  mkdir -p "$OUT/profiles/$p"
  for item in History "Login Data" Cookies Bookmarks Preferences "Web Data" \
              Favicons "Local Storage" IndexedDB Sessions; do
    [ -e "$p/$item" ] && cp -Rp "$p/$item" "$OUT/profiles/$p/"
  done
done
[ -e "Local State" ] && cp -p "Local State" "$OUT/"

# Inventory so we can verify counts after import
{
  echo "Arc version: $(defaults read /Applications/Arc.app/Contents/Info CFBundleShortVersionString 2>/dev/null || echo unknown)"
  echo "macOS: $(sw_vers -productVersion)"
  for h in "$OUT"/profiles/*/History; do
    echo "$h: $(sqlite3 "file:$h?immutable=1" 'select count(*) from visits' 2>/dev/null) visits"
  done
} > "$OUT/inventory.txt"

tar -czf "$OUT.tar.gz" -C "$HOME/Desktop" "arc-export-$STAMP"
rm -rf "$OUT"
echo "Done: $OUT.tar.gz"
echo "Saved passwords stay encrypted in this archive; nothing is uploaded anywhere."
