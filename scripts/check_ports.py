import socket

def check(port: int) -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return "可用"
    except OSError as e:
        return f"不可用: {e}"
    finally:
        s.close()

for p in [8000, 8001, 5173, 5174]:
    print(f"端口 {p}: {check(p)}")
