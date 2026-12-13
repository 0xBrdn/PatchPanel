# PatchPanel 2.0.0

PatchPanel is a network infrastructure simulator with an isometric Godot client. Walk up to a rack, patch a cable, configure a switch, and inspect the resulting traffic. The IOS consoles, Linux shells, directory accounts, and packet captures operate on the scenario's in-memory devices.

## Play in Godot

From the repository root, install the Python simulation into a local virtual environment and import the game with Godot 4.7.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
godot --headless --path client --import
godot --path client
```

On Windows use `py -3.12` and `.venv\Scripts\python.exe`. You can also open `client/project.godot` in the editor and press F5. The client starts the simulation for each mission.

Choose **Blue** for Sentinel or **Red** for Phantom. **Continue** finds the first unlocked, unfinished operation for that team. **Missions** lets you switch tracks. **Classics** keeps the original eight chapters (including the tutorial), eight skirmishes, unlock requirements and progress keys. The launch button names the team for each classic exercise.

For the original tutorial choose **Missions → Classics → Day one**. Follow the amber ring to the workstation. Press **E** and click a port or use **Alt + its row number**. Connect the other end at the wall jack. Open the rack and press **Enter** to run each suggested command. The objectives and debrief reflect the simulation's confirmed results.

Open **Settings → Controls** to change movement, interaction and tool keys. Select an action and press a key. Selecting an occupied key swaps the bindings. The list also shows available alternate movement keys. **Restore default keys** keeps the other preferences. If you bind Close to a typing key, use Esc while editing terminal text.

**Settings → Operator** previews the same articulated model used in missions. Turn it, try the walk cycle and change the jacket, lights, headgear or equipment. Team colour follows the selected role. **Settings → Audio** controls the master, effect, ambience and keyboard levels independently. These preferences are saved with the keyboard layout and applied when a mission starts.

**Day one**, **Small Office LAN** and the **Small Office sandbox** have a three-stop lift. Look for the amber square on the minimap near the rear wall. Use the lift to visit the cooling plant (B1) and operations gallery (L1), then return to the office (G). Finish patching or unplug any connected loose ends before boarding. The campaign clock keeps running during exploration. Pick a stop to board. The cabin display follows the trip and the doors reopen after the simulation confirms arrival. Reduced motion shortens the entry and exit animations.

| Default controls | Action |
| --- | --- |
| WASD, ZQSD or arrows | Walk, hold Shift to run or Ctrl to sneak |
| Mouse wheel, middle drag | Zoom or pan. One step out from the default zoom frames the entire floor. Walking resumes camera follow. |
| E, Esc | Use nearby equipment, close a panel or leave the session |
| Drag on the 3D model, scroll, double-click | Rotate, zoom, reset the inspection camera |
| Hover a port row, Alt + number | Highlight its socket, connect or remove a lead |
| Ctrl/Cmd + F, Ctrl/Cmd + L | Filter previous output, clear the screen |
| Ctrl + R, Ctrl + U | Recall the last matching command, clear the current line |
| I, G | Inventory and equipment. In operations, G opens Dispatch or the Field kit. |
| Tab, ?, Up/Down in a console | Complete, request help, recall history |
| P, V, F3, F4 | Frames, cameras, security and SIEM |
| F6 in sandbox | Tab cycles slots, S saves, L restores. Esc from the floor saves the physical world automatically. |

Tab completes a command, argument or simulated path up to the caret. For multiple choices the first press shows matches and extends the common prefix. Tab and Shift+Tab then cycle through the list. The terminal keeps keyboard input active after Enter. Its command history and shell state are separate for each machine. Esc leaves the console open in the current mission. The command `exit` leaves the current mode or ends the session at the top level. Select a shortcut to put a command in the input line, then press Enter to run it.

The camera adjusts to the floor dimensions and window aspect ratio. Walking never changes the zoom. The two widest views keep the full cutaway in frame during movement. The lift keeps the selected zoom step. One wheel step out from the starting view reveals the service bridges and railway below the floor.

The scenery beyond the cutaway is non-interactive. Freight wagons carry coolant beneath B1. Maintenance carts pass the glass offices on G. Inspection drones fly between rooftop signs above the city on L1. Reduced motion freezes the exterior traffic, machinery, parallax and animated lights and disables rain and vapor. Turn off Enhanced lighting to simplify the exterior geometry and remove vehicle, particle and light scatter effects.

The floor channel connects each mapped wall jack to its patch panel. Regular moving lights indicate a live link. Brighter directional bursts mark newly captured frames. The packet inspector shows the stream and cable IDs observed by the simulation. Turn on reduced motion or reduced flashing in Settings for static indicators. Disable **Enhanced lighting** to skip the shadow map, ambient occlusion, particle effects and extra wall lights. Mute sound silences the room and interaction audio.

Run the live chapter regression with `godot --headless --path client --script res://tests/test_live_mission.gd`. The test uses an empty progress key to leave campaign records untouched.

## Operations

