"""Shortest Path Blitz: fastest exact solver (Python 3.13, stdlib only).

Reads one case from /input/<id>.in, writes Q answers to /output/<id>.out.
Standard input is closed and standard output is not read.

Method: group queries by source and run one Dijkstra per distinct source
(never one per query), stopping as soon as every target asked from that
source has been settled. Exact integer arithmetic throughout; weights up
to 10^12 and path totals past 2^53 stay exact.

Speed notes (all exact, no heuristics):
  * Parsing: the input format is fixed (decimal integers separated by one
    space, LF line ends), so spaces/newlines are translated to commas in
    one C pass and the C scanner behind the stdlib json module reads the
    integer list. Falls back to split+int if the scanner is unavailable.
  * Packed edges: each directed edge is one int, (v << 40) | w (weights
    are at most 10^12 < 2^40), so adjacency building allocates no tuples.
    Self-loops are kept; with w >= 0 they can never improve a distance.
  * Packed heap keys: heap entries are single ints, (dist << 15) | node
    (N <= 25,000 < 2^15), which the C heap sifts faster than tuples.
  * Sink-skip: a node with no out-edges that nobody asked about is never
    pushed; its distance cannot affect any answer.
  * Dial buckets when every weight is small (<= 64): a circular bucket
    array replaces the heap; a long empty scan converts back to a heap.
  * Fresh dist[]/mark arrays per source: list/bytearray replication is a
    C memset, cheaper than tracking and resetting touched nodes, and it
    keeps many-source tests free of O(N) Python-level clearing.
  * Repeated pairs: when Q is huge but the distinct (s, t) pairs are few,
    one bidirectional Dijkstra per distinct pair (forward on the graph,
    backward on the reversed graph) replaces full per-source searches.
"""

import os
from _heapq import heappop, heappush, heapify

try:
    from _json import make_scanner
except ImportError:  # pragma: no cover - CPython always ships _json
    make_scanner = None

_INF = 1 << 62
_MASK = (1 << 40) - 1
_TAB = bytes.maketrans(b" \n", b",,")


def _parse(data):
    """All integers of the case as one list, via the C json scanner."""
    if make_scanner is not None:
        class _Ctx:
            pass

        ctx = _Ctx()
        ctx.object_hook = None
        ctx.parse_int = int
        ctx.parse_float = float
        ctx.parse_constant = int
        ctx.strict = True
        ctx.object_pairs_hook = None
        ctx.memo = {}
        scan = make_scanner(ctx)
        # Format guarantee: single spaces, LF after every line including
        # the last, so the translated text ends with exactly one comma.
        text = "[" + data.translate(_TAB).decode()[:-1] + "]"
        return scan(text, 0)[0]
    return list(map(int, data.split()))


def _heap_run(adj, dist, active, is_target, remaining, heap):
    """Dijkstra with a binary heap of packed keys; stops at last target."""
    push = heappush
    pop = heappop
    mask = _MASK
    while heap:
        key = pop(heap)
        u = key & 32767
        d = key >> 15
        if d != dist[u]:
            continue
        if is_target[u]:
            is_target[u] = 0
            remaining -= 1
            if remaining == 0:
                return 0
        for e in adj[u]:
            v = e >> 40
            nd = d + (e & mask)
            if nd < dist[v] and active[v]:
                dist[v] = nd
                push(heap, (nd << 15) | v)
    return remaining


def _dial_run(adj, dist, active, is_target, remaining, source, max_w):
    """Dial's algorithm for small integer weights (circular buckets).

    Pending distances always lie within [d, d + max_w], so max_w + 1
    buckets suffice. Returns (remaining, heap): heap is None normally;
    if the distance scan runs far (a long thin chain), the pending
    buckets are converted to a heap and the caller finishes with it.
    """
    width = max_w + 1
    buckets = [[] for _ in range(width)]
    buckets[0].append(source)
    pending = 1
    d = 0
    cur = 0
    mask = _MASK
    while pending:
        bucket = buckets[cur]
        if not bucket:
            d += 1
            cur += 1
            if cur == width:
                cur = 0
            if d > 12000:
                heap = []
                for offset in range(width):
                    want = d + offset
                    for v in buckets[(cur + offset) % width]:
                        if dist[v] == want:
                            heap.append((want << 15) | v)
                heapify(heap)
                return remaining, heap
            continue
        while bucket:
            u = bucket.pop()
            pending -= 1
            if dist[u] != d:
                continue
            if is_target[u]:
                is_target[u] = 0
                remaining -= 1
                if remaining == 0:
                    return 0, None
            for e in adj[u]:
                v = e >> 40
                w = e & mask
                nd = d + w
                if nd < dist[v] and active[v]:
                    dist[v] = nd
                    idx = cur + w
                    if idx >= width:
                        idx -= width
                    buckets[idx].append(v)
                    pending += 1
    return remaining, None


