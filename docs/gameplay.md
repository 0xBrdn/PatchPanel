# Field guide

Choose **Blue** for Sentinel or **Red** for Phantom. **Continue** finds the first unlocked, unfinished operation for that team. **Missions** lets you switch tracks. **Classics** keeps the original eight chapters (including the tutorial), eight skirmishes, unlock requirements and progress keys. The launch button names the team for each classic exercise.

For the original tutorial choose **Missions → Classics → Day one**. Follow the amber ring to the workstation. Press **E** and click a port or use **Alt + its row number**. Connect the other end at the wall jack. Open the rack and press **Enter** to run each suggested command. The objectives and debrief reflect the simulation's confirmed results.

## Controls and settings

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
| F1, F5 | Toggle the terminal or the floor layout editor when available. |
| I, G | Inventory and equipment. In operations, G opens Dispatch or the Field kit. |
| Tab, ?, Up/Down in a console | Complete, request help, recall history |
| P, V, F3, F4 | Frames, cameras, security and SIEM |
| F6 in sandbox | Tab cycles slots, S saves, L restores. Esc from the floor saves the physical world automatically. |

Tab completes a command, argument or simulated path up to the caret. For multiple choices the first press shows matches and extends the common prefix. Tab and Shift+Tab then cycle through the list. The terminal keeps keyboard input active after Enter. Its command history and shell state are separate for each machine. Esc closes the console view. Reopen the same station to resume its session. The command `exit` leaves the current mode or ends the session at the top level. Select a shortcut to put a command in the input line, then press Enter to run it.

The camera adjusts to the floor dimensions and window aspect ratio. Walking never changes the zoom. The two widest views keep the full cutaway in frame during movement. The lift keeps the selected zoom step. One wheel step out from the starting view reveals the service bridges and railway below the floor.

The scenery beyond the cutaway is non-interactive. Freight wagons carry coolant beneath B1. Maintenance carts pass the glass offices on G. Inspection drones fly between rooftop signs above the city on L1. Reduced motion freezes the exterior traffic, machinery, parallax and animated lights and disables rain and vapor. Turn off Enhanced lighting to simplify the exterior geometry and remove vehicle, particle and light scatter effects.

The floor channel connects each mapped wall jack to its patch panel. Regular moving lights indicate a live link. Brighter directional bursts mark newly captured frames. The packet inspector shows the stream and cable IDs observed by the simulation. Turn on reduced motion or reduced flashing in Settings for static indicators. Disable **Enhanced lighting** to skip the shadow map, ambient occlusion, particle effects and extra wall lights. Mute sound silences the room and interaction audio.

The directional pad also moves the operator. On a controller, A interacts, X runs, B sneaks, Start closes and the left shoulder opens the kit. A keyboard is still needed for text commands.

## Operations

The tower has four workstations across three floors. Find the support desk in the office, pumps in the cooling plant, dispatch and weather upstairs. The amber target indicates the next interaction. Press **G** for your role's tools. The clock continues in the lift and at a terminal.

**Sentinel** — Press G for the dispatch log or F4 for the incident list. Use `soc alerts`, `soc health`, `soc timeline` and `soc inspect <host>` to review reports. For authorized work, use `soc dismiss <host>`. For a fault, use `soc isolate <host>`, then open the affected station. Choose `soc patch <host>` or `soc restore <host>` based on the evidence. Repairs take four or six seconds. Use `soc release <host>` and `soc resolve <host>` to verify the service. Losing all four services for 15 seconds ends a run. Scoring awards 35 points for objectives, 25 for uptime, 20 for speed, 10 for diagnosis and 10 for continuity. Finish with at least 90% uptime and no errors for *Steady hand*.

