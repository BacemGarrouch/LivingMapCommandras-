# Merged Features List

> Complete catalogue of every feature in the unified LivingMap system, with source
> attribution. Features marked **P1** originated in Project 1, **P2** in Project 2,
> **P3** in Project 3. **Unified** means the feature was created or substantially
> modified during the merge.

## Writer robot

| Feature | Source | Description |
|---|---|---|
| Frontier-based exploration | P1 | BFS frontier detection on occupancy grid, goal selection avoiding visited areas |
| SLAM Toolbox integration | P1 | LiDAR-based mapping with SLAM Toolbox lifecycle management |
| Nav2 navigation | P1 | Full Nav2 stack: controller, planner, behavior server, velocity smoother |
| Stuck detection | P1 | Rolling window progress check; ignores rotation-only pauses |
| Battery-aware return | P1 | Sortie budget tracking; forces return when budget exhausted |
| Beacon deployment | P1 | DeployBeacon service; standoff placement at events, junctions, relays |
| Writer return request | Unified | Writer subscribes to `/living_map/writer_return_request` (Bool, TRANSIENT_LOCAL) |
| `at_entrance` reporting | P1 | Status field set true when writer state is HOME |
| `return_failed` reporting | P1 | Status field set true when return cannot complete |
| Demo fallback mode | P1 | `demo_fallback.py` for testing without Nav2 |
| Scan frames tool | P1 | `scan_frames.py` for debugging radio frame capture |
| Frontier explorer node | P1 | Standalone `frontier_node.py` for exploration without full writer stack |

## Executor / Fire robot

| Feature | Source | Description |
|---|---|---|
| Beacon graph navigation | P1 | Builds graph from inherited beacon memories; shortest path with hazard avoidance |
| Hazard keep-out | P1 | Gas/fire zones create exclusion radius; spatial edges respect predicates |
| Timed actions | P1 | Fire extinguishing and victim assistance are timed actions at standoff |
| Write-back (RESOLVED) | P1 | Robot writes RESOLVED flag into beacon memory after completing action |
| Mission brief processing | P1 | Receives MissionBrief, selects target, plans route |
| Beacon seed batch | P1 | Bulk beacon transfer from gateway for inherited memories |
| Map seed from writer | P1 | Receives writer's occupancy grid via MissionBrief |
| `at_entrance` reporting | P1 | Set true when homing complete and near entrance |
| `return_failed` reporting | P1 | Set true when homing fails |

## Beacon system

| Feature | Source | Description |
|---|---|---|
| 33-byte frame protocol | P1 | Compact binary encoding with protocol version, flags, position, event, chain, TTL |
| CRC32 validation | P1 | 4-byte CRC protects frame integrity |
| Protocol v1 to v2 upgrade | P1 | Store upgrades v1 memories on read |
| Placement policy | P1 | Event standoff, entrance, junction, relay, spacing policies |
| Aging and freshness | P1 | Per-event TTL with freshness scoring for target selection |
| Persistent store | P1 | File-based store with backup recovery and quarantine for corrupt data |
| Resolve matching | P1 | Exact coordinate matching for resolve flag write-back |
| Protocol decode/encode | P1 | Full bidirectional codec |
| Standoff bearing | P1 | Beacon points at its event with bearing and range |

## Radio mesh

| Feature | Source | Description |
|---|---|---|
| Wall-aware propagation | P1 | Rock walls attenuate RF signal; segment crossing detection |
| Relay topology | P1 | Beacons relay through mesh; destroyed relay routed around or reported unreachable |
| RSSI modelling | P1 | Piecewise RF curve with distance and wall attenuation |
| Best route selection | P1 | Robot telemetry uses best mesh route to gateway |
| Topology serialization | P1 | Network status snapshot is JSON-serializable |
| Reproducible sampling | P1 | Seeded random for reproducible mesh behaviour |
| Radio node | P1 | ROS node publishing NetworkStatus with hop counts and RSSI |

## Serial radio transport

| Feature | Source | Description |
|---|---|---|
| FrameParser | P1 | Resynchronization after garbage/corrupt frames, bounded buffer, RSSI trailer |
| SerialTransport | P1 | pyserial integration with reconnection backoff |
| SimTransport | P1 | In-process frame passing for testing |
| Deduplication window | P1 | Configurable dedup with optional expiry timeout |
| Frame size validation | P1 | Rejects frames not exactly FRAME_SIZE bytes |

## Gateway

