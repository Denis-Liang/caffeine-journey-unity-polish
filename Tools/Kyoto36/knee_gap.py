"""Closest distance of two separated triangle surfaces, for a supported palm."""

import numpy as np


def inner(a, b):
    return np.einsum("ij,ij->i", a, b)


def face_distance_squared(p, face):
    # Vertex to face interior. Edge/vertex features are covered separately.
    a = face[:, 0]
    u = face[:, 1] - a
    v = face[:, 2] - a
    n = np.cross(u, v)
    nn = inner(n, n)
    safe = np.maximum(nn, 1e-30)
    d = p - a
    x = inner(np.cross(d, v), n) / safe
    y = inner(np.cross(u, d), n) / safe
    inside = (nn > 1e-24) & (x >= 0) & (y >= 0) & (x + y <= 1)
    return np.where(inside, inner(d, n) ** 2 / safe, np.inf)


def nearest_on_edge_squared(q, edge, ee):
    t = np.clip(inner(q, edge) / np.maximum(ee, 1e-25), 0, 1)
    miss = q - t[:, None] * edge
    return inner(miss, miss)


def edge_distance_squared(a, b, c, d):
    u = b - a
    v = d - c
    off = a - c
    uu = inner(u, u)
    vv = inner(v, v)
    uv = inner(u, v)
    ur = inner(u, off)
    vr = inner(v, off)
    det = np.maximum(uu * vv - uv * uv, 0)
    den = np.maximum(det, 1e-30)
    s = (uv * vr - vv * ur) / den
    t = (uu * vr - uv * ur) / den
    interior = (det > 1e-18 * uu * vv) & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    miss = off + s[:, None] * u - t[:, None] * v
    return np.minimum.reduce(
        [
            np.where(interior, inner(miss, miss), np.inf),
            nearest_on_edge_squared(off, v, vv),
            nearest_on_edge_squared(b - c, v, vv),
            nearest_on_edge_squared(-off, u, uu),
            nearest_on_edge_squared(d - a, u, uu),
        ]
    )


def separation(hand, hand_triangles, garment, point_distances):
    # Hand-vertex to any garment face already supplies an upper bound.
    # A triangle cannot reach closer than its closest corner minus its diameter.
    upper = min(point_distances)
    if upper < 1e-9:
        return 0.0
    h = hand[hand_triangles].astype(np.float64)
    edges = h - np.roll(h, 1, axis=1)
    diameter = np.sqrt(np.max(np.einsum("ijk,ijk->ij", edges, edges), axis=1))
    h = h[
        np.min(np.asarray(point_distances)[hand_triangles], axis=1)
        <= upper + diameter + 1e-7
    ]
    cloth = garment.vertices[garment.tri].astype(np.float64)
    bound = upper + 1e-7
    lo, hi = cloth.min(axis=1), cloth.max(axis=1)
    mask = np.all(
        (hi >= h.min(axis=(0, 1)) - bound) & (lo <= h.max(axis=(0, 1)) + bound), axis=1
    )
    cloth, lo, hi = cloth[mask], lo[mask], hi[mask]
    best = upper**2
    for i in range(0, len(h), 64):
        f = h[i : i + 64]
        take_a, take_b = np.nonzero(
            np.all(
                (hi[None, :, :] >= f.min(axis=1)[:, None, :] - bound)
                & (lo[None, :, :] <= f.max(axis=1)[:, None, :] + bound),
                axis=2,
            )
        )
        if not len(take_a):
            continue
        a, b = f[take_a], cloth[take_b]
        for k in range(3):
            best = min(best, face_distance_squared(b[:, k], a).min())
            for n in range(3):
                best = min(
                    best,
                    edge_distance_squared(
                        a[:, k], a[:, (k + 1) % 3], b[:, n], b[:, (n + 1) % 3]
                    ).min(),
                )
    return np.sqrt(best)
