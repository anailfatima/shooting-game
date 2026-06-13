import socket
import threading
import json


class UDPHandler:
    def __init__(self, port, udp_players):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('', port))
        self.udp_players = udp_players  # shared dict: player_id -> (ip, port)

    def start(self):
        t = threading.Thread(target=self.listen, daemon=True)
        t.start()
        print(f"[UDP] Listening on port {self.sock.getsockname()[1]}")

    def listen(self):
        while True:
            try:
                data, addr = self.sock.recvfrom(2048)
                msg = json.loads(data.decode())

                # Register UDP address if not already known
                pid = msg.get('id')
                if pid and pid not in self.udp_players:
                    self.udp_players[pid] = addr

                self.broadcast(msg, exclude_addr=addr)
            except Exception as e:
                print(f"[UDP] Error: {e}")

    def broadcast(self, msg, exclude_addr=None):
        payload = json.dumps(msg).encode()
        for pid, addr in list(self.udp_players.items()):
            if addr != exclude_addr:
                try:
                    self.sock.sendto(payload, addr)
                except Exception as e:
                    print(f"[UDP] Broadcast error to {addr}: {e}")
