# -*- coding: utf-8 -*-
"""河岸风云 · 联机通信（TCP，按行 JSON）"""
import socket
import threading
import json
import queue


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def parse_host_port(text, default_port=50007):
    """解析 'IP' / 'IP:端口' / 'http://IP:端口'，返回 (host, port)。"""
    s = (text or "").strip().replace("：", ":")
    if "://" in s:
        s = s.split("://", 1)[1]
    s = s.split("/", 1)[0].strip()
    if not s:
        raise ValueError("请输入主机 IP，例如 192.168.0.101:50007")
    if s.startswith("["):
        end = s.find("]")
        if end < 0:
            raise ValueError("IPv6 地址缺少右括号")
        host = s[1:end].strip()
        rest = s[end + 1:].strip()
        if rest.startswith(":"):
            rest = rest[1:].strip()
        port = int(rest) if rest else default_port
    elif s.count(":") == 1:
        host, port_s = s.split(":", 1)
        host = host.strip()
        port_s = port_s.strip()
        port = int(port_s) if port_s else default_port
    else:
        host = s
        port = default_port
    if not host:
        raise ValueError("请输入主机 IP，例如 192.168.0.101:50007")
    if not (1 <= port <= 65535):
        raise ValueError("端口必须在 1~65535 之间")
    return host, port


class NetSession:
    def __init__(self):
        self.role = None
        self.sock = None
        self.conn = None
        self.inbox = queue.Queue()
        self.connected = False
        self.error = None
        self.server_sock = None
        self._lock = threading.Lock()
        self._stop = False

    # ---------- 主机 ----------
    def host(self, port=50007):
        self.role = "host"
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind(("0.0.0.0", port))
        self.server_sock.listen(1)
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        try:
            conn, addr = self.server_sock.accept()
            self.conn = conn
            self.connected = True
            self.inbox.put({"type": "_connected", "addr": addr[0]})
            self._recv_loop(conn)
        except Exception as e:
            if not self._stop:
                self.error = str(e)
                self.inbox.put({"type": "_error", "msg": f"主机连接异常：{e}"})

    # ---------- 客户端 ----------
    def join(self, ip, port=50007, timeout=6):
        self.role = "client"
        try:
            host, real_port = parse_host_port(ip, default_port=port)
        except Exception as e:
            self.error = str(e)
            return False, f"地址格式不正确：{e}"
        try:
            self.conn = socket.create_connection((host, real_port), timeout=timeout)
            self.conn.settimeout(None)
            self.sock = self.conn
            self.connected = True
            threading.Thread(target=self._recv_loop, args=(self.conn,), daemon=True).start()
            return True, ""
        except socket.gaierror as e:
            self.error = str(e)
            return False, f"连接失败：无法解析主机地址“{host}”，请确认对方显示的主机地址是否正确：{e}"
        except Exception as e:
            self.error = str(e)
            return False, f"连接失败：{e}"

    def _recv_loop(self, conn):
        buf = b""
        try:
            while not self._stop:
                data = conn.recv(65536)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if not line.strip():
                        continue
                    try:
                        msg = json.loads(line.decode("utf-8"))
                        self.inbox.put(msg)
                    except Exception:
                        pass
        except Exception as e:
            if not self._stop:
                self.inbox.put({"type": "_error", "msg": f"连接中断：{e}"})
        finally:
            self.connected = False
            self.inbox.put({"type": "_disconnected"})

    def send(self, msg):
        if self.conn is None:
            return False
        try:
            data = (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")
            with self._lock:
                self.conn.sendall(data)
            return True
        except Exception as e:
            self.error = str(e)
            return False

    def close(self):
        self._stop = True
        for s in (self.conn, self.sock, self.server_sock):
            try:
                if s:
                    s.close()
            except Exception:
                pass
        self.conn = None
        self.server_sock = None
        self.connected = False