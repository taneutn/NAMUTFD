# -*- coding: utf-8 -*-
"""만든 빌드를 namu tfd 원본(app/)에 넣고, 암호화 배포본을 만들어 사이트에 올린다.
올리는 파일은 deploy/site 의 정해진 다섯 개뿐이다. 열쇠·비밀번호·토큰은 올리지 않는다."""
import base64, contextlib, ctypes, hashlib, io, json, os, re, runpy, shutil, time, urllib.error, urllib.request
import gzip, pathlib, secrets  # noqa: F401  deploy/build.py 가 쓰는 것 (exe 에 함께 넣기 위해)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: F401
from pathlib import Path

REPO, BRANCH = 'taneutn/NAMUTFD', 'main'
API = os.environ.get('TFD_API', 'https://api.github.com')
SITE = os.environ.get('TFD_SITE', 'https://taneutn.github.io/NAMUTFD')
FILES = ('index.html', 'payload.bin', 'version.json', 'icon.png', '.nojekyll')


class UploadError(Exception):
    pass


# ---------------------------------------------------------------- 토큰: 이 Windows 계정만 풀 수 있게 잠가 둔다
def _dpapi(data, lock):
    class Blob(ctypes.Structure):
        _fields_ = [('n', ctypes.c_uint32), ('p', ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    a, b = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    fn = ctypes.windll.crypt32.CryptProtectData if lock else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(a), None, None, None, None, 1, ctypes.byref(b)):
        raise UploadError('토큰을 저장하거나 읽지 못했습니다. 토큰을 다시 넣어 주세요.')
    try:
        return ctypes.string_at(b.p, b.n)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(b.p, ctypes.c_void_p))


def _box():
    return Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'TFDBuildMaker' / 'github.bin'


def save_token(t):
    if os.name != 'nt':
        raise UploadError('토큰 저장은 Windows에서만 됩니다.')
    _box().parent.mkdir(parents=True, exist_ok=True)
    _box().write_bytes(_dpapi(t.strip().encode(), True))


def verify_token(text):
    """붙여넣은 글에서 토큰만 골라내고 GitHub에 물어본 뒤, 맞을 때만 돌려준다. 토큰 자체는 화면이나 기록에 남기지 않는다"""
    raw = re.sub(r'[\s\u200b-\u200f\u2060\ufeff]', '', text)
    m = re.search(TOKEN, raw)
    if not m:
        raise UploadError(f'붙여넣은 글자({len(raw)}자)가 GitHub 토큰이 아닙니다. 토큰은 github_pat_ 로 시작합니다. 토큰 이름이나 다른 글자를 복사했는지 확인해 주세요.')
    t = m[0]
    try:
        call('GET', '', t, timeout=30)
    except UploadError as e:
        if '토큰이 틀리거나' not in str(e):
            raise
        n = len(t)  # 판정은 GitHub 가 하고, 길이는 원인을 짐작하는 데만 쓴다
        why = ('복사하다 잘린 것 같습니다. GitHub의 복사 버튼으로 다시 복사해 주세요.' if t.startswith('github_pat_') and n < 93 else
               '두 번 붙여넣었거나 다른 글자가 섞인 것 같습니다. 칸을 비우고 한 번만 붙여넣어 주세요.' if n > 93 else
               '모양은 맞으니 삭제됐거나, 다시 생성(Regenerate)하기 전의 토큰이거나, 기한이 지난 토큰입니다. 새로 생성한 직후의 토큰을 넣어 주세요.')
        raise UploadError(f'GitHub가 이 토큰을 거절했습니다 ({n}자). {why}') from None
    return t


TOKEN = r'github_pat_[A-Za-z0-9_]+|gh[a-z]_[A-Za-z0-9]+'


def load_token():
    if os.name != 'nt':
        t = os.environ.get('TFD_TEST_TOKEN', '')
    else:
        t = _dpapi(_box().read_bytes(), False).decode('utf-8', 'replace') if _box().is_file() else ''
    return t if re.fullmatch(TOKEN, t) else ''  # 예전에 잘못 저장된 글자는 없는 것으로 친다


# ---------------------------------------------------------------- GitHub
def call(method, path, token, body=None, timeout=300):
    req = urllib.request.Request(f'{API}/repos/{REPO}{path}', method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                                          'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'TFDBuildMaker', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        why = {401: '토큰이 틀리거나 기한이 지났습니다. 새 토큰을 넣어 주세요.', 403: '토큰에 쓰기 권한이 없습니다. NAMUTFD 저장소의 Contents를 Read and write로 해 주세요.',
               404: '저장소를 찾지 못했습니다. 토큰을 만들 때 NAMUTFD 저장소를 골랐는지 확인해 주세요.',
               409: '그 사이 사이트가 바뀌었습니다. 다시 눌러 주세요.', 422: '그 사이 사이트가 바뀌었습니다. 다시 눌러 주세요.'}.get(e.code)
        raise UploadError(why or f'GitHub 오류 {e.code}') from None
    except urllib.error.URLError as e:
        raise UploadError(f'GitHub에 연결하지 못했습니다: {e.reason}') from None


def head(token):
    sha = call('GET', f'/git/ref/heads/{BRANCH}', token)['object']['sha']
    tree = call('GET', f'/git/commits/{sha}', token)['tree']['sha']
    files = {t['path']: t['sha'] for t in call('GET', f'/git/trees/{tree}', token)['tree']}
    ver = json.loads(base64.b64decode(call('GET', f"/git/blobs/{files['version.json']}", token)['content'])) if 'version.json' in files else {}
    return sha, tree, files, ver


