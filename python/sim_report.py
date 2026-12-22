"""Adds up the battles printed by godot/tests/sim.gd (lines starting "SIM ").
    python sim_report.py FILE [FILE ...]
"""
import json
import sys
from collections import defaultdict


def main(paths):
    rows = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            rows += [json.loads(line[4:]) for line in f if line.startswith("SIM ")]
    by = defaultdict(list)
    for r in rows:
        by[r["ch"]].append(r)
    print(f"{len(rows)} battles\n")
    print("| Ch | Objective | Battles | Deployed | Lost (fighters) | Most lost | Lords lost | Folk lost | Won | Lost | Unfinished |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    over = []
    for ch in sorted(by):
        g = by[ch]
        n = len(g)
        avg = lambda k: sum(r[k] for r in g) / n
        res = lambda v: 100 * sum(r["result"] == v for r in g) / n
        objs = "/".join(sorted({r["objective"] for r in g}))
        print(f"| {ch} | {objs} | {n} | {avg('deployed'):.1f} | {avg('lost'):.1f} | {max(r['lost'] for r in g)} | "
              f"{avg('lords_lost'):.1f} | {avg('folk_lost'):.1f} | {res('win'):.0f}% | {res('lose'):.0f}% | {res('unfinished'):.0f}% |")
        if avg("lost") > 12:
            over.append(ch)
    n = len(rows)
    print(f"\nAll chapters: {sum(r['deployed'] for r in rows) / n:.1f} deployed, {sum(r['lost'] for r in rows) / n:.2f} fighters lost, "
          f"{sum(r['folk_lost'] for r in rows) / n:.2f} folk lost per battle; "
          f"won {100 * sum(r['result'] == 'win' for r in rows) / n:.0f}%, lost {100 * sum(r['result'] == 'lose' for r in rows) / n:.0f}%, "
          f"unfinished {100 * sum(r['result'] == 'unfinished' for r in rows) / n:.0f}%")
    print("Chapters averaging more than 12 fighters lost:", over or "none")
    why = defaultdict(int)
    for r in rows:
        if r["result"] == "lose":
            why[r["why"]] += 1
    print("Why battles were lost:", dict(why))


if __name__ == "__main__":
    main(sys.argv[1:])
