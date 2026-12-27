# -*- coding: utf-8 -*-
"""용어집 대조와 번역. 숫자만 다른 문장은 같은 문장으로 본다. 못 바꾼 것은 missing 에 남긴다."""
import csv, json, re
from pathlib import Path

NUM = re.compile(r'[+-]?(?:[0-9]+(?:[.,][0-9]+)*|\([0-9.,–-]+\))(?:\[[x+]\])?%?(?:\[[x+]\])?')
WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]+")
COMMON = {'HP', 'MP', 'DPS', 'TFD', 'HUB', 'PT', 'NPC'}
FIRST = ['역배열', '역배열 효과', '보조 능력', '초월 능력 상세', '수치 이름', '수치 표기', '그래플링', '화면 문구', '태그', '선각자 옵션']
norm = lambda s: re.sub(r'\s+', ' ', str(s)).strip().casefold()
tmpl = lambda s: NUM.sub('{}', norm(s))


class Glossary:
    def __init__(self, bundled, live=None):
        rows = json.loads(Path(bundled).read_text(encoding='utf-8'))
        self.source = '내장 용어집'
        try:  # 직접 고칠 수 있는 용어집.csv 가 옆에 있으면 그것을 앞세운다
            with open(live, encoding='utf-8-sig', newline='') as f:
                mine = [r for r in csv.DictReader(f) if r.get('ko')]
            if mine:
                rows, self.source = mine + rows, str(live)
        except (OSError, TypeError, ValueError, csv.Error):
            pass
        rows = sorted(rows, key=lambda r: FIRST.index(r['분류']) if r['분류'] in FIRST else 99)
        self.exact, self.shape, self.names = {'ko': {}, 'en': {}}, {'ko': {}, 'en': {}}, {}
        self.allow = {'ko': set(COMMON), 'ja': set(COMMON)}
        for r in rows:
            for s in ('ko', 'en'):
                if r.get(s):
                    self.exact[s].setdefault(norm(r[s]), []).append(r)
                    if NUM.search(r[s]):
                        self.shape[s].setdefault(tmpl(r[s]), []).append(r)
            for l in ('ko', 'ja'):
                self.allow[l].update(w.upper() for w in WORD.findall(r.get(l) or ''))
            self.names.setdefault(norm(r['ko']), set()).add(r.get('ja') or '')

    def find(self, text, src, dst):
        for r in self.exact[src].get(norm(text), []):
            if r.get(dst):
                return r[dst].replace('１', '1')
        nums = NUM.findall(text)
        for r in self.shape[src].get(tmpl(text), []):
            out = r.get(dst) or ''
            if out and len(NUM.findall(out)) == len(nums):
                it = iter(nums)
                return NUM.sub(lambda _: next(it), out).replace('１', '1')
        return ''

    def left(self, text, lang):
        """번역 안 된 낱말"""
        bad = [w for w in WORD.findall(text) if w.upper() not in self.allow[lang] and not re.fullmatch('[IVX]+', w)]
        if lang == 'ja':
            bad += re.findall('[가-힣]+', text)
        return bad


class Log:
    def __init__(self, gl):
        self.gl, self.done, self.missing, self.new, self.diff = gl, [], [], [], []

    def fix(self, text, lang, where, ko=''):
        text = str(text or '')
        if not text or not self.gl.left(text, lang):
            return text
        out = self.gl.find(text, 'en', lang) or (lang == 'ja' and (self.gl.find(ko, 'ko', 'ja') or self.gl.find(text, 'ko', 'ja')))
        if out:
            self.done.append({'언어': lang, '위치': where, '원문': text, '번역': out})
            return out
        self.missing.append({'언어': lang, '위치': where, '원문': text, '한국어': ko if lang == 'ja' else '', '남은 말': self.gl.left(text, lang)})
        return text

    def check(self, ko, ja, where):
        """이름을 용어집과 대조한다"""
        if not ko or not ja:
            return
        known = self.gl.names.get(norm(ko))
        if not known:
            row = {'위치': where, 'ko': ko, 'ja': ja}
            if row not in self.new:
                self.new.append(row)
        elif ja not in known and any(known):
            self.diff.append({'위치': where, 'ko': ko, '페이지': ja, '용어집': sorted(x for x in known if x)})


def ability(lines, log, lang, where, ko=None):
    """보조 능력·초월 능력 칸의 줄들 -> [이름, 설명] 표"""
    pair = ko if ko and len(ko) == len(lines) else [''] * len(lines)
    t = [log.fix(x, lang, where, k) for x, k in zip(lines, pair)]
    ja = lang == 'ja'
    T = lambda k, j: j if ja else k
    head, t = t[0], t[1:]
    val = lambda s: bool(re.match(r'^[+-]?[(]?[0-9]', s))
    if T('품질', '品質') not in t:  # 보조 능력: 이름 / 수치 이름 / 값
        out, cur = [], ''
        for i, s in enumerate(t):
            nxt = t[i + 1] if i + 1 < len(t) else ''
            if val(s):
                cur += ' ' + s
            elif cur and val(cur.split(' ')[-1]):
                out.append(cur); cur = s
            else:
                cur += (': ' if cur and val(nxt) else ' ') + s if cur else s
        return [[head, ' / '.join(out + ([cur] if cur else []))]]
    t = [s for s in t if s not in ('분리', '分離')]
    q = t.index(T('품질', '品質'))
    rows = [[head, t[0] + ': ' + ' '.join(t[1:q])]] if q else []
    rest, meta = t[q:], []
    while len(rest) > 1 and rest[0] in ('품질', '품질 구간', '능력 포인트', '品質', '品質区間', '能力ポイント') and val(rest[1]):
        meta.append(rest[0] + ' ' + rest[1]); rest = rest[2:]
    rows.append([T('품질·포인트', '品質・ポイント'), ', '.join(meta)])
    group = []
    for s in rest:
        m = re.fullmatch(r'([0-9]+) ?pt', s)
        if not m:
            group.append(s); continue
        if group:
            rows.append([f'{group[0]} ({m[1]}pt)', ' / '.join(' '.join(group[i:i + 2]) for i in range(1, len(group), 2))])
        group = []
    if group:
        rows.append([group[0], ' '.join(group[1:])])
    return rows


