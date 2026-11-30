# LivingMap Unified Architecture

> This document describes the architecture of the unified LivingMap system after
> merging three team repositories into a single coherent ROS 2 workspace.

## System overview

LivingMap is a spatial memory system for emergency robots operating in GPS-denied
underground environments. A Writer robot explores a mine, detects events (victims,
gas, fire), and deploys radio beacons that persist what happened, where to go, and
when the memory was written. Those beacons relay through a mesh to a gateway at
the mine entrance. A command post outside the mine uses the inherited memories to
brief Executor and Fire robots, which resolve events and write results back.

```
+================================================================+
|                     MINE (GPS-DENIED)                           |
|                                                                |
|  [Writer] --explores--> [Events] --deploys--> [Beacons]        |
|      |                           |              |               |
|      |  SLAM/Nav2                |  33-byte CRC |  Mesh relay   |
|      v                           v              v               |
|  [Writer Node]            [Beacon Store]  [Radio Mesh]         |
|                                               |                 |
+===============================================|=================+
                                                |
                                         [Gateway Node]
                                         (entrance boundary)
                                                |
+===============================================|=================+
|                              GATEWAY          |                 |
|  [Gateway] <--translates-- RF frames --> ROS msgs               |
|  [Link Sim] <--models--> satellite/long-distance link           |
|  [Writer Return Pub] --> /living_map/writer_return_request      |
+===============================================|=================+
                                                |
                                         [Command Post]
                                         (outside network)
                                                |
+===============================================|=================+
|                     COMMAND POST                                |
|  [State Manager] <--snapshots-- gateway telemetry               |
|  [Demo Controller] <--staged FSM--> fleet orchestration         |
|  [Web Dashboard] <--FastAPI/WebSocket--> browser UI             |
|  [E-STOP] --> zero cmd_vel + latched /robot_estop via gateway  |
|  [Report] --> printable evidence report from received data     |
+================================================================+
```

## Package map (12 ROS 2 packages)

| Package | Type | Role |
|---|---|---|
| `living_map_interfaces` | msg/srv | 7 message types + 4 service types defining the ROS interface contract |
| `living_map_writer` | Python node | Exploration supervisor: SLAM, frontier exploration, Nav2, stuck detection, battery-aware return |
| `living_map_executor` | Python node | Mission inheritance: beacon graph navigation, hazard keep-out, timed actions, write-back |
| `living_map_beacons` | Python lib | 33-byte beacon protocol (encode/decode/CRC), placement policy, aging/freshness, persistent store |
| `living_map_radio` | Python node | RF mesh simulation: wall-aware propagation, relay topology, RSSI modelling |
| `living_map_gateway` | Python node | Communication boundary: RF frame translation, deduplication, snapshot forwarding, writer return publisher |
| `living_map_link_sim` | Python node | Long-distance link model: store-and-forward, seeded packet loss, bandwidth/latency simulation |
| `living_map_command_post` | Python node + web | Fleet dispatch, demo controller, FastAPI web server, WebSocket telemetry, E-STOP, jury report |
| `living_map_dashboard` | CMake (web assets) | Browser UI: canvas map, telemetry bar, fault injection harness, mission report generator |
| `living_map_events` | Python node | Event zone sensing: configured victim/gas/fire detection from Gazebo world |
| `living_map_sim` | CMake (assets) | Gazebo world (mine.sdf), robot models (writer/executor/firebot), RViz config |
| `living_map_bringup` | CMake + launch | Launch orchestration: demo.launch.py, navigation.launch.py, startup guards |

## Data flow

1. **Explore**: Writer explores the mine using frontier-based exploration with SLAM Toolbox
2. **Record**: Event sensor detects victims/gas/fire; Writer deploys beacons at standoff positions
3. **Relay**: Beacons form a mesh; radio node simulates wall-aware RF propagation
4. **Translate**: Gateway receives RF frames, decodes to ROS messages, deduplicates
5. **Forward**: Link sim forwards snapshots through the long-distance link to the command post
6. **Brief**: Command post selects robot + target, sends MissionBrief via gateway
7. **Resolve**: Executor/Fire robot navigates inherited beacon graph, performs action, writes RESOLVED
8. **Return**: Robot returns to entrance; `at_entrance` and `return_failed` status reported

