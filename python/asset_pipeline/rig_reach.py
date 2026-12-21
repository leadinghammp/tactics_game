#!/usr/bin/env python3
"""rig_reach.py <run_dir> - after a build, move each melee attacker's run length so its farthest reach lands on the enemy.

Reads <key>_reach.json (written by rig_cast) and updates reach_table.json: D_new = D_old + (ENEMY - measured reach)."""
import json, sys
from pathlib import Path
import rig_style as st

d = Path(sys.argv[1])
table = st.load_table()
for f in sorted(d.glob("*_reach.json")):
    key = f.name[:-len("_reach.json")]
    if key in st.MELEE_OFF:
        continue
    got = json.loads(f.read_text())
    row = table.setdefault(key, {})
    for name, rx in got.items():
        if (key, name) == ("nerys", "normal"):
            continue
        old = row.get(name, 0.0)
        new = max(0.0, old + (st.ENEMY - rx))
        print(f"{key:11s} {name:6s} reach {rx:4d}  run {old:5.1f} -> {new:5.1f}")
        row[name] = round(new, 1)
(Path(st.__file__).resolve().parent / st.TABLE_FILE).write_text(json.dumps(table, indent=1))
