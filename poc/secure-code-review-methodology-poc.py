#!/usr/bin/env python3
# LAB-ONLY: plans a review against fixture source you write yourself (in the
# lab). No exploitation -- this is the route-map-first methodology from the
# notes, reduced to a planner: read the routes, rank the sinks they reach,
# and hand the reviewer a queue ordered by what actually decides severity.
#
# What it proves: "refuse to read most of the code" is computable. Given a
# routes file and a sink catalog, the planner scores every (route, sink) pair
# by trust distance -- request input to dangerous operation -- and emits a
# reading order that skips the code that cannot matter.
#
# Expected output shape:
#   [queue ] /api/admin/restore  -> restore_backup(path)  TRUST: client path
#            -> rank 1 (auth: none, sink: file write)
#   [queue ] /api/user/export    -> export_csv(user_id)   TRUST: session
#            -> rank 3 (auth: session, sink: file read via id)
#   [skip  ] /static/*           no sinks reachable -- do not read
#   [plan  ] 5 routes, 4 queued, 1 skipped; read 2 files before anything else

import os
import re
import sys

# Sink catalog, ranked by what the operation decides. Names are the fixture's.
SINKS = {
    "file write": (re.compile(r"open\([^)]*['\"]w"), 10),
    "subprocess": (re.compile(r"subprocess\.(call|run|Popen)\("), 10),
    "sql execute": (re.compile(r"cursor\.execute\("), 9),
    "file read": (re.compile(r"open\("), 6),
    "render": (re.compile(r"render_template_string\(|markdown\("), 4),
}


def parse_routes(path):
    """Fixture: 'method,path,auth,handler' lines."""
    routes = []
    for line in open(path, encoding="ascii"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("method"):
            continue
        routes.append([x.strip() for x in line.split(",")])
    return routes


def scan_source(root):
    """Map handler name -> [(line, sink-kind)] for every file under root."""
    table = {}
    for dirpath, _dirs, names in os.walk(root):
        for name in sorted(names):
            if not name.endswith(".py"):
                continue
            text = open(os.path.join(dirpath, name), encoding="ascii").read()
            for block in re.split(r"(?m)^(?=def )", text):
                m = re.match(r"def\s+(\w+)", block)
                if not m:
                    continue
                handler = m.group(1)
                for kind, (rx, _w) in SINKS.items():
                    for hit in rx.finditer(block):
                        line = block.count("\n", 0, hit.start()) + 1
                        table.setdefault(handler, []).append(
                            (line, kind))
    return table


def main():
    routes_path = sys.argv[1] if len(sys.argv) > 1 else "routes.csv"
    src = sys.argv[2] if len(sys.argv) > 2 else "app"
    routes = parse_routes(routes_path)
    table = scan_source(src)
    queued, skipped = 0, 0
    ranked = []
    for _method, path, auth, handler in routes:
        hits = table.get(handler, [])
        if not hits:
            skipped += 1
            print("[skip  ] %-28s no sinks reachable -- do not read" % path)
            continue
        auth_rank = {"none": 3, "session": 1, "admin": 0}[auth]
        for line, kind in hits:
            weight = SINKS[kind][1] + auth_rank
            ranked.append((weight, path, auth, handler, line, kind))
            queued += 1
    for weight, path, auth, handler, line, kind in sorted(ranked,
                                                          reverse=True):
        print("[queue ] %-24s -> %-18s TRUST: %-8s -> rank: %s (auth: %s,"
              " sink: %s at line %d)" % (path, handler, auth, weight, auth,
                                         kind, line))
    files = sorted({h for _w, _p, _a, h, _l, _k in ranked})
    print("[plan  ] %d routes, %d queued, %d skipped; read %s first"
          % (len(routes), queued, skipped, ", ".join(files[:2]) or "nothing"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
