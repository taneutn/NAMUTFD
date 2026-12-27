# -*- coding: utf-8 -*-
"""작성자의 특징·주의·메모를 골라 한국어와 일본어로 옮긴다. AI 는 쓰지 않는다.
1. 번역 기억(용어집/번역.csv)에 있는 문장은 그대로 쓴다. 이 파일을 고치면 다음부터 고친 글이 나온다
2. 없으면 게임 용어를 용어집 이름으로 고정한 뒤 무료 번역 API(MyMemory, 하루 5,000자쯤)로 문장만 옮기고 번역 기억에 넣는다
3. 하루 한도가 차면 남은 문장을 적어 두었다가 다음에 켤 때 이어서 한다"""
import csv, io, json, os, re, time, urllib.parse, urllib.request
from pathlib import Path
import patterns

COLS = ['en', 'ko', 'ja', '방식', '출처']
API = os.environ.get('TFD_MT_URL', 'https://api.mymemory.translated.net/get')
NOTES = {'modules': ('모듈 메모', 'モジュールのメモ'), 'weaponBuilds': ('무기 메모', '武器のメモ'), 'reactor': ('리액터 메모', 'リアクターのメモ'), 'externalComponents': ('외장 부품 메모', '外装部品のメモ'),
         'archeTuning': ('아르케 메모', 'アルケーのメモ'), 'arche': ('아르케 메모', 'アルケーのメモ'), 'fellow': ('조력자 메모', 'サポーターのメモ'), 'grapplingHook': ('그래플링 메모', 'グラップリングのメモ')}
TITLES = {'특징': ('특징', '特徴'), '주의': ('주의할 점', '注意点')}
KINDS = ('모듈', '스킬', '무기', '계승자', '세트', '반응로', '아르케 조율', '선각자 옵션', '능력치', '수치 이름', '역배열', '기본 용어', '그래플링')
NAMES = ('모듈', '스킬', '무기', '계승자')
PLAIN = {'Increase', 'Power', 'Range', 'Attack', 'Skill', 'Skills', 'Focus', 'Weapon', 'Weapons', 'Module', 'Battle', 'Level', 'Duration', 'Control', 'Luck', 'Descendant', 'Descendants', 'Option', 'Use', 'Max'}


class Quota(Exception):
    pass


# ---------------------------------------------------------------- 고르기
def lines_of(text):
    """작성자 가이드 부분만"""
    t = str(text or '')
    i = max(t.rfind('\n가이드 번역\n'), t.rfind('\n자동 번역\n'), t.lower().rfind('\ntranslate guide\n'))
    if i < 0:
        return []
    t = t[i + 1:].split('\n')[1:]
    end = next((n for n, x in enumerate(t) if re.match(r'(반응로|로그인하고 댓글|reactor$|log ?in to comment)', x.strip(), re.I)), len(t))
    return [x.strip() for x in t[:end]]


def sentences(line):
    """영어 쪽만 골라 480자 안쪽으로 나눈다"""
    s = patterns.english(line).strip()
    out = []
    for p in re.split(r'(?<=[.!?])\s+(?=[A-Z"\'(])', s):
        if out and len(out[-1]) + len(p) < 200:
            out[-1] += ' ' + p
        else:
            out.append(p)
    return [p[:480] for p in out if len(p.split()) > 3]


def pick(raw, db):
    """[(종류, [문장])]: 특징, 주의, 메모"""
    ls, out, now = lines_of(raw.get('rawText')), {'특징': [], '주의': []}, None
    found = False
    for i, x in enumerate(ls):
        if not x:
            continue
        alone = (i == 0 or not ls[i - 1]) and (i + 1 >= len(ls) or not ls[i + 1])
        if len(x) < 70 and not re.search(r'[.!?]$', x):
            kind = next((k for k in ('특징', '주의') if db.hit(k + ' 제목', x)), None)
            if kind or db.hit('순서 제목', x) or db.hit('순서 끝', x) or alone:
                now, found = kind, found or bool(kind)
                continue
        if now:
            out[now] += sentences(x)
    if not found:  # 제목 없이 짧게 쓴 가이드
        body = [s for x in ls for s in sentences(x)]
        if sum(map(len, body)) < 900 and not db.hit('순서 제목', '\n'.join(ls)):
            out['특징'] = body
    res = [(k, v) for k, v in out.items() if v]
    for k, t in (raw.get('notes') or {}).items():
        s = [p for x in str(t).split('\n') for p in sentences(x)]
        if s:
            res.append((k, s))
    return res


