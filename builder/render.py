# -*- coding: utf-8 -*-
"""읽은 자료 -> 그림 HTML, namu tfd 빌드 항목"""
import os
import re
import html

E = lambda s: html.escape(str(s))
LANGS = ('ko', 'ja')


# ---------------------------------------------------------------- 그림
COL = {'red': '248,113,113', 'yellow': '250,204,21', 'amber': '252,211,77', 'violet': '167,139,250', 'purple': '192,132,252',
       'fuchsia': '232,121,249', 'sky': '56,189,248', 'blue': '96,165,250', 'emerald': '52,211,153'}
CSS = '''*{box-sizing:border-box;margin:0}body{background:#0a0d11;color:#fff;font-family:"Malgun Gothic","Noto Sans CJK KR",sans-serif}
html[lang=ja] body{font-family:"Yu Gothic UI","Meiryo","Noto Sans CJK JP",sans-serif}
#r{display:inline-block;padding:20px;background:#0a0d11}.card{position:relative;background:#141417;border-radius:10px;padding:8px;text-align:center}
.ib{position:relative;height:82px;border-radius:9px;display:flex;align-items:center;justify-content:center}.ib img{max-width:70px;max-height:70px}
.nm{font-weight:700;font-size:16px;line-height:20px;min-height:44px;display:flex;align-items:center;justify-content:center;word-break:keep-all}
.sub{font-size:13px;color:#ffffff80;height:19px;white-space:nowrap;overflow:hidden}.lv{display:inline-block;background:#0007;border:1px solid #2a2b33;border-radius:7px;font-size:14px;color:#ffffffa0;padding:2px 9px;min-height:24px}
.top{display:flex;justify-content:space-between;height:26px;font-weight:700;font-size:16px;color:#34d399}
.tk{position:absolute;left:4px;bottom:4px;display:flex;flex-direction:column-reverse;gap:2px}.tk i{width:14px;height:5px;border-radius:2px;background:#f97316}
.dot{width:10px;height:10px;border-radius:9px;margin:4px auto}'''
SOCK = {'almandine', 'malachite', 'cerulean', 'rutile', 'xantic'}


def mcard(m, lang):
    c = COL.get(m['color'], COL['sky'])
    ticks = ''.join('<i></i>' for _ in range(min(m['level'], 10))) if m['level'] > 1 else ''
    sock = (f'<img src="https://tfdhub.gg/icons/sockets/{m["socket"]}.png" width="20" onerror="this.remove()">'
            if m['socket'].lower() in SOCK else '<span></span>')
    lv = f'레벨 {m["level"]}' if lang == 'ko' else f'レベル {m["level"]}'
    return (f'<div class="card" style="width:150px;border:1px solid rgba({c},.45)"><div class="top"><span>{m["cost"] or ""}</span>{sock}</div>'
            f'<div class="ib" style="background:linear-gradient(rgba({c},.35),transparent)"><img src="{E(m["icon"])}"><div class="tk">{ticks}</div></div>'
            f'<div class="nm">{E(m["name"])}</div><div class="dot" style="background:rgb({c})"></div><div class="sub">{E(m["sub"])}</div>'
            + (f'<div class="lv">{lv}</div>' if m["level"] else '<div style="height:24px"></div>') + '</div>')


def modules_html(mods, lang):
    trig = [m for m in mods if m.get('kind') == 'trigger']
    rest = [m for m in mods if m.get('kind') != 'trigger']
    grid = lambda xs, n: f'<div style="display:grid;grid-template-columns:repeat({n},150px);gap:12px">{"".join(mcard(x, lang) for x in xs)}</div>'
    if trig:
        return f'<div style="display:flex;gap:24px;align-items:center">{grid(trig, 1)}{grid(rest, 6)}</div>'
    return grid(rest, 5)


