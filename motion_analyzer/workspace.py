"""Single-process workspace and bounded camera/clip execution."""
import json
import logging
import re
import shutil
import threading
import time
import uuid
from collections import deque
from pathlib import Path
from statistics import median

from .demo import make_demo
from .metrics import PROFILES, compare, report
from .video import InputError, analyze

log = logging.getLogger(__name__)
ID = re.compile(r'[0-9a-f]{32}')
VIDEO_TYPES = {'.mp4','.mov','.webm','.mkv','.avi','.m4v'}


class Busy(InputError):
    pass


class Workspace:
    def __init__(self, root, model, uploads):
        self.root, self.model, self.uploads = root, model, uploads
        self.results = root/'reports'
        self.temp = root/'processing'
        self.results.mkdir(parents=True, exist_ok=True)
        self.temp.mkdir(exist_ok=True)
        for item in self.temp.glob('*.input'):
            if ID.fullmatch(item.stem):
                item.unlink(missing_ok=True)
        self.lock = threading.RLock()
        self.job = self.live = None
        self.demo = make_demo()
        self.ref = make_demo(True)
        self.demo['comparison'] = compare(self.demo,self.ref)

    def get(self, key):
        if key in ('demo','demo-reference'):
            return self.demo if key == 'demo' else self.ref
        if not ID.fullmatch(key or ''):
            return None
        try:
            return json.loads((self.results/f'{key}.json').read_text(encoding='utf-8'))
        except FileNotFoundError:
            return None

    def save(self, key, data, name, reference):
        data.update(id=key,name=name,created=time.time(),reference_id=reference)
        ref = self.get(reference) if reference else None
        data['comparison'] = compare(data,ref) if ref else None
        if reference and not data['comparison']:
            data['warnings'].append('Reference comparison unavailable: use the same profile and side and capture complete repetitions with sufficient coverage.')
        path = self.results/f'{key}.json'
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf-8')
        temp.replace(path)
        return data

    def recent(self):
        return sorted(self.results.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:40]

    def library(self):
        if not self.uploads.is_dir():
            return []
        return sorted(p.name for p in self.uploads.iterdir()
                      if p.is_file() and not p.is_symlink() and p.suffix.lower() in VIDEO_TYPES)[:60]

    def idle(self):
        if self.live and time.monotonic()-self.live['last'] > 20:
            self.live['tracker'].close()
            self.live = None
        if self.live or (self.job and self.job['status'] == 'running'):
            raise Busy('Another camera or video session is active.')
        if not self.model.is_file():
            raise InputError('Pose model not installed. Run motion-analyzer model first.')

    def clip(self, file, library, name, profile, side, reference):
        with self.lock:
            self.idle()
            key = uuid.uuid4().hex
            path = self.temp/f'{key}.input'
            try:
                with path.open('xb') as output:
                    if library:
                        if library not in self.library():
                            raise InputError('That file is not in the local uploads library.')
                        with (self.uploads/library).open('rb') as input_file:
                            if (self.uploads/library).stat().st_size > 96*1024**2:
                                raise InputError('Library file exceeds 96 MiB.')
                            shutil.copyfileobj(input_file,output)
                    else:
                        file.save(output)
            except Exception:
                path.unlink(missing_ok=True)
                raise
            self.job = {'id':key,'status':'running','progress':None}
            def run():
                try:
                    def progress(value):
                        with self.lock:
                            self.job['progress'] = value
                    data = analyze(path,self.model,profile,side,progress)
                    with self.lock:
                        self.save(key,data,name,reference)
                        self.job.update(status='done',progress=100)
                except InputError as error:
                    with self.lock:
                        self.job.update(status='error',message=str(error))
                except Exception:
                    log.exception('Clip analysis failed')
                    with self.lock:
                        self.job.update(status='error',message='Analysis failed. Check the model and use a supported clip.')
                finally:
                    path.unlink(missing_ok=True)
            threading.Thread(target=run,daemon=True).start()
            return key

    def start_live(self, name, profile, side, reference):
        from .pose import Tracker
        with self.lock:
            self.idle()
            key = uuid.uuid4().hex
            try:
                tracker = Tracker(self.model)
            except (ImportError, OSError, RuntimeError, ValueError) as error:
                log.exception('Cannot initialize camera inference')
                raise InputError('Cannot load the pose runtime. Install the pose dependencies and check the model file.') from error
            self.live = {'id':key,'tracker':tracker,'last':time.monotonic(),
                         'start':time.monotonic(),'ms':-1,'name':name,'profile':profile,'side':side,
                         'reference':reference,'samples':[],'stable':None,'armed':False,'window':deque(maxlen=3)}
            timer = threading.Timer(21,self.expire,args=(key,))
            timer.daemon = True
            timer.start()
            return key

    def expire(self, key):
        with self.lock:
            session = self.live
            if not session or session['id'] != key:
                return
            remaining = 21-(time.monotonic()-session['last'])
            if remaining > 0:
                timer = threading.Timer(remaining,self.expire,args=(key,))
                timer.daemon = True
                timer.start()
            else:
                session['tracker'].close()
                self.live = None

    def frame(self, key, frame_bytes):
        with self.lock:
            s = self.live
            if not s or s['id'] != key:
                raise InputError('Camera session has expired. Start the camera again.')
            now = time.monotonic()
            ms = int((now-s['start'])*1000)
            if ms > 90_000:
                return {'state':'limit','seconds':90}
            if ms-s['ms'] < 55 and s['ms'] >= 0:
                return {'state':'skip'}
            if not (0 < len(frame_bytes) <= 350_000) or not frame_bytes.startswith(b'\xff\xd8'):
                raise InputError('Invalid camera frame.')
            import cv2
            import numpy as np
            frame = cv2.imdecode(np.frombuffer(frame_bytes,np.uint8),cv2.IMREAD_COLOR)
            if frame is None or max(frame.shape[:2]) > 800:
                raise InputError('Unreadable camera frame.')
            if s['ms'] >= 0 and ms-s['ms'] > 250:
                s['stable'], s['armed'] = None, False
                s['window'].clear()
            s['last'], s['ms'] = now, ms
            angle, points, state = s['tracker'].take(frame,ms,s['profile'],s['side'])
            if state == 'ready':
                s['window'].append(angle)
                angle = round(median(s['window']),1)
                if not s['armed']:
                    low = PROFILES[s['profile']][4]
                    if 180-angle <= low:
                        if s['stable'] is None:
                            s['stable'] = ms
                        s['armed'] = ms-s['stable'] >= 550
                        if not s['armed']:
                            angle, state = None, 'hold'
                    else:
                        s['stable'] = None
                        angle, state = None, 'neutral'
            else:
                s['stable'], s['armed'] = None, False
                s['window'].clear()
            s['samples'].append((ms/1000,angle,points))
            s['aspect'] = frame.shape[1] / frame.shape[0]
            data = report(s['profile'],s['side'],s['samples'], prefiltered=True)
            return {'state':state,'seconds':ms/1000,'angle':angle,'points':points,
                    'coverage':data['coverage'],'count':len(data['reps'])}

    def end_live(self, key, keep):
        with self.lock:
            s = self.live
            if not s or s['id'] != key:
                raise InputError('Camera session is not active.')
            self.live = None
            s['tracker'].close()
            if keep:
                if len(s['samples']) < 5:
                    raise InputError('Capture at least a few seconds before saving.')
                data = report(s['profile'],s['side'],s['samples'], prefiltered=True)
                data.update(aspect=s['aspect'], capture_mode='camera')
                return self.save(key,data,s['name'],s['reference'])
            return None
