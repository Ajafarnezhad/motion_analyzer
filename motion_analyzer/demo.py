"""Deterministic synthetic demo; landmark geometry is illustrated, not inferred."""
from math import cos, pi, sin

from .metrics import report


def make_demo(reference=False):
    n = 180
    duration = 2.8 if reference else 2.9
    items = []
    for i in range(n+1):
        t = i/15
        alpha = min(t/duration, 4)
        f = (1-cos(2*pi*alpha))/2
        depth = 97 if reference else 86 + sin(int(alpha)*2)*7
        angle = 166-depth*f
        knee = (.57+.065*f,.64+.018*f)
        ankle = (.53,.87)
        shin = __import__('math').atan2(ankle[1]-knee[1],ankle[0]-knee[0])
        phi = shin+angle*pi/180
        hip = (knee[0]+.24*cos(phi),knee[1]+.24*sin(phi))
        shoulder = (hip[0]+.17*f,hip[1]-.23)
        skel = [None]*33
        skel[0] = [shoulder[0]+.018,shoulder[1]-.093]
        for shift in (0,1):
            dx,dy = (-.062,.029) if shift else (0,0)
            chain = {11:shoulder,13:(shoulder[0]+.108,shoulder[1]+.028),
                     15:(shoulder[0]+.205,shoulder[1]+.02),23:hip,25:knee,
                     27:ankle,31:(ankle[0]+.088,ankle[1]+.015)}
            for index,(x,y) in chain.items():
                skel[index+shift] = [round(x+dx,3),round(y+dy,3)]
        items.append((t,angle,skel))
    results = report('squat','left',items,'synthetic')
    return dict(results, name='Reference · Squat' if reference else 'Squat mechanics',
                id='demo-reference' if reference else 'demo', reference_id=None)