## Fleet state machine

```
IDLE --> FIRE --> FIRE_RETURN --> RESCUE --> RESCUE_RETURN --> COMPLETE
  |        |          |              |             |
  +--------+----------+--------------+-------------+------> FAILED
  |                                                        |
  +--------------------------------------------------------> HALTED (E-STOP)
```

- **FIRE**: Fire robot dispatched to extinguish fire; must complete before victims
- **FIRE_RETURN**: Fire robot returns to entrance; `at_entrance` confirmed
- **RESCUE**: Rescue robot dispatched for victims in priority order
- **RESCUE_RETURN**: Rescue robot returns to entrance
- **COMPLETE**: All objectives resolved and robots returned
- **FAILED**: Robot could not complete (stuck, destroyed, communication lost)
- **HALTED**: Emergency stop triggered; no auto-resume

## Communication architecture

### Beacon protocol (33 bytes)

Network byte order, struct format `!BBHHHIhhhHBBBHHHI` (authoritative definition:
`living_map_beacons/protocol.py`; field semantics in [beacon_protocol.md](beacon_protocol.md)).

| Field | Type | Bytes | Description |
|---|---|---:|---|
| Protocol version | uint8 | 1 | 2 (v2 wire format) |
| Flags | uint8 | 1 | Role / place-type bits: JUNCTION, RELAY, STANDOFF, ENTRANCE, BREADCRUMB, RESOLVED, CORRIDOR, DEAD END |
| Mission ID | uint16 | 2 | Mission the memory belongs to |
| Beacon ID | uint16 | 2 | Unique identifier |
| Sequence | uint16 | 2 | Increments on every update of the same memory (used for duplicate suppression) |
| Timestamp | uint32 | 4 | Unix seconds when the memory was written (WHEN) |
| X, Y | int16 × 2 | 4 | Beacon position in the Writer map frame, **centimetres** |
| Bearing | int16 | 2 | Centi-degrees, counter-clockwise from map +X (guidance vector) |
| Range | uint16 | 2 | Centimetres to the event (standoff) or to the next beacon |
| Event type | uint8 | 1 | 0 NAV, 1 VICTIM, 2 GAS, 3 BLOCKED PATH, 4 FIRE |
| Severity | uint8 | 1 | Event severity |
| Confidence | uint8 | 1 | Percent, 0–100 |
| Previous / next | uint16 × 2 | 4 | Chain references: the way out / the way in |
| TTL | uint16 | 2 | Time-to-live in **seconds** (used by information aging) |
| CRC32 | uint32 | 4 | IEEE CRC-32 over the first 29 bytes |

### Radio transport layers

- **SimTransport**: In-process frame passing for testing
- **SerialTransport**: pyserial with reconnection backoff for physical radio
- **FrameParser**: Resynchronization after garbage/corrupt frames, bounded buffer, RSSI trailer

### Long-distance link

The link sim models the satellite/microwave connection between the gateway and
the command post. It supports:
- Store-and-forward: snapshots queued during outages, delivered on restore
- Seeded packet loss: reproducible random drops for testing
- Bandwidth/latency modelling
- Cut/restore via harness UI or REST API

## Dashboard architecture

### Two views, one application

- **`/`** (Command Post): Read-only operational view for jury/operators
  - Live canvas map (occupancy grid) with robot trails, beacon memories, hazard zones
  - Telemetry bar (battery voltage, RSSI bars)
  - E-STOP button
  - Generate Mission Report button
  - Mission dispatch controls

- **`/harness`** (Simulation Harness): Full control for scenario setup
  - Everything from `/` plus:
  - Event placement bar (drag-and-drop victims/gas/fire)
  - Fault injection panel (destroy writer, stuck writer, destroy beacon, cut/restore link)
  - Restart simulation with speed/mode selection

