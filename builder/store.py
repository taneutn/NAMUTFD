# -*- coding: utf-8 -*-
"""빌드 보관함: build/<계승자>/<번호. 빌드 이름>/ 폴더. 빌드 메이커와 Claude 가 같은 폴더를 읽고 쓴다.

build/얼티밋 헤일리/계승자.json          계승자 이름표 (id, ko, ja)
                    얼굴.jpg
                    1. 차가운 심장 빌드/빌드.json   모듈·선각자·무기·장비·아르케·역배열 글 전부 (ko, ja)
                                        모듈.jpg, 모듈 (일본어).jpg, 무기.jpg ...
                                        원문.md, 기록.json   프로그램이 만든 것만 있다
같은 빌드인지는 TFD Hub 링크의 8자리 번호로 알아본다. 순서는 폴더 이름 맨 앞 번호다.
app/data/builds.json 과 app/img/<id>/ 는 여기서 만들어지는 결과물이라 직접 고치지 않는다.

명령: python3 store.py sync [id ...]   build/ 를 app/ 에 반영 (배포는 deploy/build.py)
      python3 store.py list
"""
import copy, datetime, hashlib, json, os, re, shutil, sys, urllib.parse
from pathlib import Path

HEAD, BUILD, FACE = '계승자.json', '빌드.json', '얼굴.jpg'
PARTS = ('ancestor', 'weapon', 'gear', 'arche', 'inversion')
LANGS = ('ko', 'ja')
TAIL = re.compile(r' ?(간단 세팅|簡単ビルド)$')


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def write(p, data):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    os.replace(tmp, p)


def safe(name):
    """폴더 이름으로 쓸 수 있게 다듬는다"""
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', ' ', name)
    return re.sub(r'\s+', ' ', s).strip(' .')[:80] or 'build'


def key(url):
    """링크에서 빌드 번호(8자리)"""
    m = re.search(r'/d/([0-9a-f]{8})(?:/|$)', url or '')
    return m[1] if m else ''


def number(d):
    m = re.match(r'\s*(\d+)', d.name)
    return (int(m[1]) if m else 9999, d.name)


# ---------------------------------------------------------------- 그림 자리
def slots(doc):
    """빌드 글 안의 그림 자리: (이름, 그 그림이 든 dict)"""
    out = [('모듈', doc), ('무기', doc.get('weapon')), ('장비', doc.get('gear'))]
    for name, k in (('아르케', 'arche'), ('역배열', 'inversion')):
        out += [(name if i == 0 else f'{name}{i + 1}', b) for i, b in enumerate((doc.get(k) or {}).get('boards', []))]
    return [(n, x) for n, x in out if x and x.get('image')]


# ---------------------------------------------------------------- 읽기
def load(root):
    """[{id, dir, head, builds: [{dir, data}]}], 읽지 못한 파일 목록"""
    out, bad = [], []
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir()) if Path(root).is_dir() else []:
        if not (d / HEAD).is_file():
            continue
        try:
            head = read(d / HEAD)
            head['id'], head['ko']['title'], head['ja']['title']
        except (OSError, ValueError, KeyError, TypeError) as e:
            bad.append(f'{d.name}/{HEAD}: {e}')
            continue
        builds = []
        for b in sorted((p for p in d.iterdir() if (p / BUILD).is_file()), key=number):
            try:
                data = read(b / BUILD)
                data['ko']['name'], data['ja']['name']
                builds.append({'dir': b, 'data': data})
            except (OSError, ValueError, KeyError, TypeError) as e:
                bad.append(f'{d.name}/{b.name}/{BUILD}: {e}')
        out.append({'id': head['id'], 'dir': d, 'head': head, 'builds': builds})
    return sorted(out, key=lambda x: x['head'].get('순서', 9999)), bad


def find(items, link):
    """같은 링크의 빌드: (계승자, 빌드) 또는 (None, None)"""
    k = key(link)
    for x in items:
        for b in x['builds']:
            if k and key(b['data']['ko'].get('url')) == k:
                return x, b
    return None, None


