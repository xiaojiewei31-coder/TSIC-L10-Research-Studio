"""Frozen OC129 old-inventory exit decomposition from the accepted five-day NPZ cache."""
import numpy as np
import cached_screen as base

CANDIDATES = ('OC159', 'OC160', 'OC161')
REFERENCES = ('OC129', 'OC113', 'OC67', 'OC132')
NAMES = CANDIDATES + REFERENCES
GROUPS = {'OC159': ('OC159', 'OC129', 'OC113', 'OC67'),
          'OC160': ('OC160', 'OC129', 'OC132', 'OC67'),
          'OC161': ('OC161', 'OC159', 'OC129', 'OC113')}


def _rolling_execution(num, den, session, valid):
    n = len(session)
    out = np.full(n, np.nan)
    starts = np.flatnonzero(np.r_[True, session[1:] != session[:-1]])
    for lo, hi in zip(starts, np.r_[starts[1:], n]):
        if hi - lo <= 10:
            continue
        # First valid 10-transition window ends at local index 10: targets 1..10.
        left, right = lo + 1, hi
        ns = num[:, left:right]
        ds = den[:, left:right]
        ncs = np.cumsum(ns, axis=1, dtype=float)
        dcs = np.cumsum(ds, axis=1, dtype=float)
        if ns.shape[1] < 10:
            continue
        nsum = ncs[:, 9:] - np.concatenate((np.zeros((2, 1)), ncs[:, :-10]), axis=1)
        dsum = dcs[:, 9:] - np.concatenate((np.zeros((2, 1)), dcs[:, :-10]), axis=1)
        sides = np.divide(nsum, dsum, out=np.zeros_like(nsum), where=dsum > 0)
        values = sides[0] - sides[1]
        bad = np.cumsum((~valid[lo:hi]).astype(np.int64))
        # k=10 checks base frames 0..10, then 1..11, etc.
        bad_window = bad[10:] - np.r_[0, bad[:-11]]
        values[(dsum[0] <= 0) & (dsum[1] <= 0)] = np.nan
        values[bad_window > 0] = np.nan
        out[lo + 10:hi] = values
    return out


def project(d):
    n = len(d['label'])
    target = np.asarray(d['ep_interval'], dtype=np.int64)
    side = np.asarray(d['ep_active_side'], dtype=np.int64)
    q, x, c, r, g = (np.asarray(d[k], dtype=float) for k in
                      ('ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost', 'ep_weight'))
    assert all(len(a) == len(target) for a in (side, q, x, c, r, g))
    if (np.any(q <= 0) or np.any(x < 0) or np.any(c < 0) or np.any(r < 0) or
            np.any(g <= 0) or np.any((target < 0) | (target >= n)) or
            np.any((side != 0) & (side != 1))):
        raise ValueError('EPISODE_DOMAIN')
    total_exit = x + c
    depleted = np.minimum(total_exit, q)
    dx = np.divide(depleted * x, total_exit, out=np.zeros_like(x), where=total_exit > 0)
    dc = depleted - dx
    if not np.allclose(dx + dc, depleted, atol=1e-8, rtol=1e-12):
        raise ValueError('DEPLETION_SPLIT')
    den = np.asarray(d['side_weight'], dtype=float)
    if den.shape != (2, n) or np.any(den < 0):
        raise ValueError('SIDE_WEIGHT_DOMAIN')
    numx = base.bins(target, side, g * dx / (q + r), n)
    numc = base.bins(target, side, g * dc / (q + r), n)
    oc159 = base.sides_to_factor(numx, den)
    oc160 = base.sides_to_factor(numc, den)
    oc129 = base.sides_to_factor(numx + numc, den)
    session = np.asarray(d['session'], dtype=np.int64)
    valid = np.asarray(d['book_valid'], dtype=bool)
    if len(session) != n or len(valid) != n:
        raise ValueError('SESSION_DOMAIN')
    oc161 = _rolling_execution(numx, den, session, valid)
    h = g * depleted / q
    old_cancel_share = np.divide(c, total_exit, out=np.zeros_like(c), where=total_exit > 0)
    keep = total_exit > 0
    oc132 = base.sides_to_factor(base.bins(target, side, np.where(keep, h * old_cancel_share, 0), n),
                                  base.bins(target, side, np.where(keep, h, 0), n))
    old = np.asarray(d['values'], dtype=float)
    out = np.column_stack((oc159, oc160, oc161, oc129, old[:, 0], old[:, 2], oc132))
    out[~valid] = np.nan
    mask = np.isfinite(out[:, 0]) & np.isfinite(out[:, 1]) & np.isfinite(out[:, 3])
    if not np.allclose(out[mask, 0] + out[mask, 1], out[mask, 3], atol=1e-12, rtol=1e-12):
        raise ValueError('OC129_DECOMPOSITION_PARITY')
    if np.any(np.isinf(out)) or np.nanmax(np.abs(out[:, :4]), initial=0) > 1 + 1e-10:
        raise ValueError('FACTOR_RANGE')
    return out
