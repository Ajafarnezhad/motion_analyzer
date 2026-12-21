"""Local-only HTTP surface. No account, telemetry or cloud uploads."""
import argparse
import csv
import io
import os
import zipfile
from pathlib import Path
from urllib.request import urlopen

from flask import Flask, Response, abort, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from .metrics import PROFILES
from .video import InputError
from .workspace import VIDEO_TYPES, Busy, Workspace

MODEL_URL = ('https://storage.googleapis.com/mediapipe-models/pose_landmarker/'
             'pose_landmarker_lite/float16/latest/pose_landmarker_lite.task')


def settings():
    return (Path(os.environ.get('MOTION_DATA','.motion')).resolve(),
            Path(os.environ.get('MOTION_UPLOADS','uploads')).resolve())


def create_app(data=None, uploads=None):
    root, library = settings()
    root, library = Path(data or root), Path(uploads or library)
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=97*1024**2, MAX_FORM_PARTS=12,
                      TRUSTED_HOSTS=['localhost','127.0.0.1','[::1]'])
    ws = Workspace(root,root/'pose_landmarker_lite.task',library)
    app.extensions['motion'] = ws

    @app.before_request
    def local_write():
        if request.method in ('POST','DELETE') and request.headers.get('X-Motion-Workspace') != '1':
            abort(403)

    @app.after_request
    def headers(res):
        res.headers['X-Content-Type-Options'] = 'nosniff'
        res.headers['Referrer-Policy'] = 'no-referrer'
        res.headers['Permissions-Policy'] = 'camera=(self), microphone=(), geolocation=()'
        res.headers['Content-Security-Policy'] = ("default-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'; media-src 'self' blob:")
        if request.path.startswith('/api'):
            res.headers['Cache-Control'] = 'no-store'
        return res

    @app.errorhandler(InputError)
    def issue(err):
        return jsonify(message=str(err)), 409 if isinstance(err,Busy) else 422

    @app.errorhandler(HTTPException)
    def http(err):
        return jsonify(message=err.description), err.code

    @app.get('/')
    def index():
        return render_template('index.html',profiles=PROFILES)

    @app.get('/api/state')
    def state():
        items = [ws.get(path.stem) for path in ws.recent()]
        return jsonify(model=ws.model.is_file(),library=ws.library(),reports=[{
            k: r[k] for k in ('id','name','profile','side','coverage','source','created')}
            for r in items if r])

    def config(fields):
        profile, side = fields.get('profile'), fields.get('side')
        if profile not in PROFILES or side not in ('left','right'):
            raise InputError('Select a valid exercise and body side.')
        reference = fields.get('reference') or None
        if reference and not ws.get(reference):
            raise InputError('Reference report not found.')
        return (fields.get('name','').strip()[:70] or PROFILES[profile][0], profile, side, reference)

    @app.post('/api/clips')
    def clips():
        file, library = request.files.get('video'),request.form.get('library')
        if not library and (not file or Path(file.filename or '').suffix.lower() not in VIDEO_TYPES):
            raise InputError('Choose a supported video file.')
        return jsonify(id=ws.clip(file,library,*config(request.form))), 202

    @app.get('/api/jobs/<key>')
    def job(key):
        with ws.lock:
            if ws.job and ws.job['id'] == key:
                return jsonify(dict(ws.job))
            if ws.get(key):
                return jsonify(id=key,status='done',progress=100)
            abort(404)

    @app.post('/api/live')
    def live():
        return jsonify(id=ws.start_live(*config(request.form))), 201

    @app.post('/api/live/<key>/frame')
    def frame(key):
        if not request.content_length or request.content_length > 350_000:
            raise InputError('Camera frame exceeds the size limit.')
        return jsonify(ws.frame(key,request.get_data(cache=False)))

    @app.post('/api/live/<key>/finish')
    def finish(key):
        return jsonify(ws.end_live(key,request.form.get('keep') != '0'))

    @app.get('/api/reports/<key>')
    def get_report(key):
        item = ws.get(key)
        if not item:
            abort(404)
        return jsonify(item)

    @app.delete('/api/reports/<key>')
    def delete_report(key):
        from .workspace import ID
        if not ID.fullmatch(key):
            abort(404)
        with ws.lock:
            (ws.results/f'{key}.json').unlink(missing_ok=True)
        return '',204

    @app.get('/api/reports/<key>/export/<fmt>')
    def export(key,fmt):
        item = ws.get(key)
        if not item or fmt not in ('json','csv'):
            abort(404)
        if fmt == 'json':
            res = jsonify(item)
        else:
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(['seconds','joint_angle_degrees','valid'])
            writer.writerows([t,a,int(a is not None)] for t,a,_ in item['samples'])
            res = Response(buffer.getvalue(),mimetype='text/csv')
        res.headers['Content-Disposition'] = f'attachment; filename="motion-{key}.{fmt}"'
        return res
    return app


def main():
    parser = argparse.ArgumentParser(description='Motion Analyzer · local workspace')
    parser.add_argument('command',nargs='?',choices=['serve','model'],default='serve')
    parser.add_argument('--port',type=int,default=8765)
    options = parser.parse_args()
    if options.command == 'model':
        root, _ = settings()
        root.mkdir(parents=True,exist_ok=True)
        target = root/'pose_landmarker_lite.task'
        temp = target.with_suffix('.download')
        try:
            with urlopen(MODEL_URL,timeout=35) as source, temp.open('wb') as output:
                data = source.read(12_000_001)
                if len(data) > 12_000_000:
                    raise ValueError('Unexpected model size')
                output.write(data)
            with zipfile.ZipFile(temp) as bundle:
                if bundle.testzip() is not None or 'pose_landmarks_detector.tflite' not in bundle.namelist():
                    raise ValueError('Invalid model bundle')
            temp.replace(target)
        except (OSError, ValueError, zipfile.BadZipFile) as error:
            parser.exit(1,f'Model installation failed: {error}\nSee docs/SETUP.md for manual installation.\n')
        finally:
            temp.unlink(missing_ok=True)
        print(f'Model ready: {target}')
    else:
        from waitress import serve
        print(f'Motion Analyzer · http://127.0.0.1:{options.port}', flush=True)
        serve(create_app(),host='127.0.0.1',port=options.port,threads=4,max_request_body_size=97*1024**2)


if __name__ == '__main__':
    main()