# ---------------------------------------------------------------- 옮기기
def josa(s):
    """용어를 넣은 뒤 조사를 받침에 맞춘다"""
    pair = {'을': '을를', '를': '을를', '이': '이가', '가': '이가', '은': '은는', '는': '은는', '과': '과와', '와': '과와', '으로': '으로', '로': '으로'}

    def fix(m):
        w, j = m[1], m[2]
        c = w[-1]
        code = ord(c) - 0xAC00
        jong = code % 28 if 0 <= code < 11172 else (0 if c in '24595' else 1 if c in '013678LMNR' else 0)
        if pair[j] == '으로':
            return w + ('로' if jong in (0, 8) else '으로')
        return w + pair[j][0 if jong else 1]
    return re.sub(r'\x01([^\x02]+)\x02(으로|을|를|이|가|은|는|과|와|로)(?![가-힣])', fix, re.sub(r'\x02(?:을\(를\)|를\(을\))', '\x02을', re.sub(r'\x02(?:이\(가\)|가\(이\))', '\x02이', re.sub(r'\x02(?:은\(는\)|는\(은\))', '\x02은', re.sub(r'\x02(?:과\(와\)|와\(과\))', '\x02과', s))))).replace('\x01', '').replace('\x02', '')


EASY = [(r'\b(?:constantly|continuously) spam\b', 'constantly use'), (r'\bspam(?:ming)?\b', 'repeatedly use'), (r'\bdrop (?:a|the)\b', 'get a'), (r'\bdebuffs?\b', 'weakening effect')]
POLITE = [('できる。', 'できます。'), ('する。', 'します。'), ('える。', 'えます。'), ('なる。', 'なります。'), ('ある。', 'あります。')]


def polite(s):
    s = re.sub(r'(?<=[らりきしじびみべめけせてねれえげ])ない。', 'ません。', s)
    for a, b in POLITE:
        s = s.replace(a, b)
    return s


