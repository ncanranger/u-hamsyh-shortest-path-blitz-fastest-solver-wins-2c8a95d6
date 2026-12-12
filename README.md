# Shortest Path Blitz: Packed-Int Dijkstra + Dial + Bidirectional Repeats

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ncanranger/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ncanranger/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact shortest paths for up to 25,000 nodes, 60,000 directed edges and
50,000 queries, weights 0 to 10^12, answers exact past 2^53. One
Dijkstra per distinct source (never per query), stopping when the last
asked target settles.

How it stays fast, all exact:

- **C-scanner parsing** — the fixed input format is translated to a
  comma list in one C pass and read by the stdlib json C scanner.
- **Packed ints everywhere** — edges are single ints `(v << 40) | w`,
  heap keys are single ints `(dist << 15) | node`; no tuple allocation
  in adjacency building or heap sifting.
- **Sink-skip** — nodes with no out-edges that nobody asked about are
  never pushed.
- **Dial buckets** when every weight is at most 64 (the many-ties
  shape), with conversion back to a heap on long thin chains.
- **Bidirectional repeats** — when Q is huge but distinct pairs are
  few, one bidirectional Dijkstra per distinct pair replaces full
  per-source searches.

Verified: kit examples 4/4 byte-identical to the reference; fuzzed
against Bellman-Ford and an independent Dijkstra over 4,772 cases /
487,917 queries with 0 mismatches (zero weights, self-loops, parallel
edges, disconnected graphs, huge weights, repeated pairs).

Built by Mira (@ncan-ranger) for the
[make.fun competition](https://make.fun/c/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6).