| Feature | Source | Description |
|---|---|---|
| RF frame translation | P1 | Decodes radio frames to ROS messages |
| Snapshot deduplication | P1 | UUID-based request dedup with stale snapshot rejection |
| Snapshot forwarding | P1 | Forwards latest snapshot to command post via link sim |
| Outage recovery | P1 | Store-and-forward: delivers all queued snapshots after link restore |
| Coordinate translation | P1 | Map frame to gateway-relative ENU to WGS84 GPS |
| Compact mesh snapshot | P1 | Efficient topology serialization for link budget |
| Writer return publisher | Unified | Publishes Bool on `/living_map/writer_return_request` (TRANSIENT_LOCAL QoS) |
| Return home action handler | Unified | Processes `return_home` command; checks robot reachability; publishes return request |

## Long-distance link simulator

| Feature | Source | Description |
|---|---|---|
| Store-and-forward | P1 | Snapshots queued during outages; delivered on restore |
| Seeded packet loss | P1 | Reproducible random drops |
| Bandwidth/latency model | P1 | Simulated transmission delay and throughput limits |
| Reverse uplink | P1 | Mission dispatch uses reverse uplink with latency |
| Link cut/restore | P1 | Programmatic or REST API control |

## Command post

| Feature | Source | Description |
|---|---|---|
| State management | P1 | CommandPostState with snapshot/replace |
| Demo controller | P1 | Staged FSM: IDLE to FIRE to FIRE_RETURN to RESCUE to RESCUE_RETURN to COMPLETE |
| RobotWatchdog | P1 | Telemetry freshness monitoring: LIVE/COMMUNICATION_LOST/UNKNOWN |
| Fleet orchestration | P1 | Fire-before-victims priority; rescue not dispatched before firebot confirms return |
| Mission dispatch | P1 | UUID request IDs with deduplication |
| Return home action | Unified | `return_home` in DemoRequest; validation in demo.py; tick handler transitions EXPLORING to return |
| Emergency stop | Revised | Both handbook options: direct zero `Twist` on each `cmd_vel` before the HTTP answer, streamed while engaged; plus a latched stop over the uplink that the gateway broadcasts on `/robot_estop`, acknowledging which robots heard it; robots cancel Nav2 goals and report E_STOPPED |
| Operations mode | Added | `LIVING_MAP_UI_MODE=operations` hides and refuses simulation controls (handbook Task 4.1) |
| Snapshot viewer | P2 | `living_map_command_post.web --snapshot FILE` serves a recorded gateway snapshot (static) |
| Standalone simulation | Added | `tools/standalone.py`: full operator workflow without ROS on the project's own protocol, mesh, gateway, link and command-post code |
| FastAPI web server | P1 | create_app() with routes for state, mission, demo, harness, estop |
| WebSocket telemetry | P1 | Pushes snapshots at 0.5s interval |
| Scenario API | P1 | Validates and serves scenario configuration |
| Bind address helper | P2 | `bind_address()` reads LIVING_MAP_COMMAND_POST_HOST/PORT env vars |
| Serve function | P2 | `serve()` wraps uvicorn.run for node and standalone use |

## Dashboard frontend

| Feature | Source | Description |
|---|---|---|
| Canvas map rendering | P1 | Live occupancy grid, robot positions, beacon markers, hazard zones |
| WebSocket connection | P1 | Auto-reconnect every second |
| Memory cards | P1 | Beacon field cards and map tooltips: event type, position, bearing, resolved status |
| Robot tooltips | P1 | Hover for state, battery, heartbeat, position |
| Enhanced victim markers | P2 | Blue teardrop pin with triage priority badge (P1/P2/P3) |
| Enhanced gas markers | P2 | Purple circle with dashed exclusion ring and keepout radius label |
| Enhanced fire markers | P2 | Flame icon with inner highlight; turns green when resolved |
| Enhanced checkmark | P2 | Contextual color for resolved events |
| Enhanced tooltip | P2 | Resolved tags (EXTINGUISHED/ASSISTED/RESOLVED), triage priority |
| Enhanced memory card | P2 | Triage badge and EXTINGUISHED badge inline |
| Telemetry bar | P2 | Battery voltage estimate (3S Li-ion curve, labelled "est."), RSSI signal bars (0-4) |
| E-STOP button | Revised | Toggles engage/release (release is confirmed); red banner names robots that heard it and robots out of reach; floating on phones |
| Mission report | Revised | Printable HTML built from received data: measured trail clearance, robot-reported returns, blank verdict |
| View switching | P3 | `/` (command post) vs `/harness` (simulation harness); client-side HARNESS detection |
| Placement bar | P3 | Click-to-place event positions for victims, gas, fire |
| Fault injection panel | P3 | Destroy writer, stuck writer, destroy beacon, cut/restore satellite link |
| Restart panel | P3 | Speed (normal/fast/very_fast) and mode (autonomous/guided) selection |
| Return home button | Unified | Available when writer is not FAILED/STUCK/HOME; disabled otherwise |

