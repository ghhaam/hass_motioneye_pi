# motionEye Pi for Home Assistant

Home Assistant custom integration to **shut down a Raspberry Pi running
motionEye** from the Home Assistant UI, over SSH. It adds:

| Entity | What it does |
| --- | --- |
| **Shut down** (button) | Runs the shutdown command on the Pi over SSH. |
| **Online** (binary sensor) | True while the Pi's SSH port accepts a connection. |

The Pi appears as a device with its hostname, model, kernel version and MAC
address, and links to the motionEye web UI (`http://<host>:8765`).

## Installation

### HACS

1. Add this repository as a HACS **custom repository** (category
   *Integration*).
2. Install **motionEye Pi** and restart Home Assistant.

### Manual

Copy `custom_components/motioneye_pi` into
`<home-assistant-config>/custom_components/` and restart Home Assistant.

Home Assistant installs `paramiko` (declared in `manifest.json`) on first setup.

## Logo

The integration ships a generic SSH icon (dark tile with `ssh` in a terminal
font) in `custom_components/motioneye_pi/brand/`. Home Assistant serves these
for the integration's icon and device card — custom integrations with a `brand`
folder take precedence over the brand CDN. Entity icons stay MDI
(`mdi:power` for the button, `mdi:console-network` for the online sensor);
Home Assistant entity icons cannot be image files.

## SSH access

The integration logs in over SSH, with a **private key** (recommended) or a
password:

1. Create a key without passphrase, e.g.
   `ssh-keygen -t ed25519 -f motioneye-ha-key`.
2. Append the public key to `~/.ssh/authorized_keys` of the Pi user.
3. Put the private key somewhere Home Assistant can read it, e.g.
   `/config/motioneye-ha-key`.

The Pi user needs passwordless `sudo` (default on Raspberry Pi OS for the
first user), because the shutdown command runs as `sudo shutdown now`.

## Configuration

Settings → Integrations → **Add Integration** → **motionEye Pi**:

- **Host** — the Pi's address (e.g. `192.0.2.10`; `.local` names need to be
  resolvable by Home Assistant, plain IPs are safest)
- **SSH port** — 22
- **Username** — the Pi user
- **Private key file / Password** — at least one of them
- **Shutdown command** — defaults to `sudo shutdown now`
- **Update interval** — how often the online state is read (default 30 s)

The Pi's MAC address is read over SSH and used as the unique id, so a second
entry for the same Pi is rejected.

## Power

Shutting down is one-way: a Raspberry Pi 4 cannot be powered back on over the
network once it is off. Powering on needs whatever the box has — a GPIO power
button, a relay on the supply, or unplugging/repowering. The **Online** sensor
shows when the Pi is back.

## Notes

- The button press sends the command over SSH; the SSH connection drops with
  the shutdown, which the integration treats as success.
- If the Pi rejects the login, Home Assistant offers a re-authentication flow
  for a new key path or password.
- When the Pi is offline, the shutdown button raises
  "The Raspberry Pi is offline."
