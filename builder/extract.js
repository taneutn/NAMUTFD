async (opt) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const NX = 'img[src*="/static/tfd/img/"]';
  const hash = i => i.src.split('/').pop().split('?')[0].replace('.png', '');
  const lines = e => (e ? e.innerText : '').split('\n').map(s => s.trim()).filter(Boolean);
  const sections = () => [...document.querySelectorAll('main section')];
  const sec = re => sections().filter(s => re.test(s.innerText.trim())).pop();
  const card = (img, root, sel) => { let c = img; while (c.parentElement && c.parentElement !== root && c.parentElement.querySelectorAll(sel).length === 1) c = c.parentElement; return c; };
  const color = e => (e.innerHTML.match(/rounded-full bg-(red|yellow|amber|violet|purple|fuchsia|sky|blue|emerald)-\d00/) || [, 'sky'])[1];
  const level = e => +((e.innerText.match(/(?:레벨|レベル|LEVEL|Lv\.?)\s*(\d+)/i) || [])[1] || 0);
  const mod = (e, wrap) => {
    const t = lines(e).filter(s => !/^(?:레벨|レベル|LEVEL|Lv)/i.test(s));
    const cost = /^\d+$/.test(t[0]) ? +t.shift() : 0;
    const icon = e.querySelector(NX);
    const sock = [...e.querySelectorAll('img')].map(i => (i.src.match(/(almandine|malachite|cerulean|rutile|xantic)/i) || [])[1]).find(Boolean) || '';
    return { icon: icon ? icon.src : '', name: t[0] || '', sub: t[1] || '', cost, level: level(wrap || e), color: color(e), socket: sock };
  };
  const out = { url: location.href, title: (document.querySelector('h1') || {}).innerText || '' };
  const head = sections()[0];
  out.patch = (head.innerText.match(/(?:패치|업데이트|パッチ|アップデート|更新|Patch|Update)\s*[:：]?\s*v?(\d+\.\d+\.\d+[a-z]?)/i) || head.innerText.match(/(?:^|\s)v?(\d+\.\d+\.\d+[a-z]?)(?=\s|$)/) || [])[1] || '';
  const hl = lines(head);
  const by = hl.findIndex(s => / - (제작자|制作者|作成者|作者)/.test(s) || / - .*(by|BY)$/.test(s));
  out.name = by >= 0 ? hl[by].split(' - ')[0].trim() : '';
  out.author = by >= 0 ? (hl[by + 1] || '') : '';
  // 태그: 접힌 것까지 페이지 자료에서 읽는다
  const tm = [...document.scripts].map(x => x.textContent).join('').replace(/\\+"/g, '"').match(/"tags":(\[\{"value".*?\}\])/);
  try { out.tags = tm ? JSON.parse(tm[1]).map(t => t.label).filter(Boolean) : []; } catch { out.tags = []; }
  // 모듈 구성이 여러 개일 수 있다. 자료 안에서 구성이 시작하는 자리
  const un = [...document.scripts].map(x => x.textContent).join('').replace(/\\+"/g, '"'), AK = '"ancestorStatSelection":{';
  const parts = [...un.matchAll(/\{"id":"([^"]{1,60})","name":(null|"[^"]*"),"slots":\[/g)].map(m => ({ id: m[1], name: m[2] === 'null' ? '' : m[2].slice(1, -1), at: m.index }));
  // 선각자 모듈 옵션: 이름, 수치, 최소~최대, 등급, 페널티가 구성마다 순서대로 들어 있다
  const ancestors = [];
  for (let i = un.indexOf(AK); i >= 0; i = un.indexOf(AK, i + 9)) {
    const st = i + AK.length - 1; let d = 0, k = st;
    for (; k < Math.min(un.length, st + 20000); k++) { if (un[k] === '{') d++; else if (un[k] === '}' && !--d) break; }
    try {
      const nm = [...un.slice(Math.max(0, i - 6000), i).matchAll(/"module":\{"id":"\d+","name":"([^"]*)"/g)].pop();
      ancestors.push({ setup: Math.max(0, parts.filter(p => p.at < i).length - 1), name: nm ? nm[1] : '', options: JSON.parse(un.slice(st, k + 1)).options.map(o => ({ label: o.label, value: o.value, min: o.min, max: o.max, suffix: o.suffix || '', grade: o.gradeLabel || '', op: o.operatorType === 'multiply' ? '[x]' : '[+]', penalty: o.group === 'penalty' })) });
    } catch { }
  }
  // 장비 옵션: 리액터, 외장 부품 네 개의 고른 옵션과 세트 효과 (페이지 자료의 순서: 보조 전원, 센서, 메모리, 처리 장치)
  const arr = (key, nth) => {
    let i = -1; for (let n = 0; n <= nth; n++) { i = un.indexOf('"' + key + '":[', i + 1); if (i < 0) return []; }
    const st = i + key.length + 3; let d = 0, k = st;
    for (; k < Math.min(un.length, st + 60000); k++) { if (un[k] === '[') d++; else if (un[k] === ']' && !--d) break; }
    // 글 속의 줄바꿈 표시는 칸으로, 나머지 역슬래시는 없앤다
    try { return JSON.parse(un.slice(st, k + 1).replace(/\\+[nt]/g, ' ').replace(/\\+/g, '')); } catch { return []; }
  };
  // 조력자 능력, 그래플링 유닛, 작성자 메모
  const box = key => { const i = un.indexOf(key); if (i < 0) return ''; const st = un.indexOf('{', i); let d = 0, k = st; for (; k < Math.min(un.length, st + 60000); k++) { if (un[k] === '{') d++; else if (un[k] === '}' && !--d) break; } return un.slice(st, k + 1); };
  out.fellow = null; out.grapple = []; out.notes = {};
  try { const f = JSON.parse(box('"fellow":{"id"').replace(/\\+[nt]/g, ' ').replace(/\\+/g, '')); out.fellow = { name: f.name || '', level: f.level, desc: f.passive?.description || '', stats: (f.passive?.stats || []).map(x => ({ label: x.label, value: String(x.value) })) }; } catch { }
  try { out.grapple = JSON.parse(box('"grapplingHook":{"level"')).setups.filter(x => x.unitIds.some(Boolean)).map(x => ({ name: x.name || '', type: x.maneuverTypeId, units: x.unitIds })); } catch { }
  for (const m of box('"sectionNotes":{"').matchAll(/"([a-zA-Z]+)":"([\s\S]*?)"(?=,"[a-zA-Z]+":"|\}$)/g)) out.notes[m[1]] = m[2].replace(/\\+n/g, '\n').replace(/\\+/g, '').trim();
  out.updated = (un.match(/"dateModified":"([^"]+)"/) || [])[1] || '';   // 원본을 마지막으로 고친 때
  out.rawText = document.querySelector('main').innerText;   // 원문 전체 (작성자 가이드 포함)
  const face = head.querySelector(NX); out.face = face ? face.src : '';

  if (opt.mode === 'weapon') {
    const s = sec(/^(모듈|モジュール|modules?)\s*\n/i);
    out.modules = s ? [...s.querySelectorAll(NX)].map(i => mod(card(i, s, NX))) : [];
    out.abilities = sections().filter(s => /^(보조 능력|초월 능력|sub[- ]abilit|transcendent abilit)/i.test(s.innerText.trim())).map(lines);
    return out;
  }

  const slots = () => {
    const seen = new Set(), res = [];
    for (const e of document.querySelectorAll('[data-descendant-slot-kind]')) {
      const k = e.dataset.descendantSlotKind + e.dataset.descendantSlotIndex;
      if (seen.has(k) || !e.offsetParent) continue; seen.add(k);
      res.push({ kind: e.dataset.descendantSlotKind, index: +e.dataset.descendantSlotIndex, ...mod(e, e.parentElement) });
    }
    return res.sort((a, b) => (a.kind === 'trigger' ? -1 : a.index) - (b.kind === 'trigger' ? -1 : b.index));
  };
  // 누른 뒤 내용이 바뀔 때까지 기다린다 (두 구성이 똑같을 수도 있어 끝없이 기다리지는 않는다)
  const press = async (b, look) => { const was = look(); b.click(); for (let n = 0; n < 12; n++) { await sleep(200); if (look() !== was) break; } await sleep(500); };
  const slotText = () => [...document.querySelectorAll('[data-descendant-slot-kind]')].map(e => e.innerText).join();
  const isTab = b => /^\d+\s*\n/.test(b.innerText.trim()) && !b.querySelector(NX) && !b.closest('[data-descendant-slot-kind]');
  const ms = sections().find(s => s.querySelector('[data-descendant-slot-kind]') && [...s.querySelectorAll('button')].some(isTab));
  const tabs = () => ms ? [...ms.querySelectorAll('button')].filter(isTab) : [];
  const count = parts.length > 1 && tabs().length === parts.length ? parts.length : 1;
  out.setups = [];
  for (let n = 0; n < count; n++) {
    if (n) await press(tabs()[n], slotText);
    out.setups.push({ id: parts[n]?.id || 'main', name: parts[n]?.name || '', modules: slots(), ancestors: ancestors.filter(a => a.setup === n).map(({ setup, ...a }) => a) });
  }
  if (count > 1) await press(tabs()[0], slotText);
  out.setupTotal = Math.max(1, parts.length);   // 못 읽은 구성이 있으면 알릴 수 있게
  out.modules = out.setups[0].modules;

  // 무기 빌드 칸의 링크만 쓴다. "이 제작자의 다른 빌드", "인기 빌드" 칸에도 같은 모양의 링크가 숨어 있다
  const isW = a => /^\/(ko|ja|en)\/[0-9a-f]{8}\/[^/]+\/[^/]+$/.test(a.getAttribute('href'));
  const ws = sections().find(s => /^(무기 빌드|武器ビルド|weapon builds?)\s*\n/i.test(s.innerText.trim()));
  out.weaponLinks = []; out.weapons = [];
  for (const a of (ws || document.querySelector('main')).querySelectorAll('a[href]')) {
    const h = a.getAttribute('href');
    if (!isW(a) || !a.offsetParent || out.weaponLinks.includes(h)) continue;
    out.weaponLinks.push(h);
  }
  // 무기 칸은 "무기 2 / 빌드 제목 / 무기 이름 - 작성자" 순서다
  const wt = ws ? lines(ws) : [];
  wt.forEach((x, i) => {
    if (!/^(무기|武器|weapon)\s*\d+$/i.test(x)) return;
    const t = wt[i + 2] || '', k = t.lastIndexOf(' - ');
    if (k > 0) out.weapons.push({ name: t.slice(0, k), author: t.slice(k + 3) });
  });

  const g = sections().find(s => /^(반응로|reactor|リアクター)\s*\n/i.test(s.innerText.trim()));
  out.gear = []; out.extra = [];
  if (g) {
    for (const i of g.querySelectorAll(NX)) {
      const t = lines(card(i, g, NX)).filter(s => !/^\d+$/.test(s) && !/^(반응로|외장 부품|메모|reactor|external components?|note)$/i.test(s));
      out.gear.push({ icon: i.src, name: t[0] || '', kind: t[1] || '' });
    }
    const t = lines(g);
    const after = re => { const i = t.findIndex(s => re.test(s)); return i >= 0 ? t[i + 1] || '' : ''; };
    out.extra = [after(/^(조력자|fellow)$/i), after(/^(그래플링 훅|grappling hook)$/i)];
  }

  const pickOpt = o => ({ label: o.label || '', value: o.value, op: o.operatorType || '' });
  out.gearOptions = out.gear.length ? {
    reactor: arr('selectedStatOptions', 0).map(pickOpt),
    parts: out.gear.length > 1 ? [0, 1, 2, 3].map(n => ({ sub: arr('selectedSubStats', n).map(pickOpt), core: arr('selectedCoreOptions', n).map(pickOpt) })) : [],
    sets: [0, 1, 2, 3].map(n => arr('setOptions', n).map(s => ({ name: s.setOption || '', count: +s.setCount || 0, effect: s.effect || '' }))),
  } : null;

  // 아르케 조율: 판 자료는 사이트가 받아 온 JSON, 찍은 칸은 화면에서 읽는다. 여러 벌이면 하나씩 눌러 읽는다
  out.boards = []; out.inversions = [];
  const a = sections().find(s => /^(아르케 조율|arche tuning|アルケー?調律)/i.test(s.innerText.trim()));
  const sets = max => a ? [...a.querySelectorAll('button')].filter(b => { const m = b.textContent.trim().match(/(\d+)\s*\/\s*(\d+)$/); return m && (max === 8 ? +m[2] <= 8 : +m[2] > 8); }) : [];
  const label = b => b ? (b.title || b.textContent.trim().replace(/\s*\d+\s*\/\s*\d+$/, '')).trim() : '';
  const u = performance.getEntriesByType('resource').map(e => e.name).filter(n => n.includes('/api/tfd/arche-tuning/')).pop();
  if (u) {
    const item = (await (await fetch(u)).json()).item;
    const lang = opt.lang;
    const L = o => (o && (o[lang] || o.ko || o.en)) || '';
    const lit = () => [...document.querySelectorAll('button[data-arche-node-trigger]')].filter(b => b.querySelector('img.opacity-100')).map(b => b.getAttribute('data-arche-node-key'));
    const read = name => {
      const cells = [];
      for (const b of document.querySelectorAll('button[aria-label="변이 세포 슬롯"], button[data-arche-node-key]')) {
        if (!b.className.includes('border-white/95')) continue;
        const key = b.getAttribute('data-arche-node-key'), imgs = [...b.querySelectorAll('img')].map(i => i.src);
        const m = item.mutantCells.find(m => imgs.includes(m.imageUrl));
        if (m && !cells.some(x => x.key === key)) cells.push({ key, name: L(m.name), desc: L(m.description), icon: m.imageUrl });
      }
      return {
        name, on: [...new Set(lit())], cells,
        nodes: item.nodes.map(n => ({ key: `${n.nodeId}:${n.positionRow}:${n.positionColumn}`, row: +n.positionRow, col: +n.positionColumn, name: n.nodeName, type: n.nodeType, tier: n.tierId, icon: n.nodeImageUrl })),
      };
    };
    const N = Math.max(1, sets(40).length);
    for (let n = 0; n < N; n++) {
      if (n) await press(sets(40)[n], () => lit().join());
      out.boards.push(read(label(sets(40)[n])));
    }
  }

  // 역배열: 탭을 누르고 판 그림 자료와 1~8열을 하나씩 눌러 설명을 읽는다
  if (a) {
    const tab = [...a.querySelectorAll('button')][1];
    if (tab) { tab.click(); await sleep(1500); }
    const items = () => [...a.querySelectorAll('button[data-inversion-effect-detail]')].filter(b => /^\d+\./.test(b.innerText.trim()));
    const lit = () => [...a.querySelectorAll('[data-inversion-node]')].filter(b => b.dataset.state === 'active').map(b => b.style.left + b.style.top).join() + items().map(b => b.innerText).join();
    const N = Math.max(1, sets(8).length);
    for (let s = 0; s < N; s++) {
      if (s) await press(sets(8)[s], lit);
      const one = { name: label(sets(8)[s]), tree: null, rows: [] };
      const nodes = [...a.querySelectorAll('[data-inversion-node]')].map(b => ({ x: parseFloat(b.style.left), y: parseFloat(b.style.top), on: b.dataset.state === 'active', icon: (b.querySelector('img') || {}).src || '' }));
      const svg = [...a.querySelectorAll('svg')].sort((p, q) => q.querySelectorAll('line').length - p.querySelectorAll('line').length)[0];   // 아이콘이 아니라 선이 가장 많은 판
      if (nodes.some(n => n.on) && svg && svg.querySelectorAll('line').length > 8) {
        const [, , W, H] = svg.getAttribute('viewBox').split(/\s+/).map(Number);
        const at = (x, y) => nodes.find(n => Math.abs(n.x - x / W * 100) < 1 && Math.abs(n.y - y / H * 100) < 1);
        one.tree = { w: W, h: H, nodes, lines: [...svg.querySelectorAll('line')].map(l => { const v = ['x1', 'y1', 'x2', 'y2'].map(k => +l.getAttribute(k)); const p = at(v[0], v[1]), q = at(v[2], v[3]); return { v, on: !!(p && q && p.on && q.on) }; }) };
      }
      for (let k = 0; k < items().length; k++) {
        const b = items()[k]; const name = b.innerText.trim().replace(/^\d+\.\s*/, '');
        b.click();
        let desc = '';
        for (let w = 0; w < 25 && !desc; w++) {
          await sleep(200);
          if (b.getAttribute('aria-pressed') !== 'true') continue;
          const t = lines(a);
          const i = t.findIndex((x, n) => x === name && /·/.test(t[n + 2] || ''));
          if (i < 0) continue;
          const rest = t.slice(i + 3); const end = rest.findIndex(x => /^1\.\s/.test(x));
          desc = rest.slice(0, end < 0 ? rest.length : end).filter(x => !/[:：]\s*\d+$/.test(x)).join(' ');
        }
        one.rows.push([name, desc]);
      }
      if (one.rows.length || one.tree) out.inversions.push(one);
    }
  }
  return out;
}