The view is detected client-side: `HARNESS = location.pathname === '/harness'`

### E-STOP flow

Both options of handbook Handshake 1, agreed by the command team lead on 30 November 2026:

```
Browser button --> POST /api/estop {engaged: true}           (answers 202 "sent", never "stopped")
  1. Fast path (option a, Task 4.4): zero Twist on /writer/cmd_vel, /executor/cmd_vel,
     /firebot/cmd_vel, published before the HTTP answer (time reported in ms), then
     streamed at 20 Hz to every robot not yet reporting E_STOPPED while the stop is latched.
  2. Latched path (option b): DemoController latches, cancels automatic sequencing,
     drops pending commands, halts the fleet tracker, and sends
     {kind: "estop", engaged, request_id} over the uplink (retried every 3 s, same ID)
     --> gateway: refuses briefs/start/recall while engaged and publishes
         /robot_estop (std_msgs/String JSON {engaged, robots, request_id}, TRANSIENT_LOCAL)
         naming the robots the mesh can reach
       --> Writer: pauses exploration, zero cmd_vel, E_STOPPED
       --> Executors: cancel Nav2 goals, hold zero cmd_vel, E_STOPPED, mission -> failed
     <-- ack "E-STOP broadcast heard by ...; OUT OF REACH: ..." shown in the dashboard banner
```

Why both: zero `Twist` alone is overridden by the Nav2 controller on its next cycle and leaves
the goal active, while the latched path takes a satellite-link round trip and only reaches robots
in radio range. Together the robot gets zero velocity at once and drops its goal as soon as it
hears `/robot_estop`. A robot that never hears it is held only while the stream lasts: on release
it can resume its previous goal, and the release confirmation names such robots.

In the Phase 1 simulation the fast path reaches every robot directly through ROS; physically it
is the entrance Wi-Fi of Handshake 2 and only reaches robots within its coverage. Release is an
explicit, confirmed operator action and sends no zero velocity. The robot-side handling (Writer
and Executor nodes) and the command-post publishers have not been run under ROS in this
revision; the command-post logic, gateway decision and the standalone simulator are tested.

### Mission report

`buildMissionReportHTML()` produces a printable HTML document built only from
the telemetry the command post received:
1. **Mission Duration** and the command-post sequence, including any E-STOP
2. **Beacons Detected vs. Resolved** (fires and victims are objectives; gas and
   blocked paths are avoided, not resolved)
3. **Hazard Avoidance Verification**: closest approach of each rescue robot's
   reported trail to each hazard, against its keep-out radius (evidence from
   bounded trails, not proof)
4. **Robots Returned to the Entrance**: each robot's own `at_entrance` /
   `return_failed` report
5. A blank evaluator sign-off (no pre-ticked verdict)

## ROS interface contract

All nodes except the Gazebo bridges run in the `/living_map` namespace; relative names below are
resolved against it.

### Messages (7 defined)

| Message | Purpose | Used at runtime |
|---|---|---|
| `RobotStatus` | Robot ID, state, pose, heartbeat, detail, battery_percent, at_entrance, return_failed | Yes |
| `BeaconMemory` | Decoded beacon memory | Yes (beacons node) |
| `DetectedEvent` | Raw event detection from sensor zones | Yes (events, beacons) |
| `MissionBrief` | WHO/WHAT dispatch: robot, ordered `target_beacon_ids`, objective | Yes (gateway, executor) |
| `BeaconSeedBatch` | Beacon memories + Writer map delivered with the brief | Yes (gateway, executor) |
| `BeaconStatus` | Beacon health (hops, RSSI, destroyed flag) | Defined, **not yet used** |
| `NetworkStatus` | Gateway/mesh counters | Defined, **not yet used** (mesh state travels as JSON on `radio/topology`) |

### Services

