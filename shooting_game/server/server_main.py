import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from shared.constants import TCP_PORT, UDP_PORT
from tcp_handler import TCPHandler
from udp_handler import UDPHandler
import time

def main():
    game_state  = {'players': {}, 'scores': {}}
    udp_players = {}   # player_id -> (ip, udp_port)

    tcp = TCPHandler(TCP_PORT, game_state, udp_players)
    udp = UDPHandler(UDP_PORT, udp_players)

    tcp.start()
    udp.start()

    print("=" * 40)
    print("  Multiplayer Shooting Game — SERVER")
    print(f"  TCP port : {TCP_PORT}")
    print(f"  UDP port : {UDP_PORT}")
    print("  Waiting for players...")
    print("=" * 40)

    try:
        while True:
            time.sleep(5)
            print(f"[STATUS] Players online: {list(game_state['players'].keys())}")
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down.")

if __name__ == '__main__':
    main()