def gear_html(gear):
    cards = ''.join(f'<div class="card" style="width:320px;display:flex;gap:12px;align-items:center;text-align:left;border:1px solid #fde68a80">'
                    f'<img src="{E(g["icon"])}" width="76" height="76" style="object-fit:contain"><div><div style="font-weight:800;font-size:16px">{E(g["name"])}</div>'
                    f'<div style="font-size:13px;color:#7dd3fc">{E(g["kind"])}</div></div></div>' for g in gear)
    return f'<div style="display:grid;gap:10px">{cards}</div>'


def board_html(b):
    on = set(b['on'])
    cells = {c['key']: c for c in b['cells']}
    tier = {'Tier1': '56,189,248', 'Tier2': '192,132,252', 'Tier3': '250,204,21'}
    out = ''
    for n in b['nodes']:
        x, y = 4 + n['col'] * 34, 4 + n['row'] * 34
        pos = f'position:absolute;left:{x}px;top:{y}px;width:30px;height:30px;border-radius:5px;display:flex;align-items:center;justify-content:center;'
        if n['type'] == 'Hole':
            c = cells.get(n['key'])
            st = 'background:#20293b;border:2px solid #f1f5f9;box-shadow:0 0 9px #e2e8f080' if c else 'background:#12151c;opacity:.6'
            img = f'<img src="{E(c["icon"])}" width="26">' if c else ''
        else:
            lit = n['key'] in on or n['type'] == 'Start'
            col = tier.get(n['tier'], '226,232,240')
            st = (f'background:rgba({col},.22);border:2px solid rgb({col})' if lit else f'background:#070b0e;border:1px solid rgba({col},.18);opacity:.35')
            img = f'<img src="{E(n["icon"])}" width="24">'
        out += f'<div style="{pos}{st}">{img}</div>'
    w = 8 + 34 * (max(n['col'] for n in b['nodes']) + 1)
    h = 8 + 34 * (max(n['row'] for n in b['nodes']) + 1)
    return f'<div style="position:relative;width:{w}px;height:{h}px">{out}</div>'


def tree_html(t):
    """역배열 판: namu tfd 의 다른 빌드와 같은 모양"""
    k = 810 / t['w']
    h = round(t['h'] * k)
    xs = sorted({round(n['x']) for n in t['nodes']})
    ln = ''.join(f'<line x1="{v[0] * k:.1f}" y1="{v[1] * k:.1f}" x2="{v[2] * k:.1f}" y2="{v[3] * k:.1f}" stroke="{"#5ecddc" if on else "#2b3037"}" stroke-width="{2.2 if on else 1.2}"/>'
                 for v, on in sorted(((l['v'], l['on']) for l in t['lines']), key=lambda x: x[1]))
    out = ''
    for n in t['nodes']:
        c = xs.index(round(n['x']))
        ring = '57,169,226' if c == 0 else '230,193,84' if c == len(xs) - 1 else '199,112,223' if c >= 5 else '83,192,231'
        fill = 'radial-gradient(circle,#5bb0d8,#2f7ea6)' if c == 0 else 'radial-gradient(circle,#59d3a0 0,#2a8f68 60%,#1c5f48)'
        st = (f'background:{fill};box-shadow:0 0 0 3px #0a0d11,0 0 0 5px rgba({ring},.95),0 0 16px rgba({ring},.55)' if n['on']
              else f'background:repeating-linear-gradient(135deg,#161b21 0 3px,#0d1014 3px 6px);box-shadow:0 0 0 3px #0a0d11,0 0 0 4px rgba({ring},.4)')
        out += (f'<div style="position:absolute;left:{n["x"] * 8.1 - 20:.1f}px;top:{n["y"] * h / 100 - 20:.1f}px;width:40px;height:40px;border-radius:50%;display:flex;align-items:center;justify-content:center;{st}">'
                f'<img src="{E(n["icon"])}" width="{36 if n["on"] else 34}" height="{36 if n["on"] else 34}" style="border-radius:50%;opacity:{1 if n["on"] else .28}"></div>')
    return f'<div style="position:relative;width:810px;height:{h}px"><svg width="810" height="{h}" style="position:absolute;inset:0">{ln}</svg>{out}</div>'


