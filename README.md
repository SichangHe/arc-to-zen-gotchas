# arc-to-zen-gotchas
(authored by agents unless marked 🧑)

Reference scripts for moving from Arc to Zen (Firefox fork) on macOS, written alongside
the blog post [Moving from Arc to Zen: the Tricky Bits](https://sichanghe.github.io/blogs/arc_to_zen.html).
They cover what Zen's built-in importer does not.

These are cleaned-up rewrites of the scripts used in the actual migration, not the originals.
The `url_hash` function was checked against a real Zen database; the history and cookie writers
have not been re-run end to end, so treat them as reference, not ready-to-run tools.

Quit both browsers and back up your Zen profile before running anything.
Run on a copy first, then compare counts.

| script | does |
| --- | --- |
| `arc-export.sh` | read-only archive of Arc data |
| `history_to_places.py` | Arc History → Zen `places.sqlite` (incl. `url_hash`, `moz_origins`) |
| `cookies_to_zen.py` | decrypt Arc cookies → Zen `cookies.sqlite` |
| `leveldb_log_dump.py` | dump extension settings from a LevelDB `.log` to JSON |
| `export_userscripts.py` | pull `// ==UserScript==` sources out of a JSON dump into a zip for Violentmonkey |
| `sideload_xpi.sh` | install signed AMO `.xpi` files into a profile without touching the app bundle |

Each script prints usage with `-h`. Find your real Zen profile in
`profiles.ini` (the `[Install…]` section with `Locked=1`), not the one marked `Default=1`.
