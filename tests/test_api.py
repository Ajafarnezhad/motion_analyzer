import time

import pytest

from motion_analyzer.app import create_app
from motion_analyzer.demo import make_demo


H = {'X-Motion-Workspace':'1'}


@pytest.fixture
def client(tmp_path):
    library = tmp_path/'uploads'
    library.mkdir()
    (library/'exercise.mp4').touch()
    (library/'legacy.json').touch()
    return create_app(tmp_path/'private',library).test_client()


def test_ui_and_demo(client):
    page = client.get('/')
    assert page.status_code == 200 and b'Live camera' in page.data
    assert "frame-ancestors 'none'" in page.headers['Content-Security-Policy']
    assert client.get('/api/reports/demo').json['comparison']['deviation'] > 0
    r = client.get('/api/reports/demo/export/csv')
    assert r.data.splitlines()[0] == b'seconds,joint_angle_degrees,valid'
    assert 'attachment' in r.headers['Content-Disposition']


def test_local_guards(client):
    assert client.get('/',headers={'Host':'remote.example'}).status_code == 400
    assert client.post('/api/live',data={}).status_code == 403
    assert client.post('/api/live',headers=H,data={'profile':'squat','side':'left'}).status_code == 422
    assert client.delete('/api/reports/demo',headers=H).status_code == 404


def test_library_and_exports(client):
    assert client.get('/api/state').json['library'] == ['exercise.mp4']
    ws = client.application.extensions['motion']
    key = 'a'*32
    ws.save(key,make_demo(),'Saved test',None)
    assert client.get('/api/state').json['reports'][0]['name'] == 'Saved test'
    assert client.get(f'/api/reports/{key}/export/json').json['name'] == 'Saved test'
    assert client.delete(f'/api/reports/{key}',headers=H).status_code == 204
    assert client.get(f'/api/reports/{key}').status_code == 404


def test_clip_worker_removes_copy(client,monkeypatch):
    ws = client.application.extensions['motion']
    ws.model.touch()
    def synthetic(path,model,profile,side,progress):
        assert path.is_file()
        progress(50)
        return make_demo()
    monkeypatch.setattr('motion_analyzer.workspace.analyze',synthetic)
    r = client.post('/api/clips',headers=H,data={'library':'exercise.mp4','profile':'squat','side':'left'})
    assert r.status_code == 202
    for _ in range(60):
        job = client.get('/api/jobs/'+r.json['id']).json
        if job['status']=='done' and not list(ws.temp.iterdir()):
            break
        time.sleep(.02)
    assert job['status'] == 'done' and not list(ws.temp.iterdir())