**Phantom** — Press G to choose a kit before the first task. Use `op intel`, `op map` and `op inventory` at a workstation. Validate the ordered checkpoints with `op access`, `op relay` or `op collect`. Return to reception for `op extract`. Running and striped tiles add suspicion. The optional stamp costs one charge and closes at 75% suspicion. Check `op heat` and the mission limit. Scoring awards 35 points for objectives, 25 for stealth, 20 for extraction, 10 for resource use and 10 for the stamp. Return with the stamp under 50% suspicion for *Ghost courier*.

### Your first shift

- **B01 · First Shift**. Visit the desk on G, open the report with `soc inspect desk-pc`, then isolate the line. The evidence mentions a verified backup. Restore the desk locally, wait for the repair, release the line and resolve the ticket. Check the service indicator before closing.
- **R01 · Visitor**. Pick a kit at reception, take the lift to L1 and find Dispatch. Confirm the seal with `op collect`. Return to the support desk on G and use `op extract`. A seal in the inventory alone will not finish the run.
- **Debrief**. Read the score breakdown and missed objectives. Each operation track unlocks its own next mission. A replay starts a fresh world. Continue opens an unlocked unfinished operation for the selected team.

## Mission directory

Times below are the limits on the simulation clock. The three tracks have independent progression. Skirmishes can be played in any order. Classic scenarios select their authored role even if you last played the opposite team.

### Sentinel

| Mission | Team | Clock | Assignment |
| --- | --- | ---: | --- |
| [B01 · First Shift](../scenarios/operations/b01-first-shift.yaml) | Blue | 5:00 | Bring the support desk back online. |
| [B02 · False Alarm](../scenarios/operations/b02-false-alarm.yaml) | Blue | 5:00 | Separate a maintenance job from a real fault. |
| [B03 · Patient Zero](../scenarios/operations/b03-patient-zero.yaml) | Blue | 6:00 | Stop a fault from spreading up the tower. |
| [B04 · Blackout](../scenarios/operations/b04-blackout.yaml) | Blue | 6:00 | Recover cooling and restore the operations gallery. |
| [B05 · Insider](../scenarios/operations/b05-insider.yaml) | Blue | 6:00 | Compare three reports against approved work orders. |
| [B06 · Last Line](../scenarios/operations/b06-last-line.yaml) | Blue | 8:00 | Protect all three floors during the shift change. |

### Phantom

| Mission | Team | Clock | Assignment |
| --- | --- | ---: | --- |
| [R01 · Visitor](../scenarios/operations/r01-visitor.yaml) | Red | 5:00 | Collect the visitor seal and return to reception. |
| [R02 · Restricted Area](../scenarios/operations/r02-restricted-area.yaml) | Red | 5:00 | Earn a pass for the upper gallery. |
| [R03 · Silent Corridor](../scenarios/operations/r03-silent-corridor.yaml) | Red | 5:00 | Complete the basement circuit under 50% suspicion. |
| [R04 · Broken Chain](../scenarios/operations/r04-broken-chain.yaml) | Red | 6:00 | Rebuild a three-floor signal route. |
| [R05 · Ghost File](../scenarios/operations/r05-ghost-file.yaml) | Red | 6:00 | Return two archive fragments to the desk. |
| [R06 · Midnight Protocol](../scenarios/operations/r06-midnight-protocol.yaml) | Red | 7:00 | Complete the midnight handoff before lockdown. |

### Classics