# ---------------------------------------------------------------- 자료
# 스킬 순서를 글에서 규칙으로 읽는다: (영어 단서, ko, ja). 위에 있을수록 먼저 맞춘다
RULES = [
    (r'resistance reduction|reduces?.{0,20}resistance', '적의 저항을 낮춥니다', '敵の耐性を下げます'),
    (r'(?<!de)buff', '버프를 켭니다', 'バフを発動します'),
    (r'slam|down to the ground', '적을 바닥으로 내리꽂습니다', '敵を地面に叩きつけます'),
    (r'into the air|launch', '적을 공중으로 띄웁니다', '敵を空中に打ち上げます'),
    (r'pull|group enemies|gather', '적을 한곳으로 끌어모읍니다', '敵を1か所に引き寄せます'),
    (r'tough|tyrant|commander|coloss|boss|strong', '폭군·지휘관 같은 강한 적에게 씁니다', 'タイラントや指揮官などの強敵に使います'),
    (r'enter\b|mode\b', '전용 상태로 들어갑니다', '専用の状態に入ります'),
    (r'spam|constant|continu|whenever (?:enemies|there are)', '적이 가까이 있으면 계속 씁니다', '敵が近くにいれば使い続けます'),
    (r'whenever.{0,20}available|on cooldown', '쓸 수 있을 때마다 씁니다', '使えるたびに使います'),
    (r'sweep|wipe|clear|area|pack', '무리를 정리할 때 씁니다', '群れの処理に使います'),
]


def skill_order(text, lang):
    """작성자 가이드의 "Skill Rotation" 아래 첫 묶음에서 스킬 번호와 쓰임을 읽는다. 확실하지 않으면 빈 목록"""
    import re
    lines = [x.strip() for x in str(text or '').split('\n')]
    start = next((i for i, x in enumerate(lines) if len(x) < 70 and re.search(r'rotation|skill order|스킬 순서', x, re.I)), None)
    if start is None:
        return []
    group, best = [], []
    for x in lines[start + 1:start + 40] + ['']:
        en = x.rsplit(' / ', 1)[-1]
        m = re.search(r'(?:skill|comp[ée]tence)\s*#?\s*([1-5])\b', en, re.I) or re.search(r'(?:skill|comp[ée]tence)\s*#?\s*([1-5])\b', x, re.I)
        if m and m.start() < 60:
            group.append((m[1], en))
        elif not x or not m:
            if len(group) >= 2:
                best = group
                break
            group = []
    ja, out = lang == 'ja', []
    for n, en in best:
        rule = next((r for r in RULES if re.search(r[0], en, re.I)), None)
        out.append((f'スキル{n}' if ja else f'{n}번 스킬') + ((('：' if ja else ': ') + rule[2 if ja else 1]) if rule else ''))
    return out


