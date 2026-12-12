# PatchPanel 2.0.0

PatchPanel is a network infrastructure simulator with an isometric Godot client and a legacy 2D client. Walk up to a rack, patch a cable, configure a switch, and inspect the resulting traffic. The IOS consoles, Linux shells, directory accounts, and packet captures operate on the scenario's in-memory devices.

## Play in Godot

From the repository root, install the Python simulation into a local virtual environment and import the game with Godot 4.7.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
godot --headless --path client --import
godot --path client
```

On Windows use `py -3.12` and `.venv\Scripts\python.exe`. You can also open `client/project.godot` in the editor and press F5. The client starts the simulation for each mission.

Choose **Missions → Day one**. Follow the amber ring to the workstation. Press **E** and click a port or use **Alt + its row number**. Connect the other end at the wall jack. Open the rack and press **Enter** to run each suggested command. The objectives and debrief reflect the simulation's confirmed results.

| Controls | Action |
| --- | --- |
| WASD, ZQSD or arrows | Walk, hold Shift to run or Ctrl to sneak |
| Mouse wheel, middle drag | Zoom or pan. Moving resumes camera follow. |
| E, Esc | Use nearby equipment, close a panel or leave the session |
| Drag on the 3D model, scroll, double-click | Rotate, zoom, reset the inspection camera |
| Hover a port row, Alt + number | Highlight its socket, connect or remove a lead |
| Ctrl/Cmd + F, Ctrl/Cmd + L | Filter previous output, clear the screen |
| Ctrl + R, Ctrl + U | Recall the last matching command, clear the current line |
| I, G | Inventory and equipment |
| Tab, ?, Up/Down in a console | Complete, request help, recall history |
| P, V, F3, F4 | Frames, cameras, security and SIEM |
| F6 in sandbox | Tab cycles slots, S saves, L restores. Esc from the floor saves the physical world automatically. |

The terminal keeps keyboard input active after Enter. Its command history and shell state are separate for each machine. Esc leaves the console open in the current mission. The command `exit` leaves the current mode or ends the session at the top level. Select a shortcut to put a command in the input line, then press Enter to run it.

The floor channel connects each mapped wall jack to its patch panel. Regular moving lights indicate a live link. Brighter directional bursts mark newly captured frames. The packet inspector shows the stream and cable IDs observed by the simulation. Turn on reduced motion or reduced flashing in Settings for static indicators. Mute sound silences the room and interaction audio.

Run the live chapter regression with `godot --headless --path client --script res://tests/test_live_mission.gd`. The test uses an empty progress key to leave campaign records untouched.

## Legacy 2D client