Both six-mission tracks use the same tower. The desk is on G, pumps are on B1, and dispatch and weather are on L1. Team commands run at local workstations. Tab completes actions and targets. The exercise never connects to external hosts.

| Sentinel · Blue | Phantom · Red |
| --- | --- |
| First Shift | Visitor |
| False Alarm | Restricted Area |
| Patient Zero | Silent Corridor |
| Blackout | Broken Chain |
| Insider | Ghost File |
| Last Line | Midnight Protocol |

**Sentinel** — Press G for the dispatch log or F4 for the incident list. Use `soc alerts`, `soc health`, `soc timeline` and `soc inspect <host>` to review reports. For authorized work, use `soc dismiss <host>`. For a fault, use `soc isolate <host>`, then open the affected station. Choose `soc patch <host>` or `soc restore <host>` based on the evidence. Repairs take four or six seconds. Use `soc release <host>` and `soc resolve <host>` to verify the service. Losing all four services for 15 seconds ends a run. Scoring awards 35 points for objectives, 25 for uptime, 20 for speed, 10 for diagnosis and 10 for continuity. Finish with at least 90% uptime and no errors for *Steady hand*.

**Phantom** — Press G to choose a kit before the first task. Use `op intel`, `op map` and `op inventory` at a workstation. Validate the ordered checkpoints with `op access`, `op relay` or `op collect`. Return to reception for `op extract`. Running and striped tiles add suspicion. The optional stamp costs one charge and closes at 75% suspicion. Check `op heat` and the mission limit. Scoring awards 35 points for objectives, 25 for stealth, 20 for extraction, 10 for resource use and 10 for the stamp. Return with the stamp under 50% suspicion for *Ghost courier*.

Run `python tools/build_campaign_pack.py` after editing scenario metadata. Run `python -m pytest -q tests/test_operations.py` for all 12 routes and `godot --headless --path client --script res://tests/test_live_operations.gd` for both openers through the client.

## Classic scenarios and scoring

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

### Host-side tools

Run these commands from the repository root with the virtual environment active.

| Tool | Example |
| --- | --- |
| Validate scenario YAML and its referenced files | `patchpanel-validate scenarios/campaign/01-small-office-lan-and-cabling.yaml` |
| Check seeded patrols, detection and SIEM replay outcomes | `python -m pytest -q tests/test_deterministic_replay.py` |

## Architecture

See the [renderer design](docs/decisions/0001-renderer.md) and [bridge protocol](docs/bridge-protocol.md) for the boundary between the client and the simulation.

| Location | Responsibility |
| --- | --- |
| [client](client/) | Godot scenes, actors, consoles, room rendering, sound and player settings |
| [bridge](src/patchpanel/bridge/) | Python sidecar, game commands, simulation updates and in-memory console sessions |
| [runtime](src/patchpanel/runtime/) | Scenario state and mission setup shared by the bridge and regression tests |
| [core](src/patchpanel/core/) | Loads the physical topology, resolves cable and panel connections, publishes link events, evaluates objectives, tracks outcomes, and scores completed missions. |
| [network](src/patchpanel/network/) | Models hosts, switching, VLANs, routing, firewall rules, port security, and RADIUS admission. |
| [packets](src/patchpanel/packets/) | Defines structured frames and protocol payloads, bounded interface captures, display filters, and packet summaries. |
| [ad](src/patchpanel/ad/) | Stores domain accounts and groups, authenticates users, evaluates permissions and policies, and records security events. |
| [cli](src/patchpanel/cli/) | Parses IOS and Linux commands and applies them to the selected device or host state. |
| [siem](src/patchpanel/siem/) | Collects telemetry on the simulation clock, evaluates detection rules, correlates incidents, and tracks triage and response. |
| [core/editor](src/patchpanel/core/editor/) | Stores map elements and edit history. Validates map data and YAML exports. |
| [campaign](scenarios/campaign/) and [skirmish](scenarios/skirmish/) | Define briefings, time limits, topology paths, layout coordinates, initial settings, and objectives. Each scenario's topology path is relative to its YAML file. |
| [tests](tests/) | Covers individual models, command handlers, UI interactions, and playable scenario outcomes. |

For an end-to-end example, Chapter 1's inventory calls the cabling model when a lead is plugged in. The model follows the patch panel's rear wiring and updates the connected interfaces. IOS reads those interfaces, and the mission monitor evaluates their link state alongside the switch's VLAN configuration. The debrief reads the monitor's final results. [Chapter 1 definition](scenarios/campaign/01-small-office-lan-and-cabling.yaml) · [Integration test](tests/test_campaign_chapter_one.py)

## Run the tests

```sh
python -m pytest -q
python -m pytest -q tests/test_campaign_chapter_one.py
```

Run the scenario regression subset with `python -m pytest -q -m v1`.

Run Godot tests from the project root, for example `godot --headless --path client --script res://tests/test_live_lift.gd`. Use a disposable user profile for integration tests that save game preferences.

Released under the [PatchPanel Player License](LICENSE). See [credits](CREDITS.md).