class Translator:
    def __init__(self, path, glossary, db):
        self.path, self.mem, self.count, self.quota = Path(path), {}, 0, False
        for p in (Path(__file__).resolve().parent / 'assets' / 'phrases.csv', self.path):
            if p.is_file():
                raw = p.read_bytes()
                try:
                    s = raw.decode('utf-8-sig')
                except UnicodeDecodeError:
                    s = raw.decode('cp949')
                for r in csv.DictReader(io.StringIO(s)):
                    if r.get('en') and r.get('ko') and r.get('ja'):
                        self.mem[r['en'].strip()] = (r['ko'].strip(), r['ja'].strip())
        self.words = db.kind.get('낱말', [])
        seen = {}
        for rows in glossary.exact['en'].values():
            for r in rows:
                if r['분류'] in KINDS and r.get('ja') and re.fullmatch(r"[A-Z][\w'’\-]*(?: [\w'’\-:]+)*", r['en']) and r['en'] not in PLAIN and len(r['en']) > 3:
                    seen.setdefault(r['en'], r)
        self.names = seen
        many = sorted(seen, key=len, reverse=True)
        self.rx = re.compile(r'(?<![\w\x01])(' + '|'.join(map(re.escape, many)) + r')(?![\w])') if many else None

    def protect(self, s):
        """용어를 [X1] 로 바꾼다. (문장, [(ko, ja)])"""
        held = []

        def hold(ko, ja):
            held.append((ko, ja))
            return f'\x01{len(held)}\x02'
        s = patterns.CHAIN.sub(lambda m: hold(patterns.label(m[0], 'ko'), patterns.label(m[0], 'ja')), s)
        for rx, ko, ja in self.words:
            s = rx.sub(lambda m: hold(ko, ja), s)

        def name(m):
            r = self.names[m[1]]
            if ' ' not in m[1] and m.start() == 0 and r['분류'] not in NAMES:  # 문장 첫 낱말은 이름이 아닐 수 있다
                return m[0]
            return hold(r['ko'], r['ja'])
        if self.rx:
            s = self.rx.sub(name, s)
        return re.sub(r'\x01(\d+)\x02', r'[X\1]', s), held

    def ask(self, s, lang):
        src = 'en' if re.search(r'\b(the|to|is|are|you|with|for|and|of|can|use|be)\b', s, re.I) else 'autodetect'
        url = API + '?' + urllib.parse.urlencode({'q': s, 'langpair': f'{src}|{lang}'})
        for n in range(2):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'TFDBuildMaker'}), timeout=20) as r:
                    j = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    raise Quota
                if n:
                    raise
            except OSError:
                if n:
                    raise
            time.sleep(1)
        out = (j.get('responseData') or {}).get('translatedText') or ''
        if j.get('quotaFinished') or str(j.get('responseStatus')) in ('403', '429') or 'MYMEMORY WARNING' in out.upper():
            raise Quota
        if str(j.get('responseStatus')) != '200' or not out:
            raise OSError('번역 서버 응답이 이상합니다')
        time.sleep(0.3)
        return out

    def one(self, s, source=''):
        """문장 하나를 (ko, ja) 로"""
        if s in self.mem:
            return self.mem[s]
        if self.quota:
            raise Quota
        easy = s
        for a, b in EASY:  # 기계 번역이 엉뚱하게 옮기는 게임 말투
            easy = re.sub(a, b, easy, flags=re.I)
        text, held = self.protect(easy)
        res = []
        try:
            for i, lang in enumerate(('ko', 'ja')):
                out = self.ask(text, lang)
                ids = [int(x) for x in re.findall(r'\[\s*[XxＸ]\s*(\d+)\s*\]', out)]
                if sorted(ids) != list(range(1, len(held) + 1)):  # 표시가 빠지거나 겹치면 용어를 그 나라 말로 넣고 다시 옮긴다
                    plain = re.sub(r'\[X(\d+)\]', lambda m: held[int(m[1]) - 1][i], text)
                    out = self.ask(plain, lang)
                else:
                    out = re.sub(r'\s*\[\s*[XxＸ]\s*(\d+)\s*\]\s*' if lang == 'ja' else r'\[\s*[XxＸ]\s*(\d+)\s*\]', lambda m: f'\x01{held[int(m[1]) - 1][i]}\x02', out)
                res.append(josa(out) if lang == 'ko' else polite(out.replace('\x01', '').replace('\x02', '')))
        except Quota:
            self.quota = True
            raise
        self.mem[s] = tuple(res)
        self.count += 1
        self.save(s, res, source)
        return self.mem[s]

    def save(self, s, res, source):
        try:
            first = not self.path.is_file()
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, 'a', encoding='utf-8-sig' if first else 'utf-8', newline='') as f:
                w = csv.writer(f)
                if first:
                    w.writerow(COLS)
                w.writerow([s, *res, '자동 번역', source])
        except OSError:  # 엑셀로 열려 있으면 기억만 못 할 뿐 이번 글에는 쓴다
            pass


def write(raw, tr, db, source=''):
    """({ko: [칸], ja: [칸]}, 아직 못 옮긴 문장 수, 문제). 칸 = {kind, title, lines}"""
    out, wait, why = {'ko': [], 'ja': []}, 0, ''
    for kind, ss in pick(raw, db):
        done = []
        for s in ss:
            try:
                done.append(tr.one(s, source))
            except Quota:
                wait += 1
                why = '하루 번역 한도가 찼습니다'
            except (OSError, ValueError) as e:
                wait += 1
                why = f'번역 서버에 연결하지 못했습니다 ({type(e).__name__})'
        t = TITLES.get(kind) or NOTES.get(kind) or ('작성자 메모', '作成者のメモ')
        if done:
            for i, l in enumerate(('ko', 'ja')):
                out[l].append({'kind': kind, 'title': t[i], 'lines': [d[i] for d in done]})
    return out, wait, why
