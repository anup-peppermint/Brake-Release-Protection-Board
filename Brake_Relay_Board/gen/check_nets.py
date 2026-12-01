#!/usr/bin/env python3
"""Check that the wired schematic's netlist joins exactly the pins intended in make_sch.PARTS."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sexp, make_sch
nl = sexp.parse(open(os.path.join(HERE, "..", "Reports", "brake_relay_board.net"), encoding="utf-8").read())
got = set()
for n in sexp.find(sexp.first(nl, "nets"), "net"):
    got.add(frozenset((sexp.first(x, "ref")[1], sexp.first(x, "pin")[1]) for x in sexp.find(n, "node")))
want = {}
for ref, (_, _, _, _, nets) in make_sch.PARTS.items():
    for pin, net in nets.items():
        want.setdefault(net, set()).add((ref, pin))
want = {frozenset(v): k for k, v in want.items()}
ok = True
for grp, name in want.items():
    if grp not in got:
        ok = False; print("MISMATCH:", name, sorted(grp))
for grp in got - set(want):
    ok = False; print("UNEXPECTED NET:", sorted(grp))
print("netlist check:", "PASS - %d nets match the intended connections" % len(want) if ok else "FAIL")
sys.exit(0 if ok else 1)
