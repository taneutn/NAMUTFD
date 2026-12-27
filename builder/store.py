# -*- coding: utf-8 -*-
"""빌드 보관함: build/<계승자>/<번호. 빌드 이름>/ 폴더. 빌드 메이커와 Claude 가 같은 폴더를 읽고 쓴다.

build/얼티밋 헤일리/계승자.json          계승자 이름표 (id, ko, ja)
                    얼굴.jpg
                    1. 차가운 심장 빌드/빌드.json   모듈·선각자·무기·장비·아르케·역배열 글 전부 (ko, ja)
                                        모듈.jpg, 모듈 (일본어).jpg, 무기.jpg ...
                                        원문.md, 기록.json   프로그램이 만든 것만 있다
같은 빌드인지는 TFD Hub 링크의 8자리 번호로 알아본다. 순서는 폴더 이름 맨 앞 번호다.
app/data/builds.json 과 app/img/<id>/ 는 여기서 만들어지는 결과물이라 직접 고치지 않는다.

버전: 빌드.json 의 "버전" 에 판(고칠 때마다 1씩 오름), 패치, 원본 수정(TFD Hub 에서 고친 때), 기록이 있다.
어느 쪽이 최신인지는 패치 > 원본 수정 > 판 순서로 비교한다. 판마다 글이 '판 기록/N판.json' 에 남는다.
글이나 그림을 직접 고쳐도 다음 sync, list 때 판이 저절로 오른다. 한눈에 보는 표는 build/버전 목록.md

명령: python3 store.py list                 버전 목록을 새로 쓰고 보여 준다
      python3 store.py sync [id ...]        build/ 를 app/ 에 반영 (배포는 deploy/build.py)
      python3 store.py diff <링크 8자리> [판 판]   두 판의 다른 글을 보여 준다 (안 적으면 마지막 두 판)
      python3 store.py compare <A> <B>      빌드.json 두 개 중 어느 쪽이 최신인지
"""
import copy, datetime, hashlib, json, os, re, shutil, sys, urllib.parse
from pathlib import Path

HEAD, BUILD, FACE, OLD, TABLE = '계승자.json', '빌드.json', '얼굴.jpg', '판 기록', '버전 목록.md'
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


# ---------------------------------------------------------------- 버전
CELLS = {'이름': ('name',), '패치': ('patch',), '모듈': ('image', 'swap'), '설명': ('note', 'after'), '스킬 순서': ('order',), '태그': ('tags',), '링크': ('credit', 'url'),
         '선각자': ('ancestor',), '무기': ('weapon',), '장비': ('gear',), '아르케': ('arche',), '역배열': ('inversion',)}
now = lambda: datetime.datetime.now().astimezone().isoformat(timespec='seconds')


def patch(b):
    m = re.search(r'\d+\.\d+\.\d+[a-z]?', b['ko'].get('patch') or '')
    return m[0] if m else ''


def pnum(v):
    return [int(n) for n in re.findall(r'\d+', v or '')[:3]]


def when(s):
    """시각 비교용. 표준 시각으로 맞춘다"""
    try:
        return datetime.datetime.fromisoformat((s or '').replace('Z', '+00:00')).astimezone(datetime.timezone.utc)
    except ValueError:
        return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)


def day(s):
    return when(s).astimezone().strftime('%Y-%m-%d') if s else ''


def prints(d, data):
    """칸마다 내용 지문. 그림은 파일 내용으로 본다"""
    out = {}
    for name, ks in CELLS.items():
        x = copy.deepcopy([{k: data[l].get(k) for k in ks} for l in LANGS])
        for one in x:
            for _, s in slots(one):
                f = d / s['image']
                s['image'] = hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else ''
        out[name] = hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]
    return out