def gear_rows(d, lang):
    """리액터·외장 부품의 고른 옵션과 세트 효과"""
    ja, go = lang == 'ja', d.get('gearOptions')
    if not go:
        return []
    T = lambda k, j: j if ja else k
    sep = T(', ', '、')

    def one(o):
        v = o['value']
        if not isinstance(v, (int, float)):
            return o['label']
        pct = o['op'] in ('Ratio', 'Percent', 'Multiply')
        n = f'{round(v * 100, 2):g}%' if pct else f'{round(v, 3):,}'
        return f"{o['label']} {'+' if v > 0 else ''}{n}" + ({'Ratio': '[+]', 'Percent': '[x]', 'Multiply': '[x]'}.get(o['op'], ''))
    rows = [[T('리액터 옵션', 'リアクターのオプション'), sep.join(map(one, go['reactor']))]] if go['reactor'] else []
    cores = [sep.join(map(one, p['core'])) for p in go['parts']]
    same = len(cores) == 4 and cores[0] and len(set(cores)) == 1  # 네 부품의 코어가 같으면 한 줄로
    names = T(['보조 전원', '센서', '메모리', '처리 장치'], ['補助電源', 'センサー', 'メモリー', '処理装置'])
    for nm, p, c in zip(names, go['parts'], cores):
        t = sep.join(map(one, p['sub'])) + ('' if same or not c else T(' / 코어: ', ' / コア：') + c)
        if t:
            rows.append([nm + T(' 옵션', 'のオプション'), t])
    if same:
        rows.append([T('코어 (네 부품 공통)', 'コア（4部位共通）'), cores[0]])
    count, seen = {}, set()
    for s in go['sets']:
        for nm in {x['name'] for x in s}:
            count[nm] = count.get(nm, 0) + 1
    for s in go['sets']:
        for x in s:
            if x['name'] and x['effect'] and count[x['name']] >= x['count'] and (x['name'], x['count']) not in seen:
                seen.add((x['name'], x['count']))
                rows.append([f"{x['name']} {x['count']}{T('세트', 'セット')}", x['effect']])
    return rows


def ancestor_block(ds, names, titles, lang):
    """선각자 옵션 순위. ds: 빌드별 자료, names: 선각자 모듈 이름"""
    T = lambda k, j: j if lang == 'ja' else k
    num = lambda v: f'{v:g}'
    val = lambda o: f"{'+' if o['value'] > 0 else ''}{num(o['value'])}{o['suffix']}{o['op']}"

    def detail(o):
        r = f"{num(o['min'])}~{num(o['max'])}{o['suffix']}" if o['min'] is not None and o['max'] is not None else ''
        g = ' '.join(x for x in (o['grade'], r) if x)
        return val(o) + (f' ({g})' if g else '')
    picks = []
    for d, nm in zip(ds, names):
        xs = d.get('ancestors') or []
        picks.append(next((a for a in xs if a['name'] == nm), xs[0] if len(xs) == 1 else None) if nm else None)
    if not any(picks):  # 옵션을 적지 않은 빌드는 모듈 이름만
        return {'title': T('선각자 모듈', '先駆者モジュール'), 'head': [T('빌드', 'ビルド'), T('모듈', 'モジュール')],
                'rows': [[str(i + 1), a or '-'] for i, a in enumerate(names)], 'note': '', 'auto': ''}
    good = [[o for o in p['options'] if not o['penalty']] if p else [] for p in picks]
    bad = [[o for o in p['options'] if o['penalty']] if p else [] for p in picks]
    pen = lambda b: T('페널티: ', 'ペナルティ：') + T(', ', '、').join(f"{o['label']} {detail(o)}" for o in b) + T('.', '。') if b else ''
    if len(ds) == 1:
        head = [T('순위', '順位'), T('옵션', 'オプション'), T('수치', '数値')]
        rows = [[str(i + 1), o['label'], detail(o)] for i, o in enumerate(good[0])]
        title, auto = T('선각자 옵션 순위: ', '先駆者オプションの順位：') + names[0], pen(bad[0])
    else:
        head = [T('순위', '順位'), *titles]
        rows = [[T('모듈', 'モジュール'), *(n or '-' for n in names)]]
        rows += [[str(i + 1), *(f"{g[i]['label']}{T(': ', '：')}{detail(g[i])}" if i < len(g) else '-' for g in good)] for i in range(max(map(len, good)))]
        title, auto = T('선각자 옵션 순위', '先駆者オプションの順位'), ' '.join(f'{i + 1}. {pen(b)}' for i, b in enumerate(bad) if b)
    return {'title': title, 'head': head, 'rows': rows, 'note': auto, 'auto': auto}


USES = [(r'\bgun(?:ner|ning|s|play)?\b|\bweapon\b', '총기', '銃撃'), (r'\bmob(?:s|bing|ber)?\b|\bfarm(?:ing)?\b|몹', '몹몰이', '雑魚処理'),
        (r'\bonslaught\b|격돌|激突', '격돌', '激突'), (r'\bboss(?:es|ing|er)?\b|보스|ボス', '보스전', 'ボス戦')]


