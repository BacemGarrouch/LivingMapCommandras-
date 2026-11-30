# Test Report

> Unified LivingMap system test results, run on November 2026.

## Summary

| Metric | Value |
|---|---|
| Total tests | 179 |
| Passed | 178 |
| Skipped | 1 |
| Failed | 0 |
| Errors | 0 |
| Duration | 0.73s |
| Python | 3.12.3 |
| pytest | 8.4.2 |

The single skipped test (`test_byte_multi_array_accepts_compact_frame_on_ros_host`)
requires a running ROS 2 environment with `rclpy` and is expected to skip on
non-ROS hosts. It is not a failure.

## Test categories

Counts below are the number of collected pytest items per file (`pytest --collect-only`);
parametrized tests count once per parameter set. They add up to 179 (178 pass + 1 skip).

### Protocol, beacons and aging (30 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_protocol.py` | 10 | PASS | Round trip and 33-byte size, CRC corruption, range/version validation, flag range, standoff and chain guidance, v1-to-v2 store upgrade, RESOLVED-only robot update, exact-coordinate resolve match, place type from openings |
| `test_aging.py` | 7 | PASS | Per-event freshness boundaries (4 parametrized cases), TTL can shorten but not extend policy, unknown event uses navigation policy, fire ages faster than gas |
| `test_placement.py` | 8 | PASS | Corridor/junction/crossroads/dead-end classification, unknown space as a way on, narrow cracks rejected, policy priorities and budget, relay separation |
| `test_store_resilience.py` | 2 | PASS | Round-trip persistence with backup recovery, quarantine of an unrecoverable primary |
| `test_coordinate_contract.py` | 3 | PASS | Event/gateway share the Writer map frame; Executor and fire-robot odometry origins match spawn offsets |

### Radio, mesh and long-distance link (14 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_mesh.py` | 9 | PASS | Wall attenuation, routing, destroyed relay, telemetry route, RSSI quality, reproducibility, topology serialization |
| `test_rf.py` | 2 | PASS | Piecewise RF curve, seeded reproducibility |
| `test_long_distance_link.py` | 3 | PASS | Outage store-and-forward, reverse uplink with latency/bandwidth, seeded loss reproducibility |

### Transport and gateway (23 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_transport.py` | 12 | PASS | Frame size, parser split/resync/corrupt-CRC recovery, RSSI trailer, bounded buffer, SimTransport, SerialTransport read/open-failure backoff/disconnect, dedup window expiry and default (no expiry) |
| `test_gateway_helpers.py` | 6 | PASS | Compass bearing conversion, coarse map, compact mesh and silent robots, hops/destroyed flags, link-budget fit, map retention |
| `test_dedup.py` | 1 | PASS | DedupCache duplicate suppression |
| `test_forward.py` | 1 | PASS | Outage recovery forwards only the latest snapshot |
| `test_gps.py` | 3 | PASS | Origin/axes, gateway map origin to anchor, compass-to-ENU heading |

### Navigation and executor (38 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_graph.py` | 5 | PASS | Shortest path, hazard-radius blocking, spatial edges, target protection, edge predicate |
| `test_route.py` | 11 | PASS | Hazard detour, blocked sides, multiple hazards, shortcut, fire approach, waypoint proximity |
| `test_executor_policy.py` | 6 | PASS | Own hazard policy, lethal keep-out disc with protected target, driven vs inferred link cost, path cost |
| `test_executor_wall_safety.py` | 5 | PASS | Body clearance, unreachable goal region, shortcut keeps wall detour, inherited map margin, spawn-imprint removal |
| `test_executor_confirmation.py` | 1 | PASS | Write-back confirmation survives memory refresh |
| `test_mission.py` | 1 | PASS | Target selection prefers confidence and excludes expired |
| `test_frontier.py` | 9 | PASS | Frontier selection, blacklisted/unreachable frontiers, small unknown patches, entrance exclusion |

### Writer (7 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_writer_sortie.py` | 4 | PASS | Exploration completion, budget-forced return, stuck-detector window, progress pauses |
| `test_battery.py` | 3 | PASS | Drain model, turn back with enough charge to get home, floor at zero |

