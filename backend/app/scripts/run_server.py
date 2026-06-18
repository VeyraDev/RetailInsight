"""启动开发服务器。Windows 默认关闭 --reload，避免 WinError 10013。"""
import os
import socket
import sys
import urllib.error
import urllib.request

import uvicorn

DEFAULT_PORT = int(os.getenv("APP_PORT", "35123"))


def port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0


def is_our_api_running(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError):
        return False


def find_free_port(start: int, host: str = "127.0.0.1", limit: int = 20) -> int | None:
    for offset in range(limit):
        port = start + offset
        if not port_in_use(port, host):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind((host, port))
                    return port
                except OSError:
                    continue
    return None


def main() -> None:
    reload = "--reload" in sys.argv
    auto_port = "--auto-port" in sys.argv
    port = DEFAULT_PORT
    for i, arg in enumerate(sys.argv):
        if arg == "--port" and i + 1 < len(sys.argv):
            port = int(sys.argv[i + 1])

    if reload and sys.platform == "win32":
        print("[提示] Windows 下 --reload 易触发 WinError 10013，已自动关闭热重载。")
        print("       修改代码后请手动重启本脚本。")
        reload = False

    if port_in_use(port):
        if is_our_api_running(port):
            print(f"[已运行] RetailInsight API 已在 http://127.0.0.1:{port}/docs")
            print("         无需重复启动。若要重启，请先结束占用该端口的进程。")
            print(f"         查 PID: netstat -ano | findstr \":{port}\"")
            return
        if auto_port:
            alt = find_free_port(port + 1)
            if alt is None:
                print("[错误] 未找到可用端口，请手动指定 --port")
                sys.exit(1)
            print(f"[提示] 端口 {port} 已被占用，改用 {alt}")
            port = alt
        else:
            print(f"[错误] 端口 {port} 已被占用 (WinError 10048)。")
            print("       若已是本项目的后端，直接访问:")
            print(f"         http://127.0.0.1:{port}/docs")
            print("       若要重启，先查并结束进程:")
            print(f"         netstat -ano | findstr \":{port}\"")
            print("         taskkill /PID <PID> /F")
            print("       或换端口: python -m app.scripts.run_server --port 35124")
            print("       或自动找端口: python -m app.scripts.run_server --auto-port")
            sys.exit(1)

    print(f"启动 RetailInsight API: http://127.0.0.1:{port}/docs")
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=port,
        reload=reload,
        reload_dirs=["app"] if reload else None,
    )


if __name__ == "__main__":
    main()