def build_name(d, page, lang):
    """목록에서 구분되는 이름: 초월 모듈 + 용도(원제목에서) + 작성자. 예: 위험한 거리 총기 몹몰이 빌드 (작성자)"""
    ja = lang == 'ja'
    kind = lambda k: next((m['name'] for m in d['modules'] if m.get('kind') == k), '')
    use = [(u[2] if ja else u[1]) for u in USES if re.search(u[0], page, re.I)]
    gun = use.pop(0) if use and use[0] in ('총기', '銃撃') else ''
    what = ' '.join(x for x in (kind('transcendent') or ('超越なし' if ja else '노초월'), gun, ('・' if ja else '·').join(use)) if x)
    return f"{what}{'ビルド' if ja else ' 빌드'} ({d['author']})"


async def make_entry(bid, data, links, painter, imgdir, gv_date):
    os.makedirs(imgdir, exist_ok=True)
    rel = lambda n: f'img/{bid}/{n}.jpg'
    path = lambda n: os.path.join(imgdir, n + '.jpg')
    first = data[0]['ko']
    await painter.save(f'<div style="width:300px;height:300px;background:#141a26;display:flex;align-items:center;justify-content:center">'
                 f'<img src="{E(first["face"])}" style="width:300px;height:300px;object-fit:cover"></div>', 'ko', path('face'))
    entry = {'id': bid}
    for lang in LANGS:
        ja = lang == 'ja'
        T = lambda k, j: j if ja else k
        p = 'j' if ja else ''
        name = first['name'] if not ja else data[0]['ja']['name']
        builds, weapons, gears, boards, cells, invs, anc, trees = [], [], [], [], [], [], [], []
        for i, (d, link) in enumerate(zip(data, links)):
            d = d[lang]
            n = i + 1
            num = f'{n}. ' if len(data) > 1 else ''
            url = f"https://tfdhub.gg/{lang}/{link['path']}"
            await painter.save(modules_html(d['modules'], lang), lang, path(f'{p}m{n}'))
            trig = next((m['name'] for m in d['modules'] if m.get('kind') == 'trigger'), '')
            trans = next((m['name'] for m in d['modules'] if m.get('kind') == 'transcendent'), '')
            title = build_name(d, data[i]['ko'].get('title', ''), lang)
            note = ' / '.join(x for x in [trans and T('초월 모듈: ', '超越モジュール: ') + trans, trig and T('트리거: ', 'トリガー: ') + trig] if x)
            builds.append({'name': title, 'patch': d['patch'] + T(' 패치', 'パッチ') if d['patch'] else T('패치 버전 표기 없음', 'パッチ表記なし'), 'image': rel(f'{p}m{n}'), 'note': note,
                           'credit': f"{d['author']} (TFD Hub)", 'url': url, 'tags': d['tags']})
            order = skill_order(data[i]['ko'].get('rawText'), lang)
            if order:
                builds[-1].update(order=order, orderAuto=True)
            # 선각자 모듈은 레벨이 없는 일반 칸이고 자리는 빌드마다 다르다
            nolv = [m['name'] for m in d['modules'] if not m['level'] and m.get('kind') == 'normal']
            anc.append(next((x for x in nolv if x.endswith(('결의', '決意'))), nolv[-1] if nolv else ''))

            if d['gear']:
                await painter.save(gear_html(d['gear']), lang, path(f'{p}gear{n}'))
                rows = [[T('리액터', 'リアクター'), d['gear'][0]['name']], [T('악세사리', 'アクセサリー'), ', '.join(g['name'] for g in d['gear'][1:])]]
                rows += [[k, v] for k, v in zip([T('조력자', 'サポーター'), T('그래플링', 'グラップリング')], d['extra']) if v]
                rows += gear_rows(d, lang)
                gears.append({'title': T('리액터·악세사리', 'リアクター・アクセサリー'), 'image': rel(f'{p}gear{n}'), 'tables': [{'title': title, 'rows': rows}]})
            else:
                gears.append(None)

            w = d['weapon']
            if w:
                await painter.save(modules_html(w['modules'], lang), lang, path(f'{p}w{n}'))
                weapons.append({'title': T('무기 모듈: ', '武器モジュール: ') + (w['name'] or w['title']), 'image': rel(f'{p}w{n}'),
                                'rows': w['rows'], 'credit': f"{w['author']} ({w['patch']})", 'url': w['url']})
            else:
                weapons.append(None)

            b = d['board']
            if b:
                await painter.save(board_html(b), lang, path(f'{p}a{n}'))
                boards.append({'name': num + title, 'image': rel(f'{p}a{n}'),
                               'note': T('변이 세포: ', '変異細胞: ') + (', '.join(c['name'] for c in b['cells']) or T('없음', 'なし'))})
                for c in b['cells']:
                    if [c['name'], c['desc']] not in cells:
                        cells.append([c['name'], c['desc']])
            else:
                boards.append({'name': num + title, 'note': T('조율판 없음', '調律なし')})
            invs.append(d['inversion'])
            if d.get('tree') and not ja:  # 글자가 없어 두 언어가 같은 그림을 쓴다
                await painter.save(tree_html(d['tree']), lang, path(f'i{n}'))
            trees.append({'image': rel(f'i{n}')} if data[i]['ko'].get('tree') else {})

        cols = max((len(x) for x in invs), default=0)
        cell = lambda inv, r: f"{inv[r][0]}{T(': ', '：')}{inv[r][1]}" if r < len(inv) else '-'
        patches = '·'.join(sorted({data[i]['ko']['patch'] or T('버전 표기 없음', '不明') for i in range(len(data))}, reverse=True))
        doc = {
            'lang': lang,
            'title': T(f'{name} 간단 세팅', f'{name} 簡単ビルド'),
            'subtitle': T(f'퍼스트 디센던트 · TFD Hub 빌드 ({patches} 패치 작성) · {gv_date} 정리', f'The First Descendant · TFD Hubのビルド（{patches}パッチ作成）· {gv_date}作成'),
            'lead': T('빌드를 고르세요.', 'ビルドを選んでください。'),
            'labels': T({'order': '스킬 순서', 'source': '출처', 'out': '빼는 모듈', 'in': '넣는 모듈'}, {'order': 'スキル順', 'source': '出典', 'out': '外すモジュール', 'in': '入れるモジュール'}),
            'builds': builds,
            'portrait': f'img/{bid}/face.jpg',
            'sources': [{'text': T(f'{i + 1}번 빌드', f'{i + 1}番ビルド'), 'url': x['url']} for i, x in enumerate(builds)],
            'ancestor': ancestor_block([x[lang] for x in data], anc, [b['name'] for b in builds], lang),
            'arche': {'title': T('아르케 조율', 'アルケー調律'), 'note': '', 'boards': boards, 'cells_title': T('변이 세포 효과', '変異細胞の効果'), 'cells': cells},
            'weapons': weapons, 'gears': gears,
        }
        if all(weapons):
            doc['weapon'] = weapons[0]
        if all(gears):
            doc['gear'] = gears[0]
        if cols:
            doc['inversion'] = {'title': T('역배열', '逆配列'), 'note': '', 'boards': [{'name': (f'{i + 1}. ' if len(data) > 1 else '') + b['name'], **trees[i]} for i, b in enumerate(builds)],
                                'head': [T('열', '列')] + [b['name'] for b in builds],
                                'rows': [[str(r + 1)] + [cell(x, r) for x in invs] for r in range(cols)]}
        entry[lang] = doc
    entry['use'] = [{'inv': i} for i in range(len(data))]
    return entry
