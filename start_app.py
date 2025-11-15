#!/usr/bin/env python3
"""One-click launcher for the Markdown conversion web application."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import List

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = "8000"
FRONTEND_HOST = "127.0.0.1"
FRONTEND_PORT = "5173"


def _build_command(command: List[str], *, cwd: Path) -> subprocess.Popen:
    return subprocess.Popen(  # noqa: S603
        command,
        cwd=str(cwd),
    )


def main() -> None:
    env = os.environ.copy()

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app.main:app",
        "--host",
        BACKEND_HOST,
        "--port",
        BACKEND_PORT,
        "--reload",
    ]
    frontend_cmd = ["npm", "run", "dev", "--", "--host", FRONTEND_HOST, "--port", FRONTEND_PORT]

    print("🚀 正在启动 FastAPI 后端...")
    backend_proc = _build_command(backend_cmd, cwd=ROOT_DIR)

    print("🎨 正在启动 Vite 前端开发服务器...")
    frontend_proc = _build_command(frontend_cmd, cwd=ROOT_DIR / "frontend")

    time.sleep(3)
    url = f"http://{FRONTEND_HOST}:{FRONTEND_PORT}"
    print(f"🌐 正在打开浏览器：{url}")
    webbrowser.open(url)

    try:
        backend_return = backend_proc.wait()
        frontend_return = frontend_proc.wait()
        print(f"后台服务已退出：backend={backend_return}, frontend={frontend_return}")
    except KeyboardInterrupt:
        print("\n🛑 捕获到退出信号，正在关闭服务...")
    finally:
        for proc, name in ((backend_proc, "backend"), (frontend_proc, "frontend")):
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    print(f"⚠️ {name} 未及时退出，强制终止")
                    proc.kill()


if __name__ == "__main__":
    main()
