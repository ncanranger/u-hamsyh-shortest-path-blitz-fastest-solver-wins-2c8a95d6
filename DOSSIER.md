# DOSSIER — Shortest Path Blitz

Solver: packed-int Dijkstra per distinct source, Dial buckets for
small weights, bidirectional Dijkstra for repeated pairs. Python 3.13,
stdlib only, `main.py` at repo root. Reads `/input/<id>.in`, writes
`/output/<id>.out`, one exact integer answer per query (`-1` if
unreachable).

## Why this shape

The hidden tests (per RULES.txt) reward reuse: a few sources with
10,000 queries each, one test with 50,000 queries over 25 pairs, one
with weights 0–2, many-source small graphs, a hub fan-out, a long
chain with answers past 2^53. So:

- Group by source; stop when the last asked target settles.
- Repeated pairs get bidirectional search per distinct pair instead of
  full per-source scans.
- Small weights get Dial's circular buckets (pending distances lie
  within `[d, d + max_w]`); a long distance scan converts to a heap.
- Everything hot is a packed int: edges `(v << 40) | w`, heap keys
  `(dist << 15) | node`. Parsing uses the stdlib json C scanner over a
  comma-translated copy of the fixed-format input.
- Sink nodes nobody asked about are never pushed. Fresh `dist[]` per
  source (C memset) beats touched-node reset bookkeeping.

## Verification

- Kit examples (ex1, ex2, ex3, p1-practice): byte-identical to the
  reference outputs.
- Fuzz vs Bellman-Ford (tiny graphs) and an independent heapq Dijkstra
  (medium/structured/repeated/many-component regimes): 4,772 cases,
  487,917 queries, 0 mismatches.
- Simulated hidden-test shapes run in tens of milliseconds locally,
  far inside the 0.6–1.65 s caps.
