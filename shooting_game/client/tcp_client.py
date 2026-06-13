import socket
import threading
import json


class TCPClient:
    def __init__(self, server_ip, port, on_message):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((server_ip, port))
        self.on_message = on_message  # callback: msg dict -> None

    def start_receiving(self):
        t = threading.Thread(target=self._recv_loop, daemon=True)
        t.start()

    def _recv_loop(self):
        buffer = ''
        while True:
            try:
                data = self.sock.recv(1024)
                if not data:
                    break
                buffer += data.decode()
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line)
                        self.on_message(msg)
                    except json.JSONDecodeError:
                        pass
            except Exception as e:
                print(f"[TCP CLIENT] Recv error: {e}")
                break

    def send(self, msg):
        try:
            self.sock.sendall((json.dumps(msg) + '\n').encode())
        except Exception as e:
            print(f"[TCP CLIENT] Send error: {e}")

    def send_join(self, player_id, udp_port):
        self.send({'type': 'join', 'id': player_id, 'udp_port': udp_port})

    def report_hit(self, shooter, target, damage):
        self.send({'type': 'hit', 'shooter': shooter, 'target': target, 'damage': damage})
