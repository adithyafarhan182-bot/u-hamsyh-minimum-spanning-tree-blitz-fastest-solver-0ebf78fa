"""Minimum spanning tree weight, fastest-solver entry.

Reads the single graph file in /input and writes the answer to the
matching file in /output.

Method: Kruskal's algorithm.  Edges are packed into single integers
``(w << 32) | (u << 16) | v`` (vertices fit in 16 bits), so sorting
the edges by weight is one C-level sort of plain ints, and the scan
that follows unpacks endpoints with shifts.  Union-find stores the
component size negated at each root, which keeps the find loop to a
single array and a sign test.

Two shapes get a cheaper scan, chosen from the input itself:

* Small weights (max weight under 16384, as when every weight is
  1, 2 or 3): edges are bucketed by weight instead of sorted.
* Dense graphs (many more edges than vertices): component labels
  are maintained small-to-large, so testing an edge is two label
  lookups instead of two finds; the relabelling cost is bounded by
  the small vertex count.

Parsing: the input format is plain decimal integers separated by a
single space or newline, so for large inputs the separators are
translated to commas and the result is handed to the C JSON parser,
which builds the integer list faster than splitting and converting
token by token.  Small inputs take the plain split path and never
pay the json import.
"""

from os import listdir


def _kruskal_sorted(edges, n):
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1
    for e in edges:
        ru = (e >> 16) & 65535
        rv = e & 65535
        pu = parent[ru]
        if pu >= 0:
            while parent[pu] >= 0:
                pu = parent[pu]
            parent[ru] = pu
            ru = pu
        pv = parent[rv]
        if pv >= 0:
            while parent[pv] >= 0:
                pv = parent[pv]
            parent[rv] = pv
            rv = pv
        if ru == rv:
            continue
        if parent[ru] > parent[rv]:
            ru, rv = rv, ru
        parent[ru] += parent[rv]
        parent[rv] = ru
        total += e >> 32
        taken += 1
        if taken == need:
            return total
    return -1


def _kruskal_labelled(edges, n):
    comp = list(range(n))
    members = [[i] for i in range(n)]
    total = 0
    taken = 0
    need = n - 1
    for e in edges:
        ru = comp[(e >> 16) & 65535]
        rv = comp[e & 65535]
        if ru == rv:
            continue
        mu = members[ru]
        mv = members[rv]
        if len(mu) < len(mv):
            ru, rv, mu, mv = rv, ru, mv, mu
        for x in mv:
            comp[x] = ru
        mu += mv
        members[rv] = None
        total += e >> 32
        taken += 1
        if taken == need:
            return total
    return -1


def _kruskal_bucketed(buckets, n):
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1
    for weight, bucket in enumerate(buckets):
        for uv in bucket:
            ru = uv >> 16
            rv = uv & 65535
            pu = parent[ru]
            if pu >= 0:
                while parent[pu] >= 0:
                    pu = parent[pu]
                parent[ru] = pu
                ru = pu
            pv = parent[rv]
            if pv >= 0:
                while parent[pv] >= 0:
                    pv = parent[pv]
                parent[rv] = pv
                rv = pv
            if ru == rv:
                continue
            if parent[ru] > parent[rv]:
                ru, rv = rv, ru
            parent[ru] += parent[rv]
            parent[rv] = ru
            total += weight
            taken += 1
            if taken == need:
                return total
    return -1


_SEPARATORS = bytes.maketrans(b" \n", b",,")


def solve(data):
    if len(data) < 65536:
        nums = list(map(int, data.split()))
    else:
        from json import loads

        text = data.translate(_SEPARATORS)
        if text.endswith(b","):
            text = text[:-1]
        nums = loads(b"[" + text + b"]")
    n = nums[0]
    if n == 1:
        return 0
    if nums[1] < n - 1:
        return -1
    u = nums[2::3]
    v = nums[3::3]
    w = nums[4::3]
    del nums
    # A quick sample first: only pay for a full max() scan when the
    # weights look small enough to bucket.
    if max(w[:512]) < 16384:
        top = max(w)
        if top < 16384:
            buckets = [[] for _ in range(top + 1)]
            for uu, vv, ww in zip(u, v, w):
                buckets[ww].append((uu << 16) | vv)
            return _kruskal_bucketed(buckets, n)
    edges = sorted([(ww << 32) | (uu << 16) | vv for uu, vv, ww in zip(u, v, w)])
    if len(edges) > 8 * n:
        return _kruskal_labelled(edges, n)
    return _kruskal_sorted(edges, n)


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    answer = solve(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "w") as f:
        f.write(str(answer) + "\n")


if __name__ == "__main__":
    main()