def push(site, token, base, msg, say):
    sha, tree, files, _ = base
    items = []
    for name in FILES:
        raw = (site / name).read_bytes()
        if hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() == files.get(name):
            continue
        say(f'올리는 중: {name} ({len(raw) / 1e6:.1f}MB)')
        blob = call('POST', '/git/blobs', token, {'content': base64.b64encode(raw).decode(), 'encoding': 'base64'})
        items.append({'path': name, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
    new = call('POST', '/git/trees', token, {'base_tree': tree, 'tree': items})
    commit = call('POST', '/git/commits', token, {'message': msg, 'tree': new['sha'], 'parents': [sha]})
    call('PATCH', f'/git/refs/heads/{BRANCH}', token, {'sha': commit['sha'], 'force': False})
    return commit['sha']


# ---------------------------------------------------------------- 앱에 넣기
def check_app(app):
    app = Path(app)
    if not all((app / p).exists() for p in ('app/index.html', 'app/data/builds.json', 'deploy/build.py', 'deploy/key.txt', 'deploy/password.txt')):
        raise UploadError('namu tfd 폴더를 찾지 못했습니다. 아래 "namu tfd 폴더" 칸을 확인해 주세요.')
    return app


def app_ids(app):
    return [e['id'] for e in json.loads((Path(app) / 'app/data/builds.json').read_text(encoding='utf-8'))]


def merge(app, out, entry, mode, known):
    """mode: new(새 카드) / replace(같은 id 교체). known: 전에 올린 앱 id"""
    f = app / 'app/data/builds.json'
    db = json.loads(f.read_text(encoding='utf-8'))
    ids = [e['id'] for e in db]
    src = entry['id']
    aid = known if known in ids else src
    n = 1
    if aid in ids and aid != known and mode != 'replace':
        n = 2
        while f'{src}{n}' in ids:
            n += 1
        aid = f'{src}{n}'
    e = json.loads(json.dumps(entry, ensure_ascii=False).replace(f'img/{src}/', f'img/{aid}/'))
    e['id'] = aid
    if n > 1:  # 목록에서 구분되게 번호를 붙인다
        for l, tail in (('ko', ' 간단 세팅'), ('ja', ' 簡単ビルド')):
            e[l]['title'] = e[l]['title'].replace(tail, f' {n}{tail}')
    dst = app / 'app/img' / aid
    dst.mkdir(parents=True, exist_ok=True)
    for name in sorted(set(re.findall(rf'img/{re.escape(aid)}/([^"\\]+)', json.dumps(e)))):
        shutil.copy2(out / 'img' / src / name, dst / name)
    db = [e if x['id'] == aid else x for x in db] if aid in ids else db + [e]
    f.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    # 앱 왼쪽 위의 게임 버전: 더 높은 패치가 나왔을 때만 올린다
    h = app / 'app/index.html'
    s = h.read_bytes().decode('utf-8')
    v = lambda t: [int(x) for x in re.findall(r'\d+', t)[:3]]
    m = re.search(r'(<div id="gv"[^>]*>v)([\d.]+)', s)
    top = max((b['patch'] for b in e['ko']['builds'] if re.search(r'\d+\.\d+\.\d+', b['patch'])), key=v, default='')
    if m and top and v(top) > v(m[2]):
        h.write_bytes((s[:m.start(2)] + '.'.join(map(str, v(top))) + s[m.end(2):]).encode('utf-8'))
    return aid


def publish(app, out, entry, mode, known, say):
    app, token = check_app(app), load_token()
    if not token:
        raise UploadError('GitHub 토큰을 먼저 저장해 주세요.')
    site = app / 'deploy/site'
    say('사이트 상태 확인 중')
    base = head(token)
    here = json.loads((site / 'version.json').read_text(encoding='utf-8'))
    if base[3].get('v') != here.get('v'):
        raise UploadError('사이트가 이 PC의 원본보다 다른 버전입니다. 덮어쓰지 않도록 멈췄습니다. Claude에게 "namu tfd 원본을 사이트와 맞춰 줘"라고 해 주세요.')
    # 되돌릴 수 있게 먼저 보관한다
    bak = app / 'backup' / time.strftime('%Y%m%d-%H%M%S')
    bak.mkdir(parents=True)
    keep = [app / 'app/data/builds.json', app / 'app/index.html', *(site / n for n in FILES)]
    for p in keep:
        shutil.copy2(p, bak / p.name if p.parent != site else bak / ('site_' + p.name))
    try:
        aid = merge(app, out, entry, mode, known)
        say('배포본 만드는 중')
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(app / 'deploy/build.py'), run_name='__main__')
        ver = json.loads((site / 'version.json').read_text(encoding='utf-8'))
        push(site, token, base, f'Update build data ({aid})', say)
    except BaseException as e:
        for p in keep:
            shutil.copy2(bak / p.name if p.parent != site else bak / ('site_' + p.name), p)
        if isinstance(e, (UploadError, KeyboardInterrupt)):
            raise
        raise UploadError(f'올리지 못해 앱 원본을 되돌렸습니다: {type(e).__name__}: {e}') from e
    for p in bak.glob('site_*'):  # 되돌릴 때 필요한 것은 원본 두 개뿐
        p.unlink()
    say('올렸습니다. 사이트에 반영되는지 확인 중 (1~3분)')
    end = time.time() + float(os.environ.get('TFD_WAIT', 240))
    while time.time() < end:
        with contextlib.suppress(Exception):
            with urllib.request.urlopen(f'{SITE}/version.json?t={int(time.time())}', timeout=20) as r:
                if json.loads(r.read())['p'] == ver['p']:
                    return aid, True
        time.sleep(8)
    return aid, False
