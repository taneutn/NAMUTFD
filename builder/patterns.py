# -*- coding: utf-8 -*-
"""패턴 데이터베이스: 작성자 글을 읽는 규칙. 기본 규칙(assets/patterns.csv)에 내 규칙(용어집/패턴.csv)을 더해 쓴다. 내 규칙이 먼저다.

종류        찾을 말이 맞으면
순서 제목    그 아래를 스킬 순서로 읽는다
순서 끝      거기서 스킬 순서를 그만 읽는다
쓰임         스킬 번호 뒤에 붙는 설명 (ko, ja)
동작         스킬 번호가 없어도 순서에 넣는 행동 (ko, ja)
곁들임       스킬과 함께 하는 행동. "3번 스킬 + 구르기" 처럼 붙는다
제목 앞말    빌드 이름에서 용도 앞에 붙는 말 (총기, 근접 ...)
제목 용도    빌드 이름의 용도 (몹몰이, 격돌 ...)
방식: 포함 = 그 말이 들어 있으면 (대소문자 무시), 정규식 = 정규식으로 찾기
ko, ja 가 빈 줄은 프로그램이 읽지 못해 스스로 등록한 문장이다. 뜻을 채우면 다음부터 쓴다."""
import csv, io, re
from pathlib import Path

COLS = ['종류', '방식', '찾을 말', 'ko', 'ja', '출처']
PLAIN = ('순서 제목', '순서 끝', '특징 제목', '주의 제목')  # 번역이 필요 없는 종류
BASE = Path(__file__).resolve().parent / 'assets' / 'patterns.csv'
NUM = r'(?:skills?\s*#?\s*)?#?[1-5](?:st|nd|rd|th)?(?:\s*skills?)?'
JOIN = r'\s*(?:,\s*(?:and\s+)?(?:finally\s+|then\s+)?|/|&|\+|\band\b|\bor\b|\bthen\b(?:\s+use)?|→|->|=>|>)\s*(?:(?:finally|then|use)\s+)*'
CHAIN = re.compile(rf'(?<![\w.])(?:skills?\s*#?\s*[1-5]|[1-5](?:st|nd|rd|th)\s*skills?|(?:スキル|스킬)\s*[1-5]|[1-5]번\s*스킬)(?:{JOIN}{NUM}(?![\w%]|\.\d))*', re.I)


def read(p):
    raw = Path(p).read_bytes()
    try:
        s = raw.decode('utf-8-sig')
    except UnicodeDecodeError:  # 엑셀이 한국어 윈도 글자로 저장했을 때
        s = raw.decode('cp949')
    return [{k: (r.get(k) or '').strip() for k in COLS} for r in csv.DictReader(io.StringIO(s))]


class Patterns:
    def __init__(self, mine=None):
        self.mine, self.kind, self.known, self.bad, self.waiting = Path(mine) if mine else None, {}, set(), [], 0
        rows = []
        if self.mine and self.mine.is_file():
            rows = read(self.mine)
            self.known = {(r['종류'], r['찾을 말']) for r in rows}
        for r in rows + read(BASE):
            if not r['찾을 말']:
                continue
            if r['종류'] not in PLAIN and not (r['ko'] and r['ja']):
                self.waiting += 1
                continue
            try:
                rx = re.compile(r['찾을 말'] if r['방식'] == '정규식' else re.escape(r['찾을 말']), re.I)
            except re.error as e:
                self.bad.append(f"{r['찾을 말']}: {e}")
                continue
            self.kind.setdefault(r['종류'], []).append((rx, r['ko'], r['ja']))

    def hit(self, kind, text):
        return next((r for r in self.kind.get(kind, []) if r[0].search(text)), None)

    def all(self, kind, text, lang):
        out = [r[2 if lang == 'ja' else 1] for r in self.kind.get(kind, []) if r[0].search(text)]
        return list(dict.fromkeys(out))

    def learn(self, texts, source):
        """읽지 못한 문장을 내 파일에 빈 줄로 등록한다. 등록한 수를 돌려준다"""
        new = [t for t in dict.fromkeys(texts) if ('쓰임', t) not in self.known]
        if not new or not self.mine:
            return 0
        first = not self.mine.is_file()
        self.mine.parent.mkdir(parents=True, exist_ok=True)
        if not first and not self.mine.read_bytes().startswith(b'\xef\xbb\xbf'):
            rows = read(self.mine)  # 다른 글자로 저장된 파일은 섞이지 않게 다시 쓴다
            first = True
        else:
            rows = []
        with open(self.mine, 'w' if first else 'a', encoding='utf-8-sig' if first else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, COLS)
            if first:
                w.writeheader()
            w.writerows(rows + [{'종류': '쓰임', '방식': '포함', '찾을 말': t, 'ko': '', 'ja': '', '출처': source} for t in new])
        self.known |= {('쓰임', t) for t in new}
        return len(new)