def stamp(d, data, who, source=None):
    """내용이 바뀌었으면 판을 올리고 기록한다. source: 이번에 읽은 원본의 고친 때"""
    v, cells = dict(data.get('버전') or {}), prints(d, data)
    old = v.get('지문', {})
    changed = [k for k in CELLS if cells[k] != old.get(k)] if old else ['처음 만듦']
    if source is None:
        source = v.get('원본 수정', '')
    if old and not changed and source == v.get('원본 수정', ''):
        return False
    t = now()
    v.update({'판': v.get('판', 0) + 1, '패치': patch(data), '원본 수정': source, '만든 때': v.get('만든 때', t), '고친 때': t, '고친 이': who, '지문': cells})
    v['기록'] = ([{'판': v['판'], '때': t, '누가': who, '패치': v['패치'], '원본 수정': source, '바뀐 칸': changed or ['원본 수정일만']}] + v.get('기록', []))[:10]
    data['버전'] = v
    write(d / OLD / f"{v['판']}판.json", {'판': v['판'], '때': t, '누가': who, '패치': v['패치'], '원본 수정': source, **{l: data[l] for l in LANGS}})
    write(d / BUILD, data)
    return True


def stamp_all(root, who='직접 고침'):
    """폴더에서 직접 고친 빌드를 찾아 판을 올린다"""
    return [f"{x['dir'].name} > {b['dir'].name}" for x in load(root)[0] for b in x['builds'] if stamp(b['dir'], b['data'], who)]


def rank(data):
    """클수록 최신"""
    v = data.get('버전') or data
    return pnum(v.get('패치') or patch(data)), when(v.get('원본 수정')), v.get('판', 0)


def status(data):
    """(표시, 다시 만들어야 하는지): 마지막으로 확인한 원본과 비교"""
    v = data.get('버전') or {}
    c = v.get('확인')
    if not c:
        return '확인 전', False
    if c.get('오류'):
        return c['오류'], False
    if pnum(c['패치']) > pnum(v['패치']):
        return f"원본이 {c['패치']}로 올라감", True
    if v.get('원본 수정') and when(c['원본 수정']) > when(v['원본 수정']):
        return f"원본이 {day(c['원본 수정'])}에 고쳐짐", True
    return ('원본과 같음' if v.get('원본 수정') else '패치 같음 (원본 날짜 모름)'), False


def checked(root, found):
    """found: {링크 8자리: {패치, 원본 수정} 또는 {오류}} 을 빌드마다 적는다. 판은 오르지 않는다"""
    for x in load(root)[0]:
        for b in x['builds']:
            c = found.get(key(b['data']['ko'].get('url')))
            if c:
                b['data']['버전']['확인'] = {'때': now(), **c}
                write(b['dir'] / BUILD, b['data'])


def table(root, app=None):
    """build/버전 목록.md 를 새로 쓴다"""
    items, bad = load(root)
    live = {}
    if app:
        try:
            live = {key(b['url']) + b['name']: b.get('rev') for e in app_db(app) for b in e['ko']['builds']}
        except (OSError, ValueError):
            pass
    L = ['# 버전 목록', '', f'{now()} 에 저절로 쓴 표입니다. 직접 고치지 마세요. 최신 비교: 패치 > 원본 수정 > 판.', '',
         '| 계승자 | 빌드 | 링크 번호 | 패치 | 판 | 고친 날 | 고친 이 | 원본 수정 | 원본과 비교 | 확인한 날 | 앱에 올린 판 |', '|' + '---|' * 11]
    for x in items:
        for b in x['builds']:
            d, v = b['data'], b['data'].get('버전') or {}
            L.append('| ' + ' | '.join(str(c or '-').replace('|', '/') for c in (
                x['dir'].name, b['dir'].name, key(d['ko'].get('url')), v.get('패치'), v.get('판'), day(v.get('고친 때')), v.get('고친 이'), day(v.get('원본 수정')),
                ('**' + status(d)[0] + '**') if status(d)[1] else status(d)[0], day((v.get('확인') or {}).get('때')), live.get(key(d['ko'].get('url')) + d['ko']['name'], '없음'))) + ' |')
    L += [''] + ['읽지 못함: ' + b for b in bad]
    (Path(root) / TABLE).write_text('\n'.join(L), encoding='utf-8', newline='\n')
    return '\n'.join(L)


