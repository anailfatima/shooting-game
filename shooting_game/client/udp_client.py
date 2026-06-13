import socket
import threading
import json


class UDPClient:
    def __init__(self, server_ip, server_port, on_message):
        self.server_addr = (server_ip, server_port)
        self.on_message = on_message
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('', 0))  # bind to any available port
        self.local_port = self.sock.getsockname()[1]

    def start_receiving(self):
        t = threading.Thread(target=self._recv_loop, daemon=True)
        t.start()

    def _recv_loop(self):
        while True:
            try:
                data, _ = self.sock.recvfrom(2048)
                msg = json.loads(data.decode())
                self.on_message(msg)
            except Exception as e:
                print(f"[UDP CLIENT] Recv error: {e}")

    def send(self, msg):
        try:
            self.sock.sendto(json.dumps(msg).encode(), self.server_addr)
        except Exception as e:
            print(f"[UDP CLIENT] Send error: {e}")

    def send_move(self, player_id, x, y):
        self.send({'type': 'move', 'id': player_id, 'x': x, 'y': y})

    def send_bullet(self, player_id, x, y, dx, dy):
        self.send({'type': 'bullet', 'id': player_id, 'x': x, 'y': y, 'dx': dx, 'dy': dy})
