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
            self.conn = socket.create_connection((ip, port), timeout=timeout)
            self.conn.settimeout(None)
            self.sock = self.conn
            self.connected = True
            threading.Thread(target=self._recv_loop, args=(self.conn,), daemon=True).start()
            return True, ""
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