| Service | Purpose | Used at runtime |
|---|---|---|
| `DeployBeacon` | Writer requests beacon placement (`deploy_beacon`, beacons node) | Yes |
| `ResetSystem` | Full system reset (`reset`, beacons node) | Yes |
| `StartMission` | (Defined for command-post dispatch) | **Not used**: missions travel as JSON over `link/command_post_tx` |
| `FailRobot` | (Defined for failure injection) | **Not used**: the harness calls std_srvs `writer/fail`, `writer/set_stuck`, `writer/set_enabled` |

### Key topics

| Topic (under `/living_map`) | Type | QoS | Publisher | Subscriber |
|---|---|---|---|---|
| `inside/rf_tx` | ByteMultiArray (33-byte frame) | default | Beacons | Radio |
| `gateway/rf_rx` | ByteMultiArray | default | Radio | Gateway |
| `inside/<robot>_status` (`writer`, `executor`, `firebot`) | RobotStatus | default | Robot | Radio (all robots), Gateway (writer) |
| `gateway/robot_status` | RobotStatus | default | Radio | Gateway |
| `gateway/map_rx` | OccupancyGrid | TRANSIENT_LOCAL, RELIABLE | Radio | Gateway |
| `radio/metrics`, `radio/topology` | Float32MultiArray / String (JSON) | default | Radio | Gateway |
| `inside/mission_brief` | MissionBrief | default | Gateway | Executors |
| `inside/<robot>_seed_batch` | BeaconSeedBatch | default | Gateway | Executor / fire robot |
| `inside/<robot>_beacon_write`, `inside/<robot>_beacon_confirmed` | ByteMultiArray / UInt16 | default | Executors | Radio / Gateway |
| `/living_map/writer_return_request` | Bool | TRANSIENT_LOCAL, RELIABLE | Gateway | Writer |
| `link/gateway_tx`, `link/command_post_tx`, `link/status` | String (JSON) / Bool | default | Gateway / Command Post / Link sim | Link sim / Gateway |
| `/robot_estop` | String (JSON `{engaged, robots, request_id}`) | TRANSIENT_LOCAL, RELIABLE | Gateway | Writer, Executors |
| `/<robot>/cmd_vel` (`writer`, `executor`, `firebot`) | Twist | default | Command Post (E-STOP fast path) | Robot |

## Configuration

All runtime parameters are in `config/`:

| File | Controls |
|---|---|
| `events.yaml` | Event positions (victims, gas, fire, blocked) |
| `fleet.yaml` | Dispatchable robots (capabilities, role) and mission-type priority order `[4, 1]`; loaded by the command post |
| `gps_anchor.yaml` | Map origin to WGS84 anchor and compass declination |
| `link.yaml` | Long-distance link parameters (latency, bandwidth, loss seed) |
| `rf.yaml` | RF propagation model (wall attenuation, range curve) |
| `serial.yaml` | Serial radio transport (port, baud, reconnect backoff) |
| `nav2/` | Nav2 controller/planner plugin configurations (writer, executor, firebot) |
| `slam/` | SLAM Toolbox parameters |

## Source repository contributions

| Source | Repository | Key contributions |
|---|---|---|
| Project 1 | `tsyp_RAS_ph1` | Complete base implementation: all 12 packages, beacon protocol, writer/executor/gateway nodes, radio mesh, link sim, bringup, sim assets, tests, docs |
| Project 2 | `LivingMapCommandras` | Enhanced dashboard: E-STOP button, telemetry bar, jury mission report, enhanced map markers (triage badges, gas rings, fire resolution), standalone dashboard mode, return_home action |
| Project 3 | `LivingMap-Member3` | Simulation harness UI: view-switching, event placement bar, fault injection panel, restart with speed/mode selection, link cut/restore controls |

The unified project uses Project 1 as the base (most complete implementation)
and layers Project 2 and Project 3 features on top. See
[CONFLICT_RESOLUTION.md](CONFLICT_RESOLUTION.md) for merge decisions.
