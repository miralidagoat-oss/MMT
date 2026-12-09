#!/usr/bin/env python3
"""Writes PREREG_R18.md: the hand-written head (argv[1]) and the catalogue table generated from r18_mech's registry."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r18_core as C  # noqa: E402
import r18_mech as M  # noqa: E402


def main(head, out):
    L = [open(head).read().rstrip(), "", "## The catalogue", "",
         "Rating: 2 / 1 / 0 as in tier 2; the reason is given for every 2. Family letters: D daily structure, O overnight,"
         " P the open, M timing, V volatility, U volume, X NQ vs ES, A price action, R intraday reversion, I 5-minute"
         " indicators, C calendar and events, N overnight holds, Q statistical, L levels, Z other own ideas.", "",
         "| id | family | source | the rule (one fixed setting) | rating |", "|---|---|---|---|---|"]
    for m in C.MECH:
        r = M.RATE[m["id"]]
        why = f" ({M.WHY2[m['id']]})" if r == 2 else ""
        L.append(f"| {m['id']} | {m['family']} | {m['source']} | {m['rule']} | {r}{why} |")
    L.append("")
    open(out, "w").write("\n".join(L))
    print(len(C.MECH), "rules")


if __name__ == "__main__":
    main(*sys.argv[1:3])