From the repository root, use Python 3.12 or later and install the project in editable mode so the scenario picker can find the YAML files in the checkout.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui,test]'
python -m patchpanel.ui
```

On Windows PowerShell, create the environment with `py -3.12 -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1`.

Choose **Blue Team** and **Small Office LAN and Cabling** for a first mission. Read the briefing, select **Start**, and press **Enter**. In the office, press **I** to inspect your patch lead and the available ports. To check the result, approach the switch rack, press **E**, and enter `show interfaces status`.

![Archive Office with the player between the access rack and two hosts, and five minutes on the mission clock](docs/screenshots/archive-office.png)

## Scenarios and scoring

The **Office sandbox** is untimed. Each campaign chapter and skirmish starts a fresh world. The timer continues while a console or panel is open. Complete every objective before time expires. Missions played as Red also track noise from new failed logons, privileged group additions, and firewall alerts. Reaching the detection limit ends the mission.

| Campaign | Task |
| --- | --- |
| 1. Small Office LAN and Cabling | Restore a desk link through a wall jack and patch panel. Assign its switch port to the staff VLAN. |
| 2. VLANs, Trunks and Perimeter ACLs | Carry the required VLANs between switches, restrict perimeter traffic, and harden the server. |
| 3. 802.1X, RADIUS and Mini-AD | Authenticate a staff workstation and verify the directory's rejection of an unregistered visitor. |
| 4. Live Breach and Incident Response | Correlate a capture with a switch port and a directory event. Contain the incident while keeping the archive connected. |
| 5. Supply Chain & Pivot VPN | Compare vendor and delivery logs, then restrict management traffic while preserving deliveries. |
| 6. Ransomware Containment | Use SIEM reports to isolate affected file servers before the containment deadline. |
| 7. Red Team Full Physical-to-Domain Takeover | Enter the exercise suite and connect a review terminal to replay a recorded directory incident under a detection ceiling. |

The eight skirmishes are shorter exercises. Blue investigates a rogue jack, DHCP and ARP conflicts, a broken supplicant, directory privilege escalation, or configures SPAN and Dynamic ARP Inspection. Red navigates a camera blind spot, follows a staff badge crossing, or reviews a simulated service-ticket burst.

The debrief shows completed objectives, security posture, stealth, alert fatigue and an incident timeline. Winning a campaign chapter marks it complete in the menu. Leaving the office sandbox saves its physical world, inventory, open doors and difficulty in the user configuration directory.

## Controls

These are the default bindings. Open **Settings and character** to rebind gameplay actions, adjust text size, enable reduced flashing, select the color-blind palette or show sound captions. Press **F2** to save.

| Where | Keys | Action |
| --- | --- | --- |
| Main menu | Up/Down, Left/Right, Enter | Choose a field, change the role or scenario, then start. |
| Map | WASD or arrows | Move. Approach a fixture to see its prompt. |
| Console | E near a rack or host | Open the selected device. Enter runs a command. Esc closes the overlay. |
| Terminal editing | Left/Right, Home/End, Backspace/Delete | Move the cursor or edit input. Up/Down recalls commands. Page Up/Down or the mouse wheel scrolls output. |
| IOS help | Tab, `?` | Complete a keyword or show choices for the current mode and cursor position. |
| Cabling | I anywhere, C near a wall jack | Open inventory. Up/Down selects an item, Left/Right selects a room port, and Enter connects or disconnects the selected cable. I or Esc closes. |
| Packet inspector | P, Tab, Up/Down | Open captures, cycle interfaces, and select a frame. Type a filter, use Backspace to edit, Page Up/Down to scroll details, and End to follow new arrivals. |
| Blue Team security | B, Tab or Left/Right | Switch between directory, AD events, and firewall alerts. Up/Down selects or scrolls. L locks the selected directory user. |
| Doors and floor travel | F, Tab, T | Use a door reader. At a landing, cycle destinations with Tab and travel with T. |
| Gadgets and cameras | G, V, F3 | Open the gadget wheel, open CCTV, or toggle vision cones. |
| Blue Team SIEM | F4, Tab, / | Switch between alerts, timeline and incidents. Press / to enter a query, R to respond to a selected event, or X to close a selected incident. |
| Sandbox | F6, F7, F8 | Toggle staff, change difficulty, or start a recorded incident. |
| Terminal search and paste | Ctrl+F, Ctrl+V | Find text in terminal output or paste clipboard text. On macOS, Command also works. |
| Navigation | Esc | Close the current overlay. On the map, return to the menu. Enter or Esc leaves the debrief. |

## Map editor

Choose **Map editor** from the main menu. Select **Room** and click two opposite corners on the grid. Place two workstations inside the room, select **Cable**, then click both endpoints. **NPC route** uses two clicks to set a patrol. Switch floors with **Floor up** and **Floor down**. Use **Undo** or **Redo** to revise an edit.

Choose **Play-test** to walk the current floor with the arrow keys. Esc returns to the editable map. **Save YAML** validates the map and writes `editor-map.yaml` in the user configuration directory. The editor loads that file when reopened.

## CLI reference

### IOS switches and routers

The prompt shows the current mode. From `>`, enter `enable` for privileged EXEC, then `configure terminal` for global configuration. Use `exit` to leave a submode or `end` to return to privileged EXEC. Interface names come from the selected device.

| Task | Commands and examples |
| --- | --- |
| Check device status | `show version`, `show inventory`, `show clock`, `show interfaces Gi0/1`, `show interfaces trunk`, `show interfaces switchport`, `show vlan id 20` |
| Stay in configuration mode | `do show interfaces status`. Add a literal text filter such as `\| include Gi0/1`, `\| exclude disabled` or `\| begin Gi0/1`. |
| Save and inspect | `write memory`, `show startup-config` in privileged EXEC |
| Inspect switching | `show interfaces status`, `show ip interface brief`, `show vlan brief`, `show mac address-table` |
| Inspect routing and policy | In privileged EXEC use `show ip route`, `show ip route vrf NAME`, `show arp`, `show access-lists`, `ping ADDRESS` |
| Configure VLANs | In global config use `vlan 20`, then `name Staff`. Under `interface Gi0/1` use `switchport mode access` and `switchport access vlan 20`. |
| Configure trunks and links | Under an interface use `switchport mode trunk`, `switchport trunk allowed vlan 10,20`, `shutdown`, or `no shutdown`. |
| Route and filter | Global config supports `ip route NETWORK MASK GATEWAY`, `ip vrf NAME`, `router ospf PROCESS`, and numbered `access-list` rules. Under an interface use `ip address ADDRESS MASK` or `ip access-group NUMBER in` or `out`. |
| Control admission | Use `dot1x system-auth-control` globally and `authentication port-control auto` under the interface. Interface commands include `mab` and `switchport port-security`. Inspect with `show dot1x all` or `show port-security interface Gi0/1` in privileged EXEC. |
| Check monitoring and inspection | In privileged EXEC use `show monitor session`, `show ip dhcp snooping binding`, and `show ip arp inspection`. |
| Record configuration | `show running-config` and `copy running-config startup-config` work in privileged EXEC. Device configuration survives closing and reopening its console during the mission. |

### Linux hosts

Each host has its own files, working directory, services, and interfaces. Use the shell prompt to verify which host you opened. Pipelines pass command output to the next command, for example `journalctl -u network-monitor | grep DHCP`.

| Task | Commands and examples |
| --- | --- |
| Local system | `hostname -I`, `uname -a`, `id`, `uptime`, `printenv USER` |
| Link details | `ip -br addr`, `ip -br link`, `ethtool eth0`, `ip -s link show dev eth0`. RX and TX counts cover the current capture buffer. |
| Process text | `head -n 5`, `tail -n 5`, `sort -u`, `uniq -c`, `wc -l` |
| Files and text | `pwd`, `cd /etc`, `ls -al`, `cat /etc/hostname`, `echo`, `grep -i PATTERN`, `chmod MODE PATH` |
| Interfaces and listeners | `ip addr`, `ip route`, `ip neigh`, `ss -tulnp`, `macchanger --show eth0` |
| Connectivity and DNS | `ping ADDRESS`, `traceroute ADDRESS`, `dig NAME`, `nslookup NAME`. Results depend on the host's configured interfaces and simulated exchanges. |
| Services and logs | `systemctl status UNIT`, `systemctl start UNIT`, `systemctl stop UNIT`, `systemctl restart UNIT`, `journalctl -u UNIT -n 10` |
| Wired authentication | `wpa_cli status`, `wpa_cli set_network 0 identity NAME`, `wpa_cli reassociate`. Use `-i INTERFACE` before the subcommand to select a NIC. |
| Capture and inventory | `tcpdump -i eth0 arp` reads the interface capture. `netscan` (alias `nmap`) reports configured visible peers and listeners. |
| Directory exercises | `ldapsearch` reads the simulated directory through the host's authenticated session. `kerberoast` replays a training journal event. `lateral-login` checks a simulated workstation permission. |
| Close the shell | `exit` |

The packet inspector and `tcpdump` share a filter parser. Try `arp`, `host 192.0.2.10`, or `udp and dst port 53`. An empty result can mean that the selected interface has no captured traffic matching the filter. In the archive mission, select `archive-srv/eth0` to inspect its recorded ARP request.

![Packet inspector showing the archive server's ARP capture, Ethernet header bytes, and decoded sender and target addresses](docs/screenshots/packet-inspector.png)

### Host-side tools

Run these commands from the repository root with the virtual environment active.

| Tool | Example |
| --- | --- |
| Validate scenario YAML and its referenced files | `patchpanel-validate scenarios/campaign/01-small-office-lan-and-cabling.yaml` |
| Measure simulation ticks, rendered frames and audio dispatch against their budgets | `python tools/bench.py --samples 120` |
| Check seeded patrols, detection and SIEM replay outcomes | `python -m pytest -q tests/test_deterministic_replay.py` |

## Architecture

| Location | Responsibility |
| --- | --- |
| [core](src/patchpanel/core/) | Loads the physical topology, resolves cable and panel connections, publishes link events, evaluates objectives, tracks outcomes, and scores completed missions. |
| [network](src/patchpanel/network/) | Models hosts, switching, VLANs, routing, firewall rules, port security, and RADIUS admission. |
| [packets](src/patchpanel/packets/) | Defines structured frames and protocol payloads, bounded interface captures, display filters, and packet summaries. |
| [ad](src/patchpanel/ad/) | Stores domain accounts and groups, authenticates users, evaluates permissions and policies, and records security events. |
| [cli](src/patchpanel/cli/) | Parses IOS and Linux commands and applies them to the selected device or host state. |
| [siem](src/patchpanel/siem/) | Collects telemetry on the simulation clock, evaluates detection rules, correlates incidents, and tracks triage and response. |
| [audio](src/patchpanel/audio/) | Maps events to sound effects, mixes ambience and music, and selects a mixer or silent backend. |
| [core/editor](src/patchpanel/core/editor/) | Stores map elements and edit history. Validates YAML exports independently of the Pygame editor. |
| [ui](src/patchpanel/ui/) | Runs the Pygame loop, builds scenarios from YAML, handles input, and renders the map, consoles, inspectors, and debrief. |
| [campaign](scenarios/campaign/) and [skirmish](scenarios/skirmish/) | Define briefings, time limits, topology paths, layout coordinates, initial settings, and objectives. Each scenario's topology path is relative to its YAML file. |
| [tests](tests/) | Covers individual models, command handlers, UI interactions, and playable scenario outcomes. |

For an end-to-end example, Chapter 1's inventory calls the cabling model when a lead is plugged in. The model follows the patch panel's rear wiring and updates the connected interfaces. IOS reads those interfaces, and the mission monitor evaluates their link state alongside the switch's VLAN configuration. The debrief reads the monitor's final results. [Chapter 1 definition](scenarios/campaign/01-small-office-lan-and-cabling.yaml) · [Integration test](tests/test_campaign_chapter_one.py)

## Run the tests

```sh
python -m pytest -q
python -m pytest -q tests/test_campaign_chapter_one.py
```

Run the V1 regression suite with `python -m pytest -q -m v1`.

For headless UI tests on Linux or macOS, use `SDL_VIDEODRIVER=dummy python -m pytest -q`. Install both extras from the setup command to include the Pygame tests.

Released under the [PatchPanel Player License](LICENSE). Original artwork and sound sources are listed in the [asset credits](assets/CREDITS.md).