def english(line):
    """'프랑스어 / 영어' 처럼 두 말로 적은 줄에서 영어 쪽을 고른다"""
    parts = [p.strip() for p in re.split(r'\s+//?\s+', line) if p.strip()]
    if len(parts) < 2:
        return line
    return next((p for p in parts[::-1] if re.search(r'\bskills?\b', p, re.I)), parts[-1])


def label(chain, lang, ordered=False):
    """'Skill 2, then Skill 3' -> '2번 → 3번 스킬'"""
    ns = re.findall(r'[1-5]', chain)
    rest = chain[re.search(r'[1-5]', chain).end():]
    ja = lang == 'ja'
    if len(ns) == 1:
        return f'スキル{ns[0]}' if ja else f'{ns[0]}번 스킬'
    if ordered or re.search(r'then|finally|→|->|=>|>', rest, re.I):
        return 'スキル' + '→'.join(ns) if ja else ' → '.join(n + '번' for n in ns) + ' 스킬'
    if re.search(r'\bor\b|/', rest, re.I):
        return 'スキル' + 'または'.join(ns) if ja else ' 또는 '.join(n + '번' for n in ns) + ' 스킬'
    return 'スキル' + '・'.join(ns) if ja else '·'.join(ns) + '번 스킬'


def order(text, lang, db):
    """(스킬 순서, 읽지 못한 문장). 확실하지 않으면 빈 목록"""
    lines = [x.strip() for x in str(text or '').split('\n')]
    heads = [i for i, x in enumerate(lines) if 0 < len(x) < 70 and db.hit('순서 제목', x) and not CHAIN.search(x)]
    for start in heads:
        steps, miss, skills = [], [], 0
        for x in lines[start + 1:start + 45]:
            if not x:
                if skills >= 2:
                    break
                continue
            if len(x) < 60 and db.hit('순서 끝', x):
                break
            if x[0] in '([（※' and not steps or re.match(r'^[(（].*[)）]$', x):  # 괄호로 묶은 덧붙임
                continue
            en = english(x)
            m = CHAIN.search(en)
            act = db.hit('동작', en)
            if m and m.start() < 75:
                skills += 2 if len(re.findall(r'[1-5]', m[0])) > 2 else 1
                s = label(m[0], lang, bool(re.search(r'in (?:that|this) order', en, re.I)))
                nxt = CHAIN.search(en, m.end())  # 다음 스킬 이야기는 이 스킬의 쓰임이 아니다
                en = en[:nxt.start()] if nxt else en
                extra = db.all('곁들임', en, lang)
                use = db.hit('쓰임', en)
                if extra:
                    s += ' + ' + extra[0]
                if use:
                    s += ('：' if lang == 'ja' else ': ') + use[2 if lang == 'ja' else 1]
                elif not extra and len(en) - len(m[0]) > 20:
                    miss.append(en[:200])
                steps.append(s)
            elif act and steps:
                steps.append(act[2 if lang == 'ja' else 1])
        if skills >= 2:
            return steps, miss
    return [], []
