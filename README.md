# LivingMap

**Spatial memory for emergency robots**


> If the Writer is lost, the map is not.

A Writer robot explores a mine without GPS, detects events and leaves radio beacons
that preserve **what happened, where to go and when the memory was written**.
Those beacons relay information to an Outside Network Area. A distant command post
then briefs Executor robots to continue the mission using the inherited memories.
The robots write their results back into the beacons.

![LivingMap architecture: Writer and Executors inside the mine, beacon mesh, gateway and command post](docs/diagrams/architecture.svg)

## Review the submission

| [Installation and demo instructions](instructions.md) | Ubuntu setup, build, launch, mission controls and troubleshooting |
| [Documentation index](docs/README.md) | Requirement mapping and detailed technical documents |
| [Recorded evidence](docs/results/README.md) | Scenario logs, gateway snapshots and the limits of each recording |

## Unified features

This repository merges three team contributions into a single coherent system.
Every feature from all three source repositories is present in the unified build:

**Operational dashboard (command post view at `/`)**
- Live occupancy map with robot positions, beacon memories and hazard zones
- Enhanced markers: victim triage priority badges, gas exclusion rings, fire resolution state
- Telemetry bar with battery voltage estimation (LiFePO₄ discharge curve) and RSSI signal bars
- Emergency stop — zero velocity sent directly on each robot's `cmd_vel`, plus a latched
  `/robot_estop` broadcast relayed by the gateway that makes robots drop their goals; the dashboard
  names the robots that heard it and any out of reach
- Operations mode — `LIVING_MAP_UI_MODE=operations` removes the harness link and every
  fault-injecting control from the operator page, and the server refuses them
- Mission report — printable evidence built only from received telemetry (measured trail clearance
  to hazards, robot-reported returns, blank evaluator verdict)
- Mission dispatch with UUID request IDs and deduplication
- Return-home action for recalled writers

**Simulation harness (at `/harness`)**
- Event placement bar — drag victims, gas zones, fire and hazards to new positions
- Fault injection: destroy writer, stuck writer, destroy beacon, cut/restore satellite link
- Restart simulation with speed (normal/fast/very_fast) and mode (autonomous/guided) selection
- Scenario persistence and freshness validation

**Fleet orchestration**
- Staged state machine: IDLE → FIRE → FIRE_RETURN → RESCUE → RESCUE_RETURN → COMPLETE/FAILED/HALTED
- RobotWatchdog with LIVE/COMMUNICATION_LOST/UNKNOWN telemetry freshness states
- Fire-before-victims priority ordering
- Emergency stop halts all robots and prevents auto-resume

**Communication infrastructure**
- 33-byte CRC-protected beacon protocol with v2 wire format
- Serial radio transport with FrameParser resynchronization and pyserial reconnection backoff
- SimTransport for hardware-free testing
- Mesh networking with wall-aware RF propagation
- Long-distance link model with store-and-forward outage recovery
- Stale snapshot rejection based on timestamp comparison

**Return-home telemetry**
- `at_entrance` and `return_failed` fields in RobotStatus messages
- Writer populates `at_entrance` when state is HOME
- Executor populates `at_entrance` based on homing state and distance to entrance
- Gateway publishes `writer_return_request` on TRANSIENT_LOCAL QoS topic

See [docs/FEATURES.md](docs/FEATURES.md) for the complete merged features list with
source attribution, and [docs/CONFLICT_RESOLUTION.md](docs/CONFLICT_RESOLUTION.md)
for how conflicting implementations were resolved.

## Why this design

- **Memory belongs to the environment.** Beacon records persist independently of the Writer.
- **A beacon describes an event from a safe standoff.** Its position marks a place already reached;
  its bearing and range locate the event.
- **The communication boundary is explicit.** Memories, telemetry and the Writer's map pass
  through the simulated RF mesh and gateway. Missions return through the gateway.
- **Decisions stay with the right component.** The command post chooses the robot and ordered
  targets. Each Executor plans its own route through inherited beacons and avoids known hazards.