### Fleet orchestration and command post (57 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_fleet.py` | 10 | PASS | Watchdog lost/recovery, staged mission with fire before victims, rescue held until FireBot confirms return, resolved events not redispatched, FireBot failure and return failure, RescueBot partial mission, comm loss pauses, **E-STOP halt with no auto-resume**, incomplete-brief rejection |
| `test_demo_control.py` | 25 | PASS | DemoController: full demo gating, uplink retry with stable command id, manual dispatch, stale/unknown telemetry rejection, outcomes (destroyed/stuck/return), victim priority over distance, per-event robot choice, fire-robot-first with safety timeout, resolved targets never redispatched, API validation |
| `test_scenario.py` | 11 | PASS | Event position update, invalid positions rejected, duplicate/missing events, API validation, scenario freshness, stale and corrupt scenario ignored |
| `test_command_post_state.py` | 6 | PASS | Stale-snapshot rejection, map retention, fleet.yaml loading and equivalence with built-in defaults, capability-based reassignment on robot failure |
| `test_dashboard.py` | 5 | PASS | Routes (`/`, `/api/state`, `/api/mission`), asset resolution, harness view separation, **E-STOP endpoint**, **jury report elements** |

### Integration, runtime guards and models (10 tests)

| Test file | Tests | Status | Coverage |
|---|---|---|---|
| `test_integration_flow.py` | 1 | PASS | Event to beacon to radio to gateway to executor |
| `test_runtime_integration_guards.py` | 4 | PASS | Explicit namespaced Nav2 plugins, ROS setup sourced, byte payloads, dependencies declared |
| `test_robot_models.py` | 4 | PASS | Mesh references, skid-steer wheels, laser transforms, fastest diff-drive preset |
| `test_ros_serialization.py` | 1 | SKIP | Requires a ROS 2 host with `rclpy` |

## Merged feature test coverage

### E-STOP tests

| Test | Verification |
|---|---|
| `test_estop_endpoint_halts_all_robots` | POST `/api/estop` with `{"reason": "Jury safety stop"}` returns 200, `accepted: true`, message contains "EMERGENCY STOP", `send_estop` callback invoked |
| `test_emergency_stop_halts_and_does_not_auto_resume` | (in test_fleet.py) E-STOP halts fleet; state transitions to HALTED; no auto-resume |

### Jury report tests

| Test | Verification |
|---|---|
| `test_jury_mission_report_exporter_elements_and_sections` | HTML contains "Generate Mission Report" button and `btn-report` ID; JS contains "Mission Duration", "Beacons Detected vs. Resolved", "Hazard Avoidance Verification", "safely returned to the entrance"; `print()` is wired |

### Return home tests

Verified through:
- `test_demo_control.py`: DemoController handles `return_home` action
- `test_fleet.py`: Fleet state machine transitions include return states
- Static inspection: `web.py` DemoRequest includes `return_home`; `demo.py` validates and transitions; `gateway/node.py` publishes on `writer_return_request`

## Test infrastructure

| Component | Details |
|---|---|
| Test framework | pytest 8.4.2 (project pins `>=8,<9`) |
| Config | `pytest.ini` with `testpaths = tests` |
| Path setup | `conftest.py` inserts all 7 Python package paths into `sys.path` |
| Dependencies | `httpx` (async test client), `pyyaml` (scenario/config tests), `fastapi` (dashboard tests) |
| ROS tests | 1 test requires ROS 2 (`rclpy`); all others are ROS-independent |
| Location | `tests/` directory at workspace root (31 test files plus `conftest.py`) |

## Static inspection results

All static checks passed:

| Check | Result |
|---|---|
| All 12 packages have `package.xml` | PASS |
| All 8 Python packages have `setup.py` + `resource/` | PASS |
| All 8 Python packages have inner module dir with `__init__.py` | PASS |
| All 8 `setup.py` entry_point targets resolve | PASS |
| All 15 cross-package imports resolve | PASS |
| `RobotStatus.msg` has `at_entrance` and `return_failed` | PASS |
| `web.py` has `create_app` with `estop`/`send_estop` params and `EStopRequest` | PASS |
| `demo.py` has `return_home` in `request()` and `tick()` | PASS |
| `gateway/node.py` has `writer_return_pub` and `return_home` handler | PASS |
| `writer/node.py` populates `at_entrance` and `return_failed` | PASS |
| `executor/node.py` populates `at_entrance` and `return_failed` | PASS |
| `app.js` has `wireEstop`, `buildMissionReportHTML`, `HARNESS`, `renderTelemetry` | PASS |
| `index.html` has `btn-report` and `btn-estop` | PASS |
| `style.css` has `.telemetry-bar`, `.btn-estop`, `.btn-report`, `#jury-report-modal`, `@media print` | PASS |
| `CMakeLists.txt` (interfaces) lists all 7 msg + 4 srv files | PASS |
| `CMakeLists.txt` (dashboard) installs `web/` directory | PASS |
| `CMakeLists.txt` (bringup) installs launch, scripts, config | PASS |
| Config directory has all 8 expected files/dirs | PASS |
| `test_dashboard.py` has E-STOP and jury report tests | PASS |