def _bidir(adj, rev, n, source, target):
    """Exact bidirectional Dijkstra for one pair; _INF if unreachable."""
    if source == target:
        return 0
    df = [_INF] * n
    db = [_INF] * n
    df[source] = 0
    db[target] = 0
    hf = [source]
    hb = [target]
    best = _INF
    push = heappush
    pop = heappop
    mask = _MASK
    while hf and hb:
        top_f = hf[0] >> 15
        top_b = hb[0] >> 15
        if top_f + top_b >= best:
            break
        if top_f <= top_b:
            key = pop(hf)
            u = key & 32767
            d = key >> 15
            if d != df[u]:
                continue
            meet = d + db[u]
            if meet < best:
                best = meet
            for e in adj[u]:
                v = e >> 40
                nd = d + (e & mask)
                if nd < df[v]:
                    df[v] = nd
                    push(hf, (nd << 15) | v)
                    meet = nd + db[v]
                    if meet < best:
                        best = meet
        else:
            key = pop(hb)
            u = key & 32767
            d = key >> 15
            if d != db[u]:
                continue
            meet = df[u] + d
            if meet < best:
                best = meet
            for e in rev[u]:
                v = e >> 40
                nd = d + (e & mask)
                if nd < db[v]:
                    db[v] = nd
                    push(hb, (nd << 15) | v)
                    meet = df[v] + nd
                    if meet < best:
                        best = meet
    return best


def solve(nums):
    n, m, q = nums[0], nums[1], nums[2]
    qbase = 3 + 3 * m
    if m == 0:
        return [0 if nums[qbase + 2 * i] == nums[qbase + 2 * i + 1] else -1
                for i in range(q)]

    us = nums[3:qbase:3]
    vs = nums[4:qbase:3]
    ws = nums[5:qbase:3]
    adj = [[] for _ in range(n)]
    for u, e in zip(us, [(v << 40) | w for v, w in zip(vs, ws)]):
        adj[u].append(e)
    if q >= 30000:
        # Huge Q: worth checking for repeated pairs before grouping. A
        # sample of the weights is not needed here; distinct pairs decide.
        keys = [s * n + t for s, t in
                zip(nums[qbase::2], nums[qbase + 1::2])]
        distinct = dict.fromkeys(keys)
        if len(distinct) <= 200:
            rev = [[] for _ in range(n)]
            for v, e in zip(vs, [(u << 40) | w for u, w in zip(us, ws)]):
                rev[v].append(e)
            for key in distinct:
                s, t = divmod(key, n)
                d = _bidir(adj, rev, n, s, t)
                distinct[key] = -1 if d == _INF else d
            return [distinct[key] for key in keys]

    has_out = bytearray(n)
    for u in us:
        has_out[u] = 1
    # Dial needs the true maximum weight, but a strided sample already
    # proves "too large for Dial" on most tests without a full scan.
    max_w = max(ws[::61])
    if max_w <= 64:
        max_w = max(ws)

    groups = {}
    for i, (s, t) in enumerate(zip(nums[qbase::2], nums[qbase + 1::2])):
        lst = groups.get(s)
        if lst is None:
            groups[s] = [(t, i)]
        else:
            lst.append((t, i))

    answers = [0] * q
    use_dial = max_w <= 64 and n <= 16000
    for source, lst in groups.items():
        dist = [_INF] * n
        is_target = bytearray(n)
        active = bytearray(has_out)
        remaining = 0
        for t, _i in lst:
            if not is_target[t]:
                is_target[t] = 1
                active[t] = 1
                remaining += 1
        dist[source] = 0
        if use_dial:
            remaining, heap = _dial_run(
                adj, dist, active, is_target, remaining, source, max_w)
            if heap is not None and remaining:
                _heap_run(adj, dist, active, is_target, remaining, heap)
        else:
            _heap_run(adj, dist, active, is_target, remaining, [source])
        inf = _INF
        for t, i in lst:
            d = dist[t]
            answers[i] = -1 if d == inf else d
    return answers


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read()
    answers = solve(_parse(data))
    out = "\n".join(map(str, answers)) + "\n"
    target = "/output/" + name[:-3] + ".out" if name.endswith(".in") \
        else "/output/" + name + ".out"
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        view = memoryview(out.encode())
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)
    # Skip interpreter shutdown work; the answer file is already closed.
    os._exit(0)


if __name__ == "__main__":
    main()
