"""Pose geometry, robust time series, repetition segmentation and alignment."""
from math import acos, degrees, isfinite, sqrt
from statistics import median

PROFILES = {
    'squat': ('Squat', 'Knee', (23, 25, 27), (24, 26, 28), 35, 63),
    'curl': ('Biceps curl', 'Elbow', (11, 13, 15), (12, 14, 16), 35, 70),
    'pushup': ('Push-up', 'Elbow', (11, 13, 15), (12, 14, 16), 30, 54),
}


def joint_angle(a, b, c):
    u = [x-y for x, y in zip(a, b)]
    v = [x-y for x, y in zip(c, b)]
    scale = sqrt(sum(x*x for x in u)*sum(x*x for x in v))
    if scale < 1e-9 or not isfinite(scale):
        return None
    return degrees(acos(max(-1, min(1, sum(x*y for x,y in zip(u,v))/scale))))


def smooth(values):
    """Local median; never turn a missing observation into an angle."""
    return [None if x is None else round(median(
        v for v in values[max(0,i-2):i+3] if v is not None), 1)
        for i, x in enumerate(values)]


def repetitions(t, flex, low, high):
    """Require shallow → deep → shallow, around one valid local segment."""
    start = peak = None
    armed = False
    result = []
    for i, x in enumerate(flex):
        if x is None or (i and t[i]-t[i-1] > .25):
            start = peak = None
            armed = False
            continue
        if x <= low:
            if peak is not None and .45 <= t[i]-t[start] <= 10:
                result.append({'start': start, 'peak': peak, 'end': i,
                               'seconds': round(t[i]-t[start], 2), 'depth': flex[peak]})
            armed = True
            start = peak = None
        elif armed:
            if start is None:
                start = max(0, i-1)
            if t[i]-t[start] > 10:
                armed = False
                start = peak = None
            elif x >= high and (peak is None or x > flex[peak]):
                peak = i
    return result


def phase(values, n=40):
    indices = [i*(len(values)-1)/(n-1) for i in range(n)]
    return [values[int(i)]*(1-i%1)+values[min(int(i)+1,len(values)-1)]*(i%1)
            for i in indices]


def alignment(a, b, band=6):
    """Banded DTW on equal-length normalized repetitions (absolute degree cost)."""
    costs = {(0, 0): (0., 0)}
    for i, x in enumerate(a, 1):
        for j in range(max(1,i-band), min(len(b),i+band)+1):
            candidates = [costs[k] for k in [(i-1,j-1),(i-1,j),(i,j-1)] if k in costs]
            if candidates:
                cost, steps = min(candidates)
                costs[i,j] = (cost+abs(x-b[j-1]), steps+1)
    cost, steps = costs[len(a),len(b)]
    return cost/steps


def report(profile, side, samples, source='video', *, prefiltered=False):
    _, _, _, _, low, high = PROFILES[profile]
    t = [round(float(s[0]), 3) for s in samples]
    raw = [s[1] for s in samples]
    angles = raw if prefiltered else smooth(raw)
    flex = [None if v is None else round(180-v, 1) for v in angles]
    reps = repetitions(t, flex, low, high)
    valid = [v for v in angles if v is not None]
    coverage = round(len(valid)/max(1,len(samples))*100)
    bounds = sorted(valid)
    span = round(bounds[int(.95*(len(bounds)-1))]-bounds[int(.05*(len(bounds)-1))],1) if valid else None
    return {'schema': 1, 'source': source, 'profile': profile, 'side': side,
            'seconds': t[-1] if t else 0, 'coverage': coverage, 'range': span,
            'tempo': round(median(r['seconds'] for r in reps),2) if reps else None,
            'reps': reps, 'samples': [[x,y,s[2]] for x,y,s in zip(t, angles, samples)],
            'warnings': (["Low landmark coverage. Reframe the subject and avoid occlusion."] if coverage < 75 else [])
            + (["No complete repetition crossed both profile thresholds."] if not reps else [])}


def compare(run, reference):
    fields = ('profile','side','source')
    if (any(run[k] != reference[k] for k in fields)
        or min(run['coverage'], reference['coverage']) < 75
        or not run['reps'] or not reference['reps']):
        return None
    def curves(r):
        return [phase([x[1] for x in r['samples'][p['start']:p['end']+1]]) for p in r['reps']]
    candidate, baseline = curves(run), curves(reference)
    center = [median(column) for column in zip(*baseline)]
    return {'deviation': round(median(alignment(x,center) for x in candidate),1),
            'reference_reps': len(baseline), 'reference_name': reference['name']}
