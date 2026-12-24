import ctypes
import time
from ctypes import wintypes

ERROR_ALREADY_EXISTS = 183
SW_RESTORE = 9
WM_CLOSE = 0x0010

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

EnumWindows = user32.EnumWindows
EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
EnumWindows.restype = wintypes.BOOL

GetWindowTextW = user32.GetWindowTextW
GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
GetWindowTextW.restype = ctypes.c_int

IsWindowVisible = user32.IsWindowVisible
IsWindowVisible.argtypes = [wintypes.HWND]
IsWindowVisible.restype = wintypes.BOOL

ShowWindow = user32.ShowWindow
ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
ShowWindow.restype = wintypes.BOOL

SetForegroundWindow = user32.SetForegroundWindow
SetForegroundWindow.argtypes = [wintypes.HWND]
SetForegroundWindow.restype = wintypes.BOOL

GetLastError = kernel32.GetLastError

CreateMutexW = kernel32.CreateMutexW
CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
CreateMutexW.restype = wintypes.HANDLE

CloseHandle = kernel32.CloseHandle
CloseHandle.argtypes = [wintypes.HANDLE]
CloseHandle.restype = wintypes.BOOL

PostMessageW = user32.PostMessageW
PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
PostMessageW.restype = wintypes.BOOL


def _enum_top_windows():
    """Yield (hwnd, title) pairs for visible top-level windows."""
    results = []

    @WNDENUMPROC
    def _callback(hwnd, lparam):
        if IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(512)
            GetWindowTextW(hwnd, buf, 512)
            title = buf.value
            if title:
                results.append((hwnd, title))
        return True  # continue enumeration

    EnumWindows(_callback, 0)
    return results



def bring_window_to_front_by_title(title_substring: str) -> bool:
    """
    Find a visible top-level window whose title contains 'title_substring'
    (case-insensitive), restore it (if minimized), and bring it to the foreground.
    Returns True if a window was found and focused.
    """
    ts = title_substring.lower()
    for hwnd, title in _enum_top_windows():
        if ts in title.lower():
            try:
                ShowWindow(hwnd, SW_RESTORE)
                SetForegroundWindow(hwnd)
                return True
            except Exception:
                pass
    return False


def close_visible_windows_by_title_substring(title_substring: str) -> int:
    ts = title_substring.lower()
    n = 0
    for hwnd, title in _enum_top_windows():
        if ts in title.lower():
            if PostMessageW(hwnd, WM_CLOSE, 0, 0):
                n += 1
    return n


def ensure_single_instance(
    mutex_name: str,
    existing_window_title_hint: str | None = None,
    *,
    close_existing: bool = False,
    close_retry_seconds: float = 8.0,
    close_poll_seconds: float = 0.15,
):
    """
    Creates a named mutex. If it already exists, optionally focus an existing
    window whose title contains 'existing_window_title_hint', or with
    close_existing=True post WM_CLOSE to matching windows and retry until the
    mutex is acquired or close_retry_seconds elapses, then return (False, None).
    If created successfully, return (True, handle). You should keep the handle
    alive (e.g., a module-global) until process exit, then CloseHandle(handle).

    Usage:
      ok, handle = ensure_single_instance("MyAppMutex", "Pomodoro Timer")
      if not ok: sys.exit(0)
      # ... run app ...
      CloseHandle(handle)
    """
    deadline = time.monotonic() + close_retry_seconds
    while True:
        handle = CreateMutexW(None, False, mutex_name)
        last_err = GetLastError()
        if handle and (last_err != ERROR_ALREADY_EXISTS):
            return (True, handle)
        if handle:
            try:
                CloseHandle(handle)
            except Exception:
                pass
        if last_err != ERROR_ALREADY_EXISTS or handle == 0:
            return (False, None)
        if not existing_window_title_hint:
            return (False, None)
        if close_existing:
            close_visible_windows_by_title_substring(existing_window_title_hint)
            if time.monotonic() >= deadline:
                return (False, None)
            time.sleep(close_poll_seconds)
            continue
        bring_window_to_front_by_title(existing_window_title_hint)
        return (False, None)

def show_warning(message):
    ctypes.windll.user32.MessageBoxW(0, message, "Warning", 0x30)  # MB_ICONWARNING
