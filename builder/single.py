# -*- coding: utf-8 -*-
"""중복 실행 막기 (Windows). 이미 켜져 있으면 그 창을 앞으로 가져오고 True 를 돌려준다."""
import os, time

NAME, TITLE = 'Local\\TFDBuildMaker-single', 'TFD 빌드 만들기'
_keep = []  # 프로그램이 끝날 때까지 쥐고 있는다


def already_running(name=NAME, title=TITLE, wait=20):
    if os.name != 'nt':
        return False
    import ctypes
    from ctypes import wintypes as w
    k, u = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('user32', use_last_error=True)
    k.CreateMutexW.restype, k.CreateMutexW.argtypes = w.HANDLE, [w.LPVOID, w.BOOL, w.LPCWSTR]
    u.FindWindowW.restype, u.FindWindowW.argtypes = w.HWND, [w.LPCWSTR, w.LPCWSTR]
    for f in (u.IsIconic, u.SetForegroundWindow, u.IsWindowVisible):
        f.argtypes = [w.HWND]
    u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
    ctypes.set_last_error(0)
    h = k.CreateMutexW(None, False, name)
    _keep.append(h)
    if ctypes.get_last_error() != 183:  # ERROR_ALREADY_EXISTS 가 아니면 처음 켠 것
        return False
    end = time.time() + wait  # 먼저 켠 쪽이 아직 뜨는 중일 수 있다
    while time.time() < end:
        win = u.FindWindowW(None, title)
        if win and u.IsWindowVisible(win):
            if u.IsIconic(win):
                u.ShowWindow(win, 9)
            u.SetForegroundWindow(win)
            return True
        time.sleep(.5)
    return False  # 창 없이 프로세스만 남은 경우에는 새로 켠다
