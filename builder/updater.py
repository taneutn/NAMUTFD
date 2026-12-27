# -*- coding: utf-8 -*-
"""빌드 메이커 자동 업데이트. 켤 때 깃허브(Pages)의 update.json 을 보고 바뀐 파일만 받는다.
받은 파일은 sha256 이 맞을 때만 쓰고, 새 코드가 켜지지 않으면 다음에는 그 전 버전으로 켠다."""
import hashlib, json, os, re, shutil, time, urllib.request
from pathlib import Path

URL = os.environ.get('TFD_UPDATE_URL', 'https://taneutn.github.io/NAMUTFD/builder/')
SHELL = 1  # exe(껍데기) 세대. update.json 의 needs 가 이보다 크면 exe 를 새로 받아야 한다
ROOT = Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'TFDBuildMaker' / 'code'
sha = lambda b: hashlib.sha256(b).hexdigest()
num = lambda v: tuple(int(x) for x in re.findall(r'\d+', str(v)))


def info(d):
    return json.loads((Path(d) / 'update.json').read_text(encoding='utf-8'))


def whole(d):
    """파일이 모두 있고 내용이 맞는지"""
    try:
        return all(sha((Path(d) / f).read_bytes()) == h for f, h in info(d)['files'].items())
    except (OSError, ValueError, KeyError):
        return False


def broken(d):
    m = Path(d) / 'starting'
    try:
        return (Path(d) / 'failed').exists() or time.time() - m.stat().st_mtime > 90
    except OSError:
        return False


def best(bundled):
    """쓸 수 있는 가장 높은 버전의 폴더"""
    ok = [Path(bundled)] + [d for d in ROOT.glob('v*') if not broken(d) and whole(d)]
    return max(ok, key=lambda d: num(info(d)['version']))


def get(path, timeout):
    req = urllib.request.Request(URL + path, headers={'User-Agent': 'TFDBuildMaker', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch(cur, timeout=5):
    """새 버전이 있으면 받아서 폴더를 돌려준다. 없으면 None. exe 가 낡았으면 'exe'"""
    raw = get(f'update.json?t={int(time.time())}', timeout)
    new = json.loads(raw)
    if num(new['version']) <= num(info(cur)['version']):
        return None
    if new.get('needs', 1) > SHELL:
        return 'exe'
    dst = ROOT / ('v' + '.'.join(map(str, num(new['version']))))
    if whole(dst) and info(dst) == new:
        return None if broken(dst) else dst
    tmp = ROOT / ('.new-%d' % os.getpid())
    shutil.rmtree(tmp, ignore_errors=True)
    for f, h in new['files'].items():
        if f.startswith(('/', '\\')) or '..' in f or ':' in f:
            raise ValueError('잘못된 파일 이름')
        p = tmp / f
        p.parent.mkdir(parents=True, exist_ok=True)
        old = Path(cur) / f
        b = old.read_bytes() if old.is_file() else b''
        if sha(b) != h:  # 바뀐 파일만 받는다
            b = get(f'{f}?v={h[:12]}', 60)
            if sha(b) != h:
                raise ValueError(f'{f} 내용이 맞지 않습니다')
        p.write_bytes(b)
    (tmp / 'update.json').write_bytes(raw)
    shutil.rmtree(dst, ignore_errors=True)
    tmp.rename(dst)
    for d in ROOT.glob('v*'):  # 바로 전 버전까지만 남긴다
        if d != dst and d != Path(cur) and num(d.name) < num(new['version']):
            shutil.rmtree(d, ignore_errors=True)
    return dst