- **Results become shared knowledge.** A confirmed `RESOLVED` advertisement tells later readers
  that a fire was extinguished or a victim assisted.

## What a beacon remembers

Each **33-byte beacon frame** preserves the event's identity, timestamp, position,
guidance and status, along with chain references, a time-to-live and a CRC integrity
check. This compact record lets another robot read and act on the memory.

![The 33-byte beacon frame: identity, time, position, guidance, event, chain, TTL and CRC fields](docs/diagrams/beacon_frame.png)

[Vector diagram](docs/diagrams/beacon_frame.svg) · [Field definitions and encoding](docs/beacon_protocol.md)

## Mission continuity

![Six numbered steps: explore, record, relay, translate, brief and resolve; results return to the same beacons](docs/diagrams/data_flow.svg)

The fire robot secures the scene first. The rescue Executor is then briefed with the
available memories and the Writer's last uploaded map. Victims are prioritized by
severity, confidence and freshness. Gas and blocked paths remain hazards to avoid.

## Evidence

The following are **individual recorded autonomous simulation runs**, using the
4 October 2026 layout. Each resolved one fire and two victim memories.

![Objective completion times: destroyed Writer 219 seconds, stuck Writer 180 seconds, returned Writer 317 seconds](docs/diagrams/results.svg)

| Writer outcome | Fire resolved | Victims resolved | Elapsed to objectives complete | Evidence |
|---|---:|---:|---:|---|
| Destroyed; link outage also injected | 1 / 1 | 2 / 2 | 219 s | [Log](docs/results/run_destroyed.log) · [snapshot](docs/results/run_destroyed_state.json) |
| Stuck; radio remains active | 1 / 1 | 2 / 2 | 180 s | [Log](docs/results/run_stuck.log) |
| Returns home | 1 / 1 | 2 / 2 | 317 s | [Log](docs/results/run_return.log) · [snapshot](docs/results/run_return_state.json) |

These timings end at objective completion, **not at completed return journeys**,
and are not averages or reliability estimates. The later 5 October spacious-layout
[snapshot](docs/results/run_spacious_state.json) records all three resolved events
and both Executor robots back at the entrance:

![Recorded mission separated into Writer memory, fire response and victim rescue, using the 5 October snapshot](docs/diagrams/mission_maps.svg)

The plots use recorded occupancy cells and retained trails, rather than the current
world geometry. The trails are bounded histories, not complete trajectories.
Recorded scenarios have one gas hazard; the current default has two and waits for
both before automatically ending the Writer's sortie. See the
[evidence notes](docs/results/README.md) for scenario boundaries.

**205 automated tests pass** (1 skipped without ROS; 30 November 2026). Besides unit tests for
encoding, aging, placement, persistence, RF/mesh, GPS, policies, fleet tracking, transport and the
web API, the suite now runs **complete missions end to end** — every Writer outcome, E-STOP, link
outage, beacon loss — through the real command post against the standalone simulator. Nothing in
the suite runs ROS, Nav2 or Gazebo; those rest on the recorded runs above. See the
[test report](docs/TEST_REPORT.md).

## Run it

Use Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic, with a working OpenGL desktop.
For the full three-robot simulation, the suggested resources are 8 CPU cores and
16 GB RAM. Follow [instructions.md](instructions.md) for installation details.

```bash
./scripts/bootstrap.sh     # install dependencies once
./scripts/build.sh
./scripts/test.sh
./scripts/run_demo.sh
```

### Without ROS

```bash
python3 -m pip install -r requirements-dev.txt
./scripts/run_standalone.sh        # http://127.0.0.1:8081
```

The same dashboard and command post, driven by a lightweight simulator built on the project's own
beacon protocol, placement policy, radio mesh, gateway and satellite-link models. Robot motion is a
grid simulation (no physics, SLAM or Nav2), so use it to explore the operator workflow and
information path, not to judge navigation.

### Using the dashboard

