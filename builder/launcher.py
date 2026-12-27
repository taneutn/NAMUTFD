# -*- coding: utf-8 -*-
"""exe 껍데기: 가장 새 코드를 골라 켠다. 기능은 전부 app.py 쪽에 있다."""
import os, sys, traceback
from pathlib import Path
import updater

BUNDLED = Path(getattr(sys, '_MEIPASS', Path(__file__).parent)) / ('code' if getattr(sys, 'frozen', False) else '')


def main():
    code, note = updater.best(BUNDLED), ''
    if '--no-update' not in sys.argv:
        try:
            new = updater.fetch(code)
            if new == 'exe':
                note = 'exe'
            elif new:
                code = new
        except Exception as e:  # 인터넷이 없거나 받지 못하면 지금 것으로 켠다
            note = f'{type(e).__name__}: {e}'
    os.environ['TFD_UPDATE_NOTE'] = note
    if code != BUNDLED:
        (code / 'starting').write_text('', encoding='utf-8')
    sys.path.insert(0, str(code))
    try:
        import app
    except Exception:
        if code == BUNDLED:
            raise
        (code / 'failed').write_text(traceback.format_exc(), encoding='utf-8')
        for m in [m for m, v in list(sys.modules.items()) if str(getattr(v, '__file__', '') or '').startswith(str(code))]:
            del sys.modules[m]
        sys.path[0] = str(BUNDLED)
        import app
    app.run([a for a in sys.argv[1:] if a != '--no-update'])


if __name__ == '__main__':
    main()