| Mission | Team | Clock | Assignment |
| --- | --- | ---: | --- |
| [00 · Day One](../scenarios/campaign/00-day-one.yaml) | Blue | 5:00 | Learn movement, cable handling and the terminal at J1. |
| [01 · Small Office LAN and Cabling](../scenarios/campaign/01-small-office-lan-and-cabling.yaml) | Blue | 15:00 | Restore a desk link through a wall jack and patch panel. Assign its switch port to the staff VLAN. |
| [02 · VLANs, Trunks and Perimeter ACLs](../scenarios/campaign/02-vlans-trunks-and-perimeter-acls.yaml) | Blue | 20:00 | Carry the required VLANs between switches, restrict perimeter traffic, and harden the server. |
| [03 · 802.1X, RADIUS and Mini-AD](../scenarios/campaign/03-802.1x-radius-and-mini-ad.yaml) | Blue | 20:00 | Authenticate a staff workstation and verify the directory's rejection of an unregistered visitor. |
| [04 · Live Breach and Incident Response](../scenarios/campaign/04-live-breach-and-incident-response.yaml) | Blue | 5:00 | Correlate a capture with a switch port and a directory event. Contain the incident while keeping the archive connected. |
| [05 · Supply Chain and Pivot VPN](../scenarios/campaign/05-supply-chain-and-pivot-vpn.yaml) | Blue | 10:00 | Compare vendor and delivery logs, then restrict management traffic while preserving deliveries. |
| [06 · Ransomware Containment](../scenarios/campaign/06-ransomware-containment.yaml) | Blue | 5:00 | Use SIEM reports to isolate affected file servers before the containment deadline. |
| [07 · Physical-to-Domain Exercise](../scenarios/campaign/07-red-team-full-physical-to-domain-takeover.yaml) | Red | 5:00 | Enter the exercise suite and connect a review terminal to replay a recorded directory incident under a detection ceiling. |

### Skirmishes

| Mission | Team | Clock | Assignment |
| --- | --- | ---: | --- |
| [01 · Rogue Jack](../scenarios/skirmish/01-rogue-jack-in-meeting-room-b.yaml) | Blue | 10:00 | Trace the unapproved appliance at B-12 and protect other desks. |
| [02 · DHCP and ARP Conflicts](../scenarios/skirmish/02-dhcp-spoof-and-arp-poisoning.yaml) | Blue | 15:00 | Resolve DHCP and gateway conflicts in Meeting Room B. |
| [03 · Broken 802.1X Supplicant](../scenarios/skirmish/03-broken-802.1x-supplicant.yaml) | Blue | 10:00 | Match the staff workstation identity to the admission policy. |
| [04 · Directory Group Change](../scenarios/skirmish/04-ad-privilege-escalation.yaml) | Blue | 10:00 | Investigate the unexpected directory group change. |
| [05 · Camera Blind Spot Run](../scenarios/skirmish/05-camera-blind-spot-run.yaml) | Red | 1:30 | Reach the gallery coffee machine within the detection limit. |
| [06 · Staff Crossing](../scenarios/skirmish/06-badge-clone-and-tailgate.yaml) | Red | 1:30 | Follow the scripted staff crossing into the studio. |
| [07 · Service Ticket Replay](../scenarios/skirmish/07-kerberoast-the-service-account.yaml) | Red | 1:30 | Connect a review terminal and examine the service-ticket replay. |
| [08 · SPAN and DAI Defense](../scenarios/skirmish/08-span-and-dai-defense.yaml) | Blue | 2:00 | Mirror the guest port and apply ARP inspection. |

## Sandbox and editor

Choose **Small office**, **Perimeter network** or **Data center**. These start without a mission timer. Each preset has its own save directory and an automatic slot plus three manual slots. Use **F6** to manage slots. Save before testing a major wiring change. Leaving through the menu requests an autosave. The physical world is saved separately from campaign results.

**Editor** opens a sandbox with the layout tools. Export writes a new `layout-<timestamp>.yaml` to the Godot user directory and displays its location. Review that file before incorporating a layout into an authored scenario.

## When something looks wrong

| Symptom | Check |
| --- | --- |
| The lift will not leave | Finish the cable run. A half-connected lead cannot travel between floors. |
| A port stays dark | Check both physical endpoints, the rear connection and interface state before changing the VLAN. |
| A ticket will not close | Confirm inspection, local repair, release and a working physical link. |
| A command is missing | Check the selected machine, team and console mode. Use Tab or the [terminal reference](terminal.md). |
| The simulation cannot start | Extract the whole release, keep the application files together and check executable permissions. Source users should verify the virtual environment. |

[Back to PatchPanel](../README.md) · [Technical guide](architecture.md)
