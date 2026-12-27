"""update.json 만들기: 파일을 고친 뒤 app.py 의 VERSION 을 올리고 python3 publish.py → 커밋·푸시하면 켤 때 자동으로 받는다"""
import hashlib, json, re
from pathlib import Path
H = Path(__file__).parent
FILES = ['app.py', 'extract.js', 'guide.py', 'patterns.py', 'render.py', 'single.py', 'store.py', 'terms.py', 'ui.html', 'upload.py',
         'assets/font.woff2', 'assets/glossary.json', 'assets/grapple.json', 'assets/icon.png', 'assets/orbitron.woff2', 'assets/patterns.csv']
v = re.search(r"^VERSION = '([\d.]+)'", (H / 'app.py').read_text(encoding='utf-8'), re.M)[1]
(H / 'update.json').write_text(json.dumps({'version': v, 'needs': 1, 'files': {f: hashlib.sha256((H / f).read_bytes()).hexdigest() for f in FILES}}, indent=1), encoding='utf-8')
print(v, len(FILES))
