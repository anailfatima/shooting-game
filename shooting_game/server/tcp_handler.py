import socket
import threading
import json


class TCPHandler:
    def __init__(self, port, game_state, udp_players):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(('', port))
        self.sock.listen(10)
        self.game_state = game_state      # {'players': {}, 'scores': {}}
        self.udp_players = udp_players    # shared with UDPHandler
        self.clients = {}                 # player_id -> conn

    def start(self):
        t = threading.Thread(target=self.accept_loop, daemon=True)
        t.start()
        print(f"[TCP] Listening on port {self.sock.getsockname()[1]}")

    def accept_loop(self):
        while True:
            conn, addr = self.sock.accept()
            print(f"[TCP] New connection from {addr}")
            t = threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True)
            t.start()

    def handle_client(self, conn, addr):
        player_id = None
        buffer = ''
        try:
            while True:
                data = conn.recv(1024)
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
                    except json.JSONDecodeError:
                        continue

                    if msg.get('type') == 'join':
                        player_id = msg['id']
                        self.game_state['players'][player_id] = {
                            'x': 400, 'y': 300, 'health': 100
                        }
                        self.game_state['scores'][player_id] = 0
                        self.clients[player_id] = conn
                        print(f"[TCP] Player joined: {player_id}")
                        self.broadcast({'type': 'player_joined', 'id': player_id})

                    elif msg.get('type') == 'hit':
                        shooter = msg.get('shooter')
                        target  = msg.get('target')
                        damage  = msg.get('damage', 25)
                        if target in self.game_state['players']:
                            self.game_state['players'][target]['health'] -= damage
                            health = self.game_state['players'][target]['health']
                            self.broadcast({'type': 'health_update', 'id': target, 'health': health})
                            if health <= 0:
                                if shooter in self.game_state['scores']:
                                    self.game_state['scores'][shooter] += 1
                                self.broadcast({'type': 'kill', 'killer': shooter, 'victim': target})
                                print(f"[TCP] {shooter} killed {target}")

        except Exception as e:
            print(f"[TCP] Client error: {e}")
        finally:
            if player_id:
                self.game_state['players'].pop(player_id, None)
                self.game_state['scores'].pop(player_id, None)
                self.udp_players.pop(player_id, None)
                self.clients.pop(player_id, None)
                self.broadcast({'type': 'player_left', 'id': player_id})
                print(f"[TCP] Player disconnected: {player_id}")
            conn.close()

    def broadcast(self, msg):
        payload = (json.dumps(msg) + '\n').encode()
        for pid, conn in list(self.clients.items()):
            try:
                conn.sendall(payload)
            except Exception as e:
                print(f"[TCP] Broadcast error to {pid}: {e}")

    def send_to(self, player_id, msg):
        conn = self.clients.get(player_id)
        if conn:
            try:
                conn.sendall((json.dumps(msg) + '\n').encode())
            except Exception as e:
                print(f"[TCP] Send error to {player_id}: {e}")
