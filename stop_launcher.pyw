import os
from ctypes import POINTER, byref, create_unicode_buffer, c_ulong, windll
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PID_FILE = ROOT / "data" / "studio.pid"
WAITRESS = (ROOT / ".venv" / "Scripts" / "waitress-serve.exe").resolve()
PROCESS_TERMINATE = 0x0001
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def message(text):
    if os.getenv("STUDIO_NO_DIALOG") == "1":
        print(text)
        return
    windll.user32.MessageBoxW(0, text, "我的工作室", 0x40)


def process_path(pid):
    kernel32 = windll.kernel32
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        buffer = create_unicode_buffer(32768)
        length = c_ulong(len(buffer))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, byref(length)):
            return Path(buffer.value).resolve()
        return None
    finally:
        kernel32.CloseHandle(handle)


def main():
    if not PID_FILE.exists():
        message("没有发现由一键启动器运行的服务。")
        return
    try:
        pid = int(PID_FILE.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        PID_FILE.unlink(missing_ok=True)
        message("启动记录无效，已清理。")
        return
    if process_path(pid) != WAITRESS:
        PID_FILE.unlink(missing_ok=True)
        message("服务已经停止。")
        return
    kernel32 = windll.kernel32
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if handle:
        try:
            kernel32.TerminateProcess(handle, 0)
        finally:
            kernel32.CloseHandle(handle)
    PID_FILE.unlink(missing_ok=True)
    message("“我的工作室”服务已关闭。")


if __name__ == "__main__":
    main()
