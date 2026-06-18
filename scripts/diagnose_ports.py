"""扫描本机可绑定端口，并测试 uvicorn --reload 是否可用。"""
import socket
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
CANDIDATES = [
    35123, 35223, 18088, 30000, 40000, 50000,
    8088, 8000, 8888, 9000, 5174, 5175,
]


def can_bind(port: int, host: str = "127.0.0.1") -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def test_uvicorn(port: int, reload: bool) -> tuple[bool, str]:
    cmd = [
        sys.executable, "-m", "uvicorn", "app.main:app",
        "--host", "127.0.0.1", "--port", str(port),
    ]
    if reload:
        cmd.append("--reload")
    try:
        p = subprocess.run(
            cmd,
            cwd=BACKEND,
            capture_output=True,
            text=True,
            timeout=5,
        )
        out = (p.stdout or "") + (p.stderr or "")
        ok = "Application startup complete" in out or "Uvicorn running" in out
        if not ok and p.returncode != 0:
            return False, out.strip().splitlines()[-1] if out.strip() else f"exit {p.returncode}"
        return ok, "ok"
    except subprocess.TimeoutExpired as e:
        # 超时说明进程已启动成功
        if e.stdout:
            s = e.stdout.decode() if isinstance(e.stdout, bytes) else str(e.stdout)
            if "Uvicorn running" in s or "Application startup complete" in s:
                return True, "ok (timeout=started)"
        if e.stderr:
            s = e.stderr.decode() if isinstance(e.stderr, bytes) else str(e.stderr)
            if "Uvicorn running" in s:
                return True, "ok"
        return False, "timeout without startup message"


def main() -> None:
    print("=== 端口绑定测试 (127.0.0.1) ===")
    available = [p for p in CANDIDATES if can_bind(p)]
    for p in CANDIDATES:
        mark = "可用" if p in available else "不可用"
        print(f"  {p}: {mark}")

    if not available:
        print("\n未找到可绑定端口，请检查防火墙或以管理员运行 netsh 查看保留端口。")
        sys.exit(1)

    pick = available[0]
    print(f"\n推荐端口: {pick}")

    print("\n=== uvicorn 启动测试（无 reload）===")
    ok, msg = test_uvicorn(pick, reload=False)
    print(f"  端口 {pick}: {'通过' if ok else '失败'} — {msg}")

    print("\n=== uvicorn 启动测试（有 --reload）===")
    ok_r, msg_r = test_uvicorn(pick, reload=True)
    print(f"  端口 {pick}: {'通过' if ok_r else '失败'} — {msg_r}")

    if ok and not ok_r:
        print("\n结论: 无 --reload 可启动，--reload 失败。Windows 上请去掉 --reload 使用:")
        print(f"  python -m uvicorn app.main:app --host 127.0.0.1 --port {pick}")
    elif ok:
        print(f"\n启动命令:\n  cd backend\n  python -m uvicorn app.main:app --host 127.0.0.1 --port {pick}")


if __name__ == "__main__":
    main()