Open **http://localhost:8081**, choose **Destroyed**, **Stuck** or **Returns**, and
click **Run full demo**. Follow the Writer's exploration, preserved beacon memories,
fire response and victim assistance. Check each Executor's detail for **back at the
entrance** after objective completion.

The separate **http://localhost:8081/harness** page controls event placement and
fault injection. `LIVING_MAP_RVIZ=false ./scripts/run_demo.sh` omits RViz on a busy
machine. Without ROS, `python3 tools/headless_demo.py` exercises the information
path; it does not validate physical navigation.

## Where each challenge requirement is answered

| Challenge requirement | Implementation | Documentation |
|---|---|---|
| Writer autonomy in a GPS-denied environment | LiDAR, SLAM Toolbox, frontier exploration, Nav2, stuck detection and battery-aware return | [Architecture](docs/architecture.md) |
| Beacon placement and drop mechanism | Event standoffs, entrance, junction, relay and spacing policies; physical dispenser planned | [Beacon design](docs/beacon_protocol.md#2-deciding-what-to-record-and-where) |
| Compact messages, RF broadcast and aging | 33-byte CRC-protected frame, wall-aware mesh and per-event TTL | [Protocol](docs/beacon_protocol.md) |
| Robot coordinates → real-world GPS | Map → gateway-relative ENU → WGS84, with compass bearings | [Coordinate frames](docs/coordinate_frames.md) |
| Outside Network Area; no direct robot–command-post link | Gateway reception, translation, link forwarding and entrance briefing | [Data flow](docs/data_flow.md) |
| Executor briefing and inherited navigation | Transactional memory/map seed, beacon graph, hazard keep-out and write-back | [Architecture](docs/architecture.md#how-the-executors-move-and-act) |
| Live map at the command post | Occupancy map, memories, routes, robot telemetry and mission status | [Screenshots](docs/screenshots/README.md) |
| Failure cases | Detection, response, evidence and residual limitations | [Failure analysis](docs/failure_analysis.md) |
| Physical implementation plan | Hardware, budget estimate, milestones and acceptance criteria | [Implementation plan](docs/implementation_plan.md) |

## Scope and limits

Phase 1 is a simulation. Event sensing uses configured zones; assistance and
extinguishing are timed actions. Navigation uses ideal odometry. RF, long-distance
communication and batteries use explicit models, not measured hardware performance.
There is one gateway. Gas neutralization and sensor-based contradiction of old
memories are not implemented.

`MISSION_COMPLETE` currently means the robot finished processing its targets: it
can include skipped targets or an unconfirmed beacon update, and precedes the end
of its return journey. Assess success from the individual target results,
`RESOLVED` memories and return details together. See
[failure analysis](docs/failure_analysis.md#interpreting-completion) for this distinction.

The final phase requires at least two physical robots and a functional radio/gateway
prototype. The [implementation plan](docs/implementation_plan.md) describes that work.

## Repository map

| Path | Purpose |
|---|---|
| `src/living_map_writer`, `src/living_map_events` | Exploration supervisor, sensors and Writer autonomy |
| `src/living_map_beacons`, `src/living_map_radio` | Persistent beacon protocol, placement, aging and RF mesh |
| `src/living_map_gateway`, `src/living_map_link_sim` | Outside Network Area and long-distance link model |
| `src/living_map_executor` | Mission inheritance, beacon routes, hazard policy, actions and write-back |
| `src/living_map_command_post`, `src/living_map_dashboard` | Dispatch, simulation harness and browser interface |
| `src/living_map_sim`, `src/living_map_bringup` | Robot models, mine world, launch and startup guards |
| `src/living_map_standalone` | ROS-free simulator behind `tools/standalone.py` (not a ROS package; `COLCON_IGNORE`) |
| `config/`, `tests/`, `tools/`, `scripts/` | Parameters, central test suite, headless and standalone tools, setup/run commands |
| `docs/` | Technical documents, vector figures, report, presentation and recorded evidence |