def localize(data, gl):
    """읽은 자료(링크마다 ko/ja)를 그 자리에서 번역하고 기록을 돌려준다"""
    log = Log(gl)
    for n, d in enumerate(data, 1):
        k0 = json.loads(json.dumps(d['ko']))  # 짝을 맞출 한국어 원본
        for lang in ('ko', 'ja'):
            x = d[lang]
            at = lambda xs, i, key: (xs[i][key] if i < len(xs) else '') or ''

            def items(xs, ks, keys, label, names=True):
                same = len(xs) == len(ks)
                for i, m in enumerate(xs):
                    for key in keys:
                        m[key] = log.fix(m[key], lang, f'{n}번 {label} {i + 1}', at(ks, i, key) if same else '')
                    if lang == 'ja' and same and names:
                        log.check(at(ks, i, 'name'), m['name'], f'{n}번 {label}')
            x['name'] = log.fix(x['name'], lang, f'{n}번 계승자 이름', k0['name'])
            items(x['modules'], k0['modules'], ('name', 'sub'), '모듈')
            items(x['gear'], k0['gear'], ('name', 'kind'), '장비')
            x['extra'] = [log.fix(e, lang, f'{n}번 ' + ('조력자' if i == 0 else '그래플링'), k0['extra'][i] if i < len(k0['extra']) else '') for i, e in enumerate(x['extra'])]
            if x.get('fellow'):
                kf = k0.get('fellow') or {'desc': '', 'stats': []}
                x['fellow']['desc'] = log.fix(x['fellow']['desc'], lang, f'{n}번 조력자 능력', kf['desc'])
                items(x['fellow']['stats'], kf['stats'], ('label',), '조력자 능력', names=False)
            x['tags'] = [log.fix(t, lang, f'{n}번 태그', k0['tags'][i] if len(k0['tags']) == len(x['tags']) else '') for i, t in enumerate(x['tags'])]
            for i, a in enumerate(x.get('ancestors') or []):
                ka = (k0.get('ancestors') or [])[i] if i < len(k0.get('ancestors') or []) else {'name': '', 'options': []}
                a['name'] = log.fix(a['name'], lang, f'{n}번 선각자 이름', ka['name'])
                items(a['options'], ka['options'], ('label', 'grade'), '선각자 옵션', names=False)
            go, kg = x.get('gearOptions'), k0.get('gearOptions') or {}
            if go:
                items(go['reactor'], kg.get('reactor', []), ('label',), '리액터 옵션', names=False)
                for i, p in enumerate(go['parts']):
                    for key in ('sub', 'core'):
                        items(p[key], kg['parts'][i][key] if i < len(kg.get('parts', [])) else [], ('label',), '외장 부품 옵션', names=False)
                for i, s in enumerate(go['sets']):
                    items(s, kg['sets'][i] if i < len(kg.get('sets', [])) else [], ('name', 'effect'), '세트 효과', names=False)
            for i, b in enumerate(x['boards']):
                kb = k0['boards'][i] if i < len(k0['boards']) else {'cells': []}
                items(b['cells'], kb['cells'], ('name', 'desc'), '변이 세포')
            for s, v in enumerate(x['inversions']):
                kv = k0['inversions'][s]['rows'] if s < len(k0['inversions']) else []
                same = len(v['rows']) == len(kv)
                v['rows'] = [[log.fix(a, lang, f'{n}번 역배열 {i + 1}열 이름', kv[i][0] if same else ''),
                              log.fix(b, lang, f'{n}번 역배열 {i + 1}열 효과', kv[i][1] if same else '')] for i, (a, b) in enumerate(v['rows'])]
            for q, w in enumerate(x['guns']):
                kw = k0['guns'][q] if q < len(k0['guns']) else {'modules': [], 'abilities': [], 'name': ''}
                w['name'] = log.fix(w['name'], lang, f'{n}번 무기 {q + 1} 이름', kw['name'])
                items(w['modules'], kw['modules'], ('name', 'sub'), '무기 모듈')
                w['rows'] = []
                for i, lines in enumerate(w['abilities']):
                    w['rows'] += ability(lines, log, lang, f'{n}번 무기 {q + 1} 능력', kw['abilities'][i] if len(kw['abilities']) == len(w['abilities']) else None)
    return log
