from math import isclose

from motion_analyzer.demo import make_demo
from motion_analyzer.metrics import alignment, compare, joint_angle, repetitions, smooth


def test_angles():
    assert isclose(joint_angle((0, 0, 1), (0, 0, 0), (1, 0, 0)), 90)
    assert isclose(joint_angle((0, 0, -1), (0, 0, 0), (0, 0, 1)), 180)
    assert joint_angle((0, 0, 0), (0, 0, 0), (1, 0, 0)) is None


def test_missing_samples_not_filled():
    assert smooth([178, 177, None, 11, 176])[2] is None


def test_counts_only_complete_with_no_tracking_gaps():
    t = [i/10 for i in range(9)]
    assert len(repetitions(t,[16,32,48,80,93,70,55,30,15],35,60)) == 1
    assert repetitions(t,[16,32,48,None,93,70,55,30,15],35,60) == []
    assert repetitions(t,[76,72,48,70,93,70,55,30,15],35,60) == []
    assert repetitions(t,[16,32,48,80,93,70,55,40,39],35,60) == []
    assert repetitions([a+(1 if i>3 else 0) for i,a in enumerate(t)],
                       [16,32,48,80,93,70,55,30,15],35,60) == []


def test_demo_and_reference():
    d, b = make_demo(), make_demo(True)
    assert d['coverage'] == 100 and len(d['reps']) == 4
    assert compare(d,b)['deviation'] > 0
    assert compare(d,b | {'side':'right'}) is None
    assert compare(d,b | {'source':'video'}) is None
    assert compare(d,b | {'coverage':74}) is None
    assert alignment([80,100,125],[80,100,125]) == 0
