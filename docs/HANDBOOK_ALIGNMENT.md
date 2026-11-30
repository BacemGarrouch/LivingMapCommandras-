# Alignment with the original repository and the Command & Control handbook

Checked on 30 November 2026 against:

- **Original:** `github.com/ieee01/tsyp_RAS_ph1`, HEAD `aeb0127` (5 Oct 2026). Same three
  commits as the `tsyp_RAS_ph1` folder in the project archive.
- **Command team work in progress:** the uncommitted edits in that archive folder (fleet
  orchestrator, watchdog, transport, mock robot, E-STOP, `fleet.yaml`, `serial.yaml`).
  Every one of them is present in this tree; nothing was dropped by the merge.
- **Handbook:** `command_team_handbook.pdf` (three handshakes, tasks 1.1–4.5).

Legend: ✅ aligned · ⚠️ deviates (decision needed) · ⛔ gap (not implemented anywhere)

## Interfaces the robot team depends on

| Item | Original | This tree | Status |
|---|---|---|---|
| 33-byte frame, `!BBHHHIhhhHBBBHHH`+CRC-32 | yes | unchanged | ✅ |
| `/living_map/inside/mission_brief` (MissionBrief) | yes | unchanged | ✅ |
| `/living_map/inside/{robot_id}_status` (RobotStatus) | yes | unchanged | ✅ |
| `RobotStatus` fields | no `at_entrance` / `return_failed` | adds both (command-team edit, kept) | ✅ additive; robot team must rebuild interfaces |
| Seed batch, beacon write/confirm, map topics | yes | unchanged | ✅ |
| E-STOP (Handshake 1) | none | `/living_map/inside/estop`, String JSON `{engaged, robots, request_id}`, latched | ⚠️ neither option (a) nor (b) of the handbook; see below |
| Universal entrance datum (Handshake 3) | rescue robots spawn 2 m off the Writer origin with their own odometry origin | unchanged | ⚠️ the Phase 1 simulation does not follow Handshake 3; matters for the physical phase |

## Handbook tasks

| Task | Status | Notes |
|---|---|---|
| 1.1 Protocol | ✅ | `tests/test_protocol.py` passes |
| 1.2 Serial listener | ✅ | `tools/test_serial_radio.py` (needs hardware) |
| 1.3 Serial → gateway | ✅ | `SerialTransport` feeds `on_packet`; not hardware-tested |
| 1.4 Dedup (LRU 4096, not time-based) | ✅ | default `DedupCache()`; the standalone simulator now uses the same cache |
| 1.5 RSSI on `/living_map/radio/link_quality` | ⛔ | RSSI reaches the dashboard inside the gateway snapshot (`network.last_rssi_dbm`); the topic itself is not published |
| 2.1 Priority (fire first, severity, freshness) | ✅ | `MISSION_TYPES = [4, 1]`; end-to-end test checks severity order |
| 2.2 Dispatch on "Dispatch Fleet" or Writer HOME | ⚠️ | automatic on HOME only in the automatic sequence; in manual mode the operator must press Dispatch |
| 2.3 Fire first, rescue held at entrance | ✅ | rescue robot briefed only after the fire robot reports back (or could not get back / 10 min safety net) |
| 2.4 15 s watchdog → COMMUNICATION_LOST | ✅ | ROS node and standalone runtime |
| 2.5 Mock robot | ✅ | `tools/mock_robot.py` (ROS) |
| 2.6 request_id, 8 s × 5 retries, stale snapshot rejection | ✅ | ROS node and standalone runtime; tested |
| 2.7 Fleet in `config/fleet.yaml` | ✅ | ROS node and standalone runtime; tested |
| 2.8 Reassign on failure | ✅ | `_try_reassign`; tested |
| 3.1 GPS anchor | ✅ | arena coordinates still to be set |
| 3.2 Entrance datum | ⚠️ | see Handshake 3 above |
| 3.3 SLAM map, TRANSIENT_LOCAL | ✅ | |
| 3.4 Keep-outs 2.0 / 1.8 / 0.7 m, lethal = 100 | ✅ | standalone test checks robots never enter them |
| 3.5 Standoff vector (10,5)+2 m@0° → (12,5) | ✅ | explicit test added |
| 4.0 `python -m living_map_command_post.web` without ROS | ✅ | serves a static/recorded state; live updates need `./scripts/run_standalone.sh` |
| 4.1 Strip simulation controls from the operator UI | ⚠️ | `/` still links to `/harness` and keeps the Writer-outcome selector and "Run full demo" (which injects faults); all other fault buttons are harness-only |
| 4.2 Telemetry bar (green > 12 V, red < 11.1 V) | ✅ | labels renamed "Fire robot / Rescue robot battery" (handbook says FireBot / RescueBot) |
| 4.3 Fire pin turns green, triage badge, gas 2 m ring | ✅ | |
| 4.4 E-STOP: zero velocity within 50 ms | ⚠️ | see below |
| 4.5 Report with the four deliverables, print preview | ✅ | all four sections, built from received data only |

## The E-STOP deviation

The handbook leaves the E-STOP contract to an agreement with the robot team: (a) zero `Twist`
on each robot's own `cmd_vel`, or (b) a shared `/robot_estop` topic, and asks for zero velocity
within 50 ms (Task 4.4).

The merged tree implemented (a) by publishing straight from the command post. I replaced it
with a latched broadcast relayed by the gateway, because in the Phase 1 simulation the command
post sits behind the satellite link and the radio boundary (architecture rule 3). A single zero
`Twist` was also overridden by Nav2 at once, and the endpoint always answered "all robots halted".

That replacement is a contract change the robot team has not agreed to, and it cannot meet
50 ms through a 600 ms simulated link. In the physical setup of Handshake 2 (Wi-Fi at the
entrance), a direct path is realistic. Options:

1. **Keep the relay, rename to `/robot_estop`** (handbook option b), keep the latch and the
   "who heard it" report.
2. **Both paths:** direct zero `Twist` on each `cmd_vel` for the 50 ms target, plus the latched
   broadcast so Nav2 goals are cancelled and nothing resumes by itself.
3. **Keep as is** and record the decision with the robot team.