def entry(x, image):
    """앱과 화면이 읽는 모양. image(파일) 이 그림 주소를 정한다"""
    out = {'id': x['id']}
    face = x['dir'] / FACE
    for l in LANGS:
        h = copy.deepcopy(x['head'][l])
        h['portrait'] = image(face) if face.is_file() else ''
        h['builds'] = []
        for b in x['builds']:
            doc = copy.deepcopy(b['data'][l])
            for _, s in slots(doc):
                f = b['dir'] / s['image']
                s['image'] = image(f) if f.is_file() else ''
            doc['parts'] = {k: doc.pop(k) for k in PARTS if doc.get(k)}
            for k in PARTS:
                doc.pop(k, None)
            h['builds'].append(doc)
        out[l] = h
    return out


def app_name(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()[:12] + Path(f).suffix.lower()


def app_entry(x):
    return entry(x, lambda f: f"img/{x['id']}/{app_name(f)}")


def view_entry(x, root):
    return entry(x, lambda f: urllib.parse.quote(f.relative_to(root).as_posix()))


# ---------------------------------------------------------------- 쓰기
def subtitle(x):
    """빌드가 늘거나 바뀌면 작성 패치와 날짜를 다시 적는다"""
    vs = {m[0] for b in x['builds'] if (m := re.search(r'\d+\.\d+\.\d+[a-z]?', b['data']['ko'].get('patch', '')))}
    v = '·'.join(sorted(vs, key=lambda s: [int(n) for n in re.findall(r'\d+', s)], reverse=True))
    day = datetime.date.today().isoformat()
    x['head']['ko']['subtitle'] = f"퍼스트 디센던트 · TFD Hub 빌드 ({v or '버전 표기 없음'}{' 패치 작성' if v else ''}) · {day} 정리"
    x['head']['ja']['subtitle'] = f"The First Descendant · TFD Hubのビルド（{v or 'バージョン不明'}{'パッチ作成' if v else ''}）· {day}作成"


def place(dst, data, src):
    """그림을 알아보기 쉬운 이름으로 넣고 빌드.json 을 쓴다. src(그림 주소) -> 원래 파일"""
    dst.mkdir(parents=True, exist_ok=True)
    data, seen = copy.deepcopy(data), {}
    for l in LANGS:
        for name, s in slots(data[l]):
            f = src(s['image'])
            raw = f.read_bytes()
            k = (name, hashlib.sha256(raw).hexdigest())
            if k not in seen:  # 두 언어가 같은 그림이면 하나만 둔다
                seen[k] = f"{name}{' (일본어)' if l == 'ja' else ''}{f.suffix.lower()}"
                (dst / seen[k]).write_bytes(raw)
            s['image'] = seen[k]
    write(dst / BUILD, data)
    return data


def split(e):
    """예전 모양(계승자 하나에 여러 빌드가 섞인 것)을 이름표와 빌드별 글로 나눈다"""
    n = len(e['ko']['builds'])
    head, docs = {'id': e['id']}, [{} for _ in range(n)]
    for l in LANGS:
        d = e[l]
        head[l] = {k: d[k] for k in ('lang', 'title', 'subtitle', 'lead', 'labels', 'sources') if k in d}
        for i, b in enumerate(d['builds']):
            u, q, common = (e.get('use') or [{}] * n)[i], copy.deepcopy(b), []
            q.pop('parts', None)
            clean = lambda s: re.sub(r'^\d+\. ', '', s) if n == 1 else s

            def part(k, x, own):
                if x:
                    q[k] = copy.deepcopy(x)
                    if not own:
                        common.append(k)
            ws, gs = d.get('weapons') or [], d.get('gears') or []
            w = ws[i] if i < len(ws) and ws[i] else None
            part('weapon', w or d.get('weapon'), w or u.get('wdrop') is not None)
            if u.get('wdrop') is not None and q.get('weapon'):
                q['weapon']['rows'].pop(u['wdrop'])
            g = gs[i] if i < len(gs) and gs[i] else None
            part('gear', g or d.get('gear'), g)
            part('ancestor', d.get('ancestor'), n == 1 and e.get('use') and 'auto' in (d.get('ancestor') or {}))
            a = d.get('arche')
            if a:
                x = a['boards'][i] if i < len(a['boards']) else a['boards'][0]
                part('arche', {**a, 'boards': [{**x, 'name': clean(x['name'])}], 'cells': [c for c in a.get('cells', []) if c[0] in str(x.get('note'))]}, i < len(a['boards']))
            v = d.get('inversion')
            if v:
                c = u.get('inv', min(i, len(v['boards']) - 1))
                x = v['boards'][c] if c < len(v['boards']) else v['boards'][0]
                part('inversion', {'title': v['title'], 'note': v.get('note', '') if u.get('invCommon') else '', 'boards': [{**x, 'name': clean(x['name'])}], 'head': v['head'][:2],
                                   'rows': [[r[0], r[1] if len(r) == 2 else r[1 + c]] for r in v['rows']]}, n == 1 or not u.get('invCommon') and len(v['boards']) > 1)
            if common:
                q['common'] = common
            docs[i][l] = q
    return head, docs


def add(root, head, doc, src, face=None, maker='', replace=None):
    """빌드 하나를 넣는다. 계승자 폴더가 있으면 그 아래에 더한다. replace: 고칠 빌드(find 의 결과)
    돌려주는 것: (계승자 id, 빌드 폴더)"""
    root = Path(root)
    items, _ = load(root)
    x = next((i for i in items if i['id'] == head['id']), None)
    if not x:
        d = root / safe(TAIL.sub('', head['ko']['title']))
        if d.exists():
            d = root / safe(f"{d.name} ({head['id']})")
        head = {**copy.deepcopy(head), '순서': max([i['head'].get('순서', 0) for i in items], default=0) + 1}
        x = {'id': head['id'], 'dir': d, 'head': head, 'builds': []}
        d.mkdir(parents=True)
    if face and not (x['dir'] / FACE).exists():
        shutil.copyfile(face, x['dir'] / FACE)
    doc = {'만든 이': maker, '고친 때': datetime.datetime.now().isoformat(timespec='seconds'), **doc}
    if replace:
        dst = replace['dir']
    else:
        n = max([number(b['dir'])[0] for b in x['builds'] if number(b['dir'])[0] < 9999], default=0) + 1
        dst = x['dir'] / safe(f"{n}. {doc['ko']['name']}")
    data = place(dst, doc, src)
    x['builds'] = [b for b in x['builds'] if b['dir'] != dst] + [{'dir': dst, 'data': data}]
    subtitle(x)
    write(x['dir'] / HEAD, x['head'])
    return x['id'], dst


# ---------------------------------------------------------------- 앱에 반영
def app_db(app):
    return read(Path(app) / 'app/data/builds.json')


def sync(root, app, ids=None):
    """build/ 의 계승자를 app/ 에 반영한다. ids 를 주면 그 계승자만. 바뀐 id 목록을 돌려준다"""
    app, (items, bad) = Path(app), load(root)
    if bad:
        raise ValueError('읽지 못한 파일이 있습니다: ' + ' / '.join(bad))
    db, changed = app_db(app), []
    for x in items:
        if ids and x['id'] not in ids or not x['builds']:
            continue
        e = app_entry(x)
        if e in db:
            continue
        dst = app / 'app/img' / x['id']
        dst.mkdir(parents=True, exist_ok=True)
        for f in [x['dir'] / FACE, *{b['dir'] / s['image'] for b in x['builds'] for l in LANGS for _, s in slots(b['data'][l])}]:
            if f.is_file() and not (dst / app_name(f)).exists():
                shutil.copyfile(f, dst / app_name(f))
        db = [e if o['id'] == x['id'] else o for o in db] if x['id'] in [o['id'] for o in db] else db + [e]
        changed.append(x['id'])
    if changed:
        write(app / 'app/data/builds.json', db)
    return changed


if __name__ == '__main__':
    A = Path(os.environ.get('TFD_APP') or Path(__file__).resolve().parent.parent)
    if sys.argv[1:2] == ['sync']:
        print('바뀐 계승자:', ', '.join(sync(A / 'build', A, sys.argv[2:])) or '없음')
    else:
        its, bad = load(A / 'build')
        for i in its:
            print(i['id'], i['dir'].name)
            for b in i['builds']:
                print('   ', b['dir'].name, '|', b['data']['ko'].get('patch'), '|', b['data'].get('만든 이'), '|', key(b['data']['ko'].get('url')))
        print('\n'.join(bad))