def diff(b, m=None, n=None):
    """두 판에서 다른 글"""
    have = sorted((int(re.match(r'\d+', f.name)[0]) for f in (b['dir'] / OLD).glob('*판.json')))
    n = n or have[-1]
    m = m or max([h for h in have if h < n], default=n)
    A, B = (read(b['dir'] / OLD / f'{k}판.json') for k in (m, n))
    out = [f"{b['dir'].name}: {m}판({A['패치']}, {day(A['때'])}) -> {n}판({B['패치']}, {day(B['때'])})"]

    def walk(x, y, path):
        if x == y:
            return
        if isinstance(x, dict) and isinstance(y, dict):
            for k in [*x, *(k for k in y if k not in x)]:
                walk(x.get(k), y.get(k), f'{path}.{k}')
        elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            for i, (p, q) in enumerate(zip(x, y)):
                walk(p, q, f'{path}[{i}]')
        else:
            out.append(f'{path}\n  - {x}\n  + {y}')
    for l in LANGS:
        walk(A[l], B[l], l)
    return '\n'.join(out)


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
            doc['rev'] = (b['data'].get('버전') or {}).get('판', 0)  # 앱에 올라간 판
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


def add(root, head, doc, src, face=None, maker='', replace=None, source=None):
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
    doc = {'만든 이': maker, **doc}
    if replace:
        dst = replace['dir']
        stamp(dst, replace['data'], '직접 고침')  # 고치기 전 판을 먼저 남긴다
        doc['버전'] = {k: v for k, v in replace['data']['버전'].items() if k != '확인'}
    else:
        for l in LANGS:  # 이름까지 같은 빌드가 이미 있으면 번호를 붙여 구분한다
            have, name, k = {b['data'][l]['name'] for b in x['builds']}, doc[l]['name'], 2
            while doc[l]['name'] in have:
                doc[l] = {**doc[l], 'name': f'{name} {k}'}
                k += 1
        n = max([number(b['dir'])[0] for b in x['builds'] if number(b['dir'])[0] < 9999], default=0) + 1
        dst = x['dir'] / safe(f"{n}. {doc['ko']['name']}")
    data = place(dst, doc, src)
    stamp(dst, data, maker, source)
    x['builds'] = [b for b in x['builds'] if b['dir'] != dst] + [{'dir': dst, 'data': data}]
    subtitle(x)
    write(x['dir'] / HEAD, x['head'])
    return x['id'], dst


# ---------------------------------------------------------------- 앱에 반영
def app_db(app):
    return read(Path(app) / 'app/data/builds.json')


def sync(root, app, ids=None):
    """build/ 의 계승자를 app/ 에 반영한다. ids 를 주면 그 계승자만. 바뀐 id 목록을 돌려준다"""
    stamp_all(root)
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
    A, a = Path(os.environ.get('TFD_APP') or Path(__file__).resolve().parent.parent), sys.argv[1:]
    R = A / 'build'
    if a[:1] == ['sync']:
        print('바뀐 계승자:', ', '.join(sync(R, A, a[1:])) or '없음')
        table(R, A)
    elif a[:1] == ['diff'] and len(a) > 1:
        for i in load(R)[0]:
            for b in i['builds']:
                if key(b['data']['ko'].get('url')) == a[1]:
                    print(diff(b, *map(int, a[2:4])))
    elif a[:1] == ['compare'] and len(a) == 3:
        x, y = (rank(read(p)) for p in a[1:])
        for p, r in zip(a[1:], (x, y)):
            print(f"{p}: 패치 {'.'.join(map(str, r[0])) or '-'}, 원본 수정 {r[1]:%Y-%m-%d %H:%M}, {r[2]}판")
        print('같음' if x == y else f'최신: {a[1] if x > y else a[2]}')
    else:
        for i in stamp_all(R):
            print('판을 올림:', i)
        print(table(R, A))
