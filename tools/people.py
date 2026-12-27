"""The people on the pages: five line drawings, art/*.svg, made from tools/people.json.

    python3 tools/people.py            # writes art/*.svg again (needs numpy and scipy)

people.json says for each drawing how big it is and what lies on what, from the back to the front. Two units are one
pixel on a phone, x runs to the right and y down:
    ["shape", colour, [[x, y], ...], flat]          a closed soft shape: the pale one behind the people, the paper under them;
                                                    with flat = true the last point goes straight to the first: it stands on the ground
    ["sun", colour, x, y, r, ground]                a disc, cut off at the ground (null: whole)
    ["line", colour, width, a, b, run, thin, [[x, y], ...]]
                                                    a stroke through these points. a, b: 1 = this end runs out thin over the
                                                    length `run`, down to `thin` of the width; 0 = it meets another line
A stroke is written as a filled shape, so that it can swell and run out like one made with a brush.
The page lets them move a little and names the strokes by their number here, from 0 (`RIG` in index.html).
`step` is no drawing of its own but what the woman of `way` needs to walk (`WALK` in index.html): one leg (paper, line), which is bent for
both, the paper of her body without legs and arm, and the paper of the arm. Whoever changes `way` has to change these with it.
"""
import json, os
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); TOL = .2

def curve(P, closed=False):  # one smooth curve through the points, as cubic pieces [n, 4, 2]
    P = np.array(P, float); P = np.vstack([P, P[:1]]) if closed else P
    if len(P) == 2: d = (P[1] - P[0]) / 3; return np.array([[P[0], P[0] + d, P[0] + 2 * d, P[1]]])
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T) ** .5)]; c = CubicSpline(u, P, bc_type='periodic' if closed else 'natural')
    D, h = c(u, 1), np.diff(u)[:, None]; return np.stack([P[:-1], P[:-1] + h / 3 * D[:-1], P[1:] - h / 3 * D[1:], P[1:]], 1)

def points(B, n=40):  # points along it
    t = np.linspace(0, 1, n, endpoint=False)[None, :, None]; b = B[:, None]
    return np.vstack([((1 - t) ** 3 * b[:, :, 0] + 3 * (1 - t) ** 2 * t * b[:, :, 1] + 3 * (1 - t) * t ** 2 * b[:, :, 2] + t ** 3 * b[:, :, 3]).reshape(-1, 2), B[-1:, 3]])

def evenly(B, step):  # evenly spaced points, and the way walked
    p = points(B); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; k = np.r_[True, np.diff(s) > 1e-9]; p, s = p[k], s[k]
    t = np.linspace(0, s[-1], max(8, int(s[-1] / step))); return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], t

def fewest(q, tol=TOL):  # as few of the points as the curve needs to stay where it is
    n, keep = len(q), {0, len(q) - 1}
    while True:
        i = np.array(sorted(keep)); d = cKDTree(points(curve(q[i]), 24)).query(q)[0]
        if d.max() < tol or len(i) >= n: return q[i]
        seg = np.searchsorted(i, np.arange(n), side='right') - 1; new = set()
        for k in range(len(i) - 1):
            if i[k + 1] - i[k] > 1 and d[seg == k].max() >= tol: j = int(np.argmax(np.where(seg == k, d, -1))); new.add(j if j not in keep else (i[k] + i[k + 1]) // 2)
        if not new - keep: return q[i]
        keep |= new

def brush(P, w, a, b, run, thin):  # the two sides of a stroke
    p, s = evenly(curve(P), 1.2); L = s[-1]; r = min(run, L * .48); ease = lambda t: (lambda x: x * x * (3 - 2 * x))(np.clip(t, 0, 1)); f = np.ones(len(s))
    if a: f *= thin + (1 - thin) * ease(s / (r * a))
    if b: f *= thin + (1 - thin) * ease((L - s) / (r * b))
    g = np.gradient(gaussian_filter1d(p, 1.2, axis=0, mode='nearest'), axis=0); g /= np.maximum(np.hypot(*g.T), 1e-9)[:, None]; h = np.c_[-g[:, 1], g[:, 0]] * (w * f / 2)[:, None]
    return curve(fewest(p + h)), curve(fewest((p - h)[::-1]))

def num(v):  # .5 and -.5 instead of 0.5 and -0.5
    s = f'{v:.1f}'.rstrip('0').rstrip('.'); s = '0' if s in ('-0', '') else s; return s.replace('0.', '.', 1) if s.startswith(('0.', '-0.')) else s

def data(*curves):  # path data in relative steps; rounding errors do not add up
    o, at = '', None
    for B in curves:
        go = np.round(B[0][0], 1)
        o += 'M' + num(go[0]) + ' ' + num(go[1]) if at is None else 'l' + pack(go - at); at = go; o += 'c'; first = True
        for q in B:
            e = np.round(q[1:], 1); s = pack((e - at).ravel()); o += s if first or s[0] == '-' else ' ' + s; at, first = e[2], False
    return o + 'z'

def pack(v):
    o = ''
    for x in np.ravel(v): s = num(x); o += s if not o or s[0] == '-' or (s[0] == '.' and '.' in o.replace('-', ' ').split(' ')[-1]) else ' ' + s
    return o

def svg(d):
    o = ''
    for kind, c, *r in d['items']:
        if kind == 'shape': o += f'<path fill="{c}" d="{data(curve(r[0], len(r) < 2 or not r[1]))}"/>'
        elif kind == 'sun':
            x, y, R, low = r
            if low is None or low >= y + R: o += f'<circle fill="{c}" cx="{x:g}" cy="{y:g}" r="{R:g}"/>'
            else: k = (R * R - (low - y) ** 2) ** .5; o += f'<path fill="{c}" d="M{x - k:.1f} {low:g}a{R:g} {R:g} 0 {int(low > y)} 1 {2 * k:.1f} 0z"/>'
        else: w, a, b, run, thin, P = r; o += f'<path fill="{c}" d="{data(*brush(P, w, a, b, run, thin))}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {d["w"]} {d["h"]}">{o}</svg>\n'

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, '../art'), exist_ok=True)
    for name, d in json.load(open(os.path.join(HERE, 'people.json'), encoding='utf-8')).items():
        s = svg(d); open(os.path.join(HERE, '../art', name + '.svg'), 'w', encoding='utf-8').write(s); print(f'art/{name}.svg  {len(s) / 1024:.1f} KB')
