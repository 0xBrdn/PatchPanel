# Terminal reference

Press **E** near a workstation or rack. The prompt identifies the device and mode. Commands affect only the loaded simulation. For available completions press **Tab**, then cycle with **Tab** or **Shift + Tab**. **↑ / ↓** scroll through that device's history. **Ctrl + U** clears a line. **Ctrl/Cmd + L** clears the screen. **Ctrl/Cmd + F** searches output. **Esc** returns to the floor.

The team consoles use their own verbs. In a classic mission, check whether you opened a switch or a Linux workstation. Replace names in angle brackets with the values from the current mission.

## Sentinel · Blue

| Command | Result |
| --- | --- |
| `soc help` | List valid actions and assigned hosts. |
| `soc alerts`, `soc incidents` | Compare open reports with all tickets, including closed ones. |
| `soc health`, `soc timeline` | Review station health and the recent event log. |
| `soc inspect <host>` | Read evidence before taking action. |
| `soc dismiss <host>` | Confirm a scheduled maintenance job on a connected station. |
| `soc isolate <host>` | Disconnect the affected interface. This reduces availability. |
| `soc patch <host>`, `soc restore <host>` | At the isolated station, start a four-second patch or six-second restore. The wrong diagnosis costs points. |
| `soc release <host>`, `soc resolve <host>` | Reconnect a repaired station, then close its ticket after service returns. |

## Phantom · Red

| Command | Result |
| --- | --- |
| `op help`, `op status`, `op intel` | Show available actions, current checkpoint and optional stamp location. |
| `op map`, `op objectives` | Show visited areas and route progress. |
| `op kit courier`, `op kit scout` | Choose three standard charges or two stronger boosts. The kit locks at the first task or charge spent. |
| `op inventory`, `op heat` | Check remaining charges, stamp and the mission's suspicion limit. |
| `op access`, `op relay`, `op collect` | Confirm the next scripted checkpoint at the indicated online workstation. These add 4, 9 and 7 suspicion points respectively. |
| `op boost` | Spend a charge to reduce existing suspicion by 8 points or 15 with Scout. |
| `op stamp` | Spend one charge at the bonus station while suspicion is below 75%. |
| `op extract` | Complete the route at the final station. |

## Classic example · staff VLAN

After patching the desk to J1 and verifying the rack lead, open SW1. Enter one line at a time. The prompt changes as you move between modes.

```text
enable
configure terminal
vlan 20
exit
interface Gi0/1
switchport access vlan 20
```

The mission checks the simulated port and VLAN. A correct configuration still needs a working physical connection.

## IOS switches and routers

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

## Linux hosts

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
| Close the shell | `exit` |

The packet inspector and `tcpdump` share a filter parser. Try `arp`, `host 192.0.2.10`, or `udp and dst port 53`. An empty result can mean that the selected interface has no captured traffic matching the filter. In the archive mission, select `archive-srv/eth0` to inspect its recorded ARP request.

The directory exercises also include simulated directory lookups and pre-recorded security events. The incident timeline and field guide identify which station to review. In-game commands never execute a shell on the player's computer.

[Field guide](gameplay.md) · [Back to PatchPanel](../README.md)
