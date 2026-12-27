# -*- coding: utf-8 -*-
"""exe 만들기 (Windows). 기능 파일은 묶지 않고 code 폴더에 자료로 넣어, 업데이트한 파일이 대신 쓰일 수 있게 한다"""
import json, sys
from pathlib import Path
import PyInstaller.__main__
H = Path(__file__).resolve().parent
own = ['app', 'guide', 'patterns', 'render', 'single', 'store', 'terms', 'upload']
# 나중 버전이 쓸 수 있게 표준 라이브러리도 넉넉히 넣는다
std = [m for m in sys.stdlib_module_names if not m.startswith('_') and m not in
       ('antigravity', 'this', 'idlelib', 'tkinter', 'turtle', 'turtledemo', 'lib2to3', 'ensurepip', 'test')]
import importlib.util
std = [m for m in std if importlib.util.find_spec(m)]
a = ['--noconfirm', '--onefile', '--windowed', '--name', 'TFDBuildMaker', '--paths', str(H), '--icon', str(H / 'assets/icon.ico'),
     '--collect-all', 'playwright', '--collect-all', 'cryptography', '--collect-submodules', 'concurrent', '--collect-submodules', 'urllib',
     '--collect-submodules', 'ctypes', '--collect-submodules', 'email', '--collect-submodules', 'xml', '--hidden-import', '_cffi_backend',
     '--hidden-import', 'playwright.async_api']
for m in own: a += ['--exclude-module', m]
for m in std: a += ['--hidden-import', m]
for f in ['update.json', *json.loads((H / 'update.json').read_text(encoding='utf-8'))['files']]:
    a += ['--add-data', f"{H / f};{(Path('code') / f).parent.as_posix()}"]
PyInstaller.__main__.run(a + [str(H / 'launcher.py')])
