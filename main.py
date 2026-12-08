"""Twin-lane packed exact 0/1 knapsack solver.

Reads one batch from /input/<id>.in, writes one answer per case to
/output/<id>.out.  Each case is solved exactly by the cheapest of four
methods, chosen per case from a bit-cost estimate:

  * every usable item fits  -> their total value (no DP at all);
  * capacity DP packed into one big int (SWAR lanes), one lane per
    weight, lane = best value with weight at most that lane;
  * value DP packed the same way, one lane per value, lane = least
    weight reaching that value (lanes just wide enough for
    cap + 1 + twice the total weight, INF = W + 1);
  * meet in the middle for n <= 30 when both packed DPs are dearer.

Lane-wise max/min uses a guard bit per lane: with the guard set on one
operand, a subtraction leaves the guard set exactly where that operand
is >= the other, with no borrow leaking across lanes.  The guard mask
is then spread to whole lanes by one shift and one multiply.
"""

import os
from bisect import bisect_right


def _repunit(lanes, bits):
    """Sum of 1 << (i*bits) for i in range(lanes): one 1-bit per lane."""
    return ((1 << (bits * lanes)) - 1) // ((1 << bits) - 1)


def _cap_dp(ws, vs, cap, total_v, cache):
    """Packed capacity DP.  Returns best value with weight <= cap."""
    bits = total_v.bit_length() + 1
    key = (cap, bits)
    got = cache.get(key)
    if got is None:
        rep = _repunit(cap + 1, bits)
        got = (rep, rep << (bits - 1), (1 << bits) - 1,
               (1 << (bits * (cap + 1))) - 1)
        cache[key] = got
    rep, guard, lane_mask, valid = got
    top = bits - 1
    dp = 0
    for w, v in zip(ws, vs):
        shifted = ((dp + v * rep) << (w * bits)) & valid
        spread = (((dp | guard) - shifted) & guard) >> top
        keep = spread * lane_mask
        dp = (dp & keep) | (shifted ^ (shifted & keep))
    return (dp >> (cap * bits)) & lane_mask


def _val_dp(ws, vs, cap, total_v, bits):
    """Packed value DP.  Returns best value with weight <= cap.

    Lanes hold the least weight reaching each value (INF = cap + 1 for
    unreachable).  A lane never exceeds cap + 1 + twice the total
    weight, so `bits` lanes of that width keep every lane below its
    guard bit.  The low lanes a shift leaves behind read as the item's
    own weight, which can only credit a value below the item's own --
    never above the true optimum -- so no masking is needed there.
    """
    rep = _repunit(total_v + 1, bits)
    guard = rep << (bits - 1)
    inf = cap + 1
    valid = (1 << (bits * (total_v + 1))) - 1
    dp = inf * rep - inf  # lane 0 is 0 (empty set), the rest unreachable
    top = bits - 1
    for w, v in zip(ws, vs):
        shifted = ((dp << (v * bits)) + w * rep) & valid
        spread = (((shifted | guard) - dp) & guard) >> top
        keep = spread * ((1 << bits) - 1)
        dp = (dp & keep) | (shifted ^ (shifted & keep))
    # Lanes whose least weight is <= cap: highest such lane is the answer.
    reached = (((cap * rep) | guard) - dp) & guard
    return (reached.bit_length() - bits) // bits


def _mitm(ws, vs, cap, total_v):
    """Meet in the middle.  Only called when n <= 30.

    Each half's subsets are packed into one int per subset,
    key = weight * (total_v + 1) + value, so sorting the keys sorts by
    weight, then value.  A subset fits when its key is below
    (cap - w + 1) * (total_v + 1), which needs no division.
    """
    big = total_v + 1
    n = len(ws)
    half = n // 2
    left = [0]
    for i in range(half):
        w = ws[i]
        v = vs[i]
        lim = (cap - w + 1) * big
        add = w * big + v
        left += [k + add for k in left if k < lim]
    left.sort()
    pareto = []
    best = -1
    for k in left:
        v = k % big
        if v > best:
            best = v
            pareto.append(k)
    right = [0]
    for i in range(half, n):
        w = ws[i]
        v = vs[i]
        lim = (cap - w + 1) * big
        add = w * big + v
        right += [k + add for k in right if k < lim]
    ans = 0
    for k in right:
        wr = k // big
        got = k - wr * big + pareto[bisect_right(pareto, (cap - wr + 1) * big - 1) - 1] % big
        if got > ans:
            ans = got
    return ans


def _solve(ws, vs, cap, total_v, sum_w, cache):
    n = len(ws)
    cap_bits = (cap + 1) * (total_v.bit_length() + 1)
    val_bits = (total_v + 1) * ((cap + 2 * sum_w + 1).bit_length() + 1)
    # A packed DP whose lanes need more than ~2.5 MB is never the cheap
    # route: treat its cost as infinite so it is never built.
    cap_cost = n * cap_bits // 3 if cap_bits <= 20000000 else None
    val_cost = n * val_bits // 3 if val_bits <= 20000000 else None
    costs = [c for c in (cap_cost, val_cost) if c is not None]
    if n <= 30 and (not costs or
                    (1 << (n // 2 + 1)) * 600 < min(costs)):
        return _mitm(ws, vs, cap, total_v)
    if cap_cost is not None and (val_cost is None or cap_cost <= val_cost):
        return _cap_dp(ws, vs, cap, total_v, cache)
    return _val_dp(ws, vs, cap, total_v,
                   (cap + 2 * sum_w + 1).bit_length() + 1)


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    names = os.listdir(in_dir)
    name = names[0]
    with open(in_dir + '/' + name, 'rb') as fh:
        nums = list(map(int, fh.read().split()))
    cases = nums[0]
    pos = 1
    out_lines = []
    cache = {}
    for _ in range(cases):
        n_in = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        ws = []
        vs = []
        add_w = ws.append
        add_v = vs.append
        sum_w = 0
        sum_v = 0
        for _ in range(n_in):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if 0 < v and w <= cap:
                add_w(w)
                add_v(v)
                sum_w += w
                sum_v += v
        if not ws or sum_w <= cap:
            out_lines.append(str(sum_v))
        else:
            out_lines.append(str(_solve(ws, vs, cap, sum_v, sum_w, cache)))
    os.makedirs(out_dir, exist_ok=True)
    stem = name[:-3] if name.endswith('.in') else name
    with open(out_dir + '/' + stem + '.out', 'w') as fh:
        fh.write('\n'.join(out_lines))
        fh.write('\n')


if __name__ == '__main__':
    main()
