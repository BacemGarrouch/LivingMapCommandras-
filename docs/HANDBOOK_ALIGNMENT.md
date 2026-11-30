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
| E-STOP (Handshake 1) | none | both options: zero `Twist` on `/writer`, `/executor`, `/firebot` `cmd_vel` (a), and latched `/robot_estop` String JSON `{engaged, robots, request_id}` (b) | ✅ decided 30 Nov; robot team must agree the `/robot_estop` payload |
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
| 4.1 Strip simulation controls from the operator UI | ✅ | `LIVING_MAP_UI_MODE=operations` hides the harness link, outcome selector and "Run full demo"; the server answers 403/404 to every simulation endpoint. Default stays `demo` for the Phase 1 jury run |
| 4.2 Telemetry bar (green > 12 V, red < 11.1 V) | ✅ | "FireBot battery", "RescueBot battery" as in the handbook |
| 4.3 Fire pin turns green, triage badge, gas 2 m ring | ✅ | |
| 4.4 E-STOP: zero velocity within 50 ms | ✅ in code, unmeasured on ROS | zero `Twist` published before the HTTP answer, timing reported in the UI; not measured under ROS here |
| 4.5 Report with the four deliverables, print preview | ✅ | all four sections, built from received data only |

## Decisions taken (30 November 2026, command team lead)

1. **E-STOP: both paths.** Direct zero `Twist` on each robot's `cmd_vel` for the 50 ms target,
   streamed at 20 Hz while engaged, plus the latched stop relayed by the gateway on the
   handbook's shared `/robot_estop` topic so robots cancel their Nav2 goals and stay stopped.
   **To agree with the robot team:** the `/robot_estop` message is a `std_msgs/String` carrying
   JSON `{"engaged": bool, "robots": [ids], "request_id": str}`; a robot obeys only if its ID is
   listed, and stays stopped until a message with `engaged: false` names it.
2. **Operations mode switch** for Task 4.1, off by default so the Phase 1 demo is unchanged.
3. **Handbook names in the UI:** FireBot and RescueBot. Robot IDs (`firebot`, `executor`) and
   every topic name are unchanged.

## Still open

- Task 1.5: publish RSSI on `/living_map/radio/link_quality` (physical-phase task).
- Task 2.2: auto-dispatch when the Writer reaches HOME outside the automatic sequence.
- Handshake 3 / Task 3.2: the simulation spawns the rescue robots 2 m from the Writer's origin;
  the physical robots must start on the same entrance datum.
