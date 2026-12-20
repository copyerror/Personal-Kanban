import os
import subprocess
import time
import urllib.request
import winreg
from ctypes import windll
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8000"
PID_FILE = ROOT / "data" / "studio.pid"
LOG_FILE = ROOT / "data" / "server.log"


def message(text, title="我的工作室"):
    if os.getenv("STUDIO_NO_DIALOG") == "1":
        print(text)
        return
    windll.user32.MessageBoxW(0, text, title, 0x10)


def studio_ready():
    try:
        with urllib.request.urlopen(URL, timeout=1) as response:
            return response.status == 200 and "总览" in response.read().decode("utf-8", "ignore")
    except Exception:
        return False


def doubao_path():
    candidates = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\App Paths\Doubao.exe") as key:
            candidates.append(winreg.QueryValue(key, None))
    except OSError:
        pass
    candidates += [
        r"C:\Program Files\Doubao\app\Doubao.exe",
        r"C:\Program Files\Doubao\Doubao.exe",
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "Doubao" / "Doubao.exe"),
    ]
    return next((path for path in candidates if path and Path(path).is_file()), None)


def open_browser():
    if os.getenv("STUDIO_NO_BROWSER") == "1":
        return
    browser = doubao_path()
    if browser:
        subprocess.Popen([browser, URL], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    else:
        os.startfile(URL)


def main():
    if studio_ready():
        open_browser()
        return
    waitress = ROOT / ".venv" / "Scripts" / "waitress-serve.exe"
    if not waitress.is_file():
        message("尚未完成安装。请先双击 setup.ps1，或在终端运行一次安装。")
        return
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("ab") as log:
        process = subprocess.Popen(
            [str(waitress), "--listen=127.0.0.1:8000", "config.wsgi:application"],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    PID_FILE.write_text(str(process.pid), encoding="ascii")
    for _ in range(40):
        if studio_ready():
            open_browser()
            return
        if process.poll() is not None:
            break
        time.sleep(0.25)
    message(f"服务启动失败，请查看日志：\n{LOG_FILE}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        message(f"启动失败：{exc}")