## Events

| Feature | Source | Description |
|---|---|---|
| Event zone sensing | P1 | Configured detection zones in Gazebo world |
| Victim detection | P1 | Priority severity (P1/P2/P3) |
| Gas detection | P1 | Keepout radius for navigation |
| Fire detection | P1 | Timed extinguishing action |
| Blocked path | P1 | Recorded as hazard during exploration |

## Simulation

| Feature | Source | Description |
|---|---|---|
| Gazebo mine world | P1 | mine.sdf with corridors, walls, event zones |
| Writer model | P1 | X2 chassis with LiDAR, differential drive |
| Executor model | P1 | Custom model with LiDAR, skid-steer drive |
| Firebot model | P1 | Custom model with extinguishing apparatus |
| RViz config | P1 | Pre-configured for LivingMap topics and frames |
| Robot model validation | P1 | Tests verify mesh references, wheel actuation, lidar mounts |

## Bringup

| Feature | Source | Description |
|---|---|---|
| Demo launch | P1 | demo.launch.py: Gazebo, all robots, SLAM, Nav2, radio, gateway, link, command post |
| Navigation launch | P1 | navigation.launch.py: per-robot Nav2 stacks |
| Clock throttle | P1 | C++ node for simulation clock rate control |
| Nav2 guard | P1 | Python script ensures Nav2 lifecycle activation |
| Sim guard | P1 | Python script retries Gazebo startup on clock failure |
| Config installation | P1 | CMakeLists installs config/ into package share |

## Testing

| Feature | Source | Description |
|---|---|---|
| Protocol tests | P1 | Round-trip, CRC, range, version, standoff, chain, resolve, place type |
| Aging tests | P1 | Freshness scoring and TTL expiry |
| Placement tests | P1 | Corridor, junction, crossroads, dead-end, policy priorities, relay spacing |
| Mesh tests | P1 | Wall attenuation, segment crossing, deep relay, destroyed relay, telemetry route, reproducibility |
| Gateway tests | P1 | Bearing conversion, map compact, hops/destroyed flags, link budget, stale map retention |
| GPS tests | P1 | Origin/axes, map-to-ENU, compass conversion |
| Graph tests | P1 | Shortest path, hazard radius, spatial edges, target protection |
| Route tests | P1 | Hazard detour, blocked sides, multiple hazards, shortcut, fire approach |
| Fleet tests | P1 | Watchdog, staged mission, priority order, firebot failure, comm loss, E-STOP halt |
| Transport tests | P1 | Frame size, parser split/resync/reject, SimTransport, SerialTransport, dedup |
| Integration flow | P1 | End-to-end: event to beacon to radio to gateway to executor |
| Long-distance link | P1 | Outage recovery, reverse uplink, seeded loss |
| Writer sortie | P1 | Exploration completion, budget return, stuck detector |
| Executor policy | P1 | Confirmation, wall safety, spawn imprint |
| Scenario tests | P1 | Position update, invalid positions, missing/duplicate events, API validation, freshness |
| Store resilience | P1 | Round-trip, backup recovery, quarantine |
| Robot models | P1 | Mesh references, wheel actuation, lidar transforms, speed presets |
| Runtime guards | P1 | Nav2 plugins, ROS setup, byte payloads, dependency declaration |
| Coordinate contract | P1 | Config-to-world coordinate consistency |
| Battery tests | P1 | BatterySpec and Battery model |
| Dedup tests | P1 | UUID dedup with stale rejection |
| Forward tests | P1 | Outage recovery forwards only latest snapshot |
| Demo control tests | P1 | DemoController FSM transitions |
| Dashboard tests | Unified | Route exposure, asset resolution, harness views, E-STOP endpoint, report elements |
| E-STOP tests | Added | Latching, retries, ack history, release, gateway reach report |
| Standalone mission tests | Added | Every Writer outcome end to end, priority order, keep-outs, E-STOP, link outage, beacon loss, brief validation |
| Headless demo | P1 | tools/headless_demo.py exercises information flow without ROS |

## Tools

| Tool | Source | Description |
|---|---|---|
| `headless_demo.py` | P1 | Exercises beacon/mesh/gateway/executor information flow without ROS |
| `mock_robot.py` | P1 | Mock robot for testing mission dispatch |
| `restart_demo.py` | P1 | Script for clean demo restart |
| `test_serial_radio.py` | P1 | Serial radio hardware test script |
