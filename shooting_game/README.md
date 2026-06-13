# Multiplayer Shooting Game
CCN Term Project — University of Central Punjab

## Setup

```bash
# Install pygame
pip3 install pygame

# For LAN play, find your IP
hostname -I
# Then update SERVER_IP in shared/constants.py
```

## Running (same machine — 2 terminals)

**Terminal 1 — Start the server:**
```bash
cd shooting_game/server
python3 server_main.py
```

**Terminal 2 (and 3, 4...) — Start a client:**
```bash
cd shooting_game/client
python3 client_main.py
```

## LAN Play (2 machines)

1. On the server machine, run `hostname -I` to get the LAN IP.
2. Open `shared/constants.py` and set `SERVER_IP = 'YOUR_LAN_IP'`.
3. Start the server on the host machine.
4. Start clients on any machine on the same network.

## Controls

| Key / Action      | Function                      |
|-------------------|-------------------------------|
| W / Up Arrow      | Move up                       |
| S / Down Arrow    | Move down                     |
| A / Left Arrow    | Move left                     |
| D / Right Arrow   | Move right                    |
| Right Mouse Click | Fire bullet toward cursor     |
| Close Window      | Disconnect from server        |

## Ports Used

| Port | Protocol | Purpose                        |
|------|----------|--------------------------------|
| 5555 | TCP      | Join, health, kills            |
| 5556 | UDP      | Position updates, bullets      |
