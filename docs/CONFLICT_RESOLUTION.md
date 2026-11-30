# Conflict Resolution Log

> This document records every deliberate decision made when merging three
> LivingMap repositories into the unified workspace. Conflicts were resolved
> by evaluating implementations on merit, not by repository priority.

## Source repositories

| Label | Archive | Role |
|---|---|---|
| Project 1 | `tsyp_RAS_ph1_1.zip` | Complete base implementation with all 12 ROS 2 packages |
| Project 2 | `LivingMapCommandras--main.zip` | Enhanced dashboard: E-STOP, telemetry, jury report, standalone mode |
| Project 3 | `LivingMap-Member3-main.zip` | Simulation harness UI: view-switching, placement, fault injection |

## Base selection

**Decision**: Use Project 1 as the base workspace.

**Rationale**: Project 1 contains the complete implementation across all 12
packages (writer, executor, gateway, beacons, radio, link_sim, command_post,
dashboard, events, sim, bringup, interfaces). Projects 2 and 3 are forks that
modified a subset of files. Building on Project 1 preserves the most code and
layers the other projects' unique features on top.

---

## Conflict 1: Dashboard `app.js`

**Conflict**: Three different versions of `app.js` with divergent feature sets.

| Source | Features |
|---|---|
| P1 | Base SVG map, WebSocket, memory cards, robot tooltips |
| P2 | Enhanced markers (triage badges, gas rings, fire resolution), telemetry bar, E-STOP button, jury mission report |
| P3 | View-switching (`/` vs `/harness`), placement bar, fault injection panel, restart panel |

**Resolution**: Complete rewrite combining all features. P2's enhanced
drawing functions (drawZone, drawMarker, updateTooltip, memoryCard) replace
P1's base versions. P3's HARNESS detection and harness-only UI sections are
preserved. P2's telemetry, E-STOP, and jury report functions are added.
The `return_home` button availability logic is unified: `if (a === 'return_home'
&& ['FAILED', 'STUCK', 'HOME'].includes(w.state)) off = true;`.

**Result**: ~1400-line unified `app.js` with all features from all three sources.

---

## Conflict 2: Dashboard `style.css`

**Conflict**: P1 had base styles; P2 added telemetry bar, E-STOP button, jury
report modal, and print media queries; P3 added harness-specific styles.

**Resolution**: Appended P2's ~100 lines of missing CSS (telemetry bar, E-STOP
button with glow animation, jury report modal with blur backdrop, print rules)
to P1/P3's unified stylesheet.

**Result**: Complete CSS covering all UI elements from all three sources.

---

## Conflict 3: Dashboard `index.html`

**Conflict**: P1 had base HTML; P2 added E-STOP button and jury report button;
P3 added view-switch links, placement bar, fault injection section, restart section.

**Resolution**: Unified HTML includes all elements: E-STOP button, telemetry bar,
jury report button (from P2); view-switch links, placement bar, fault injection
section, restart section (from P3). Verified at 290 lines.

---

## Conflict 4: E-STOP callback pattern

**Conflict**: P2's `web.py` used `estop: Callable[[], bool]` (returns bool).
P2's `node.py` had both `emergency_stop()` (returns bool) and needed a
`send_estop: Callable[[], None]` variant.

**Resolution**: Unified `create_app()` accepts both `estop` and `send_estop`
parameters. The `/api/estop` endpoint tries `send_estop` first, falls back to
`estop`, normalizes the return value. `node.py` passes both:
`estop=self.emergency_stop, send_estop=self.emergency_stop_void`. The
`emergency_stop_void()` wrapper calls `emergency_stop()` and returns None.
The endpoint always returns 200 so the UI always acknowledges the action.

---

> **Superseded after the merge.** This resolution kept P2's behaviour of
> publishing zero `Twist` messages from the command post straight to each
> robot's `/cmd_vel`. That crosses the radio boundary the architecture forbids,
> is overridden at once by the Nav2 controller, did not stop automatic
> sequencing, and always answered "all robots halted". The E-STOP now travels
> through the gateway uplink; see the E-STOP flow in
> [unified_architecture.md](unified_architecture.md).

---

## Conflict 5: `return_home` action

**Conflict**: This action was not present in any single source but was implied
by the `at_entrance`/`return_failed` fields and the writer return topic.

**Resolution**: Implemented end-to-end through the full stack:
1. `web.py`: Added `return_home` to `DemoRequest.action` Literal
2. `demo.py` request handler: Validates writer is not FAILED/STUCK/HOME
3. `demo.py` tick handler: Transitions EXPLORING to return state
4. `gateway/node.py`: Added `writer_return_pub` publisher on
   `/living_map/writer_return_request` (Bool, TRANSIENT_LOCAL QoS);
   handles `return_home` action by checking robot reachability and publishing
5. `writer/node.py`: Already had `at_entrance` and `return_failed` population
6. `app.js`: Return home button disabled when writer is FAILED/STUCK/HOME

---

## Conflict 6: `at_entrance` / `return_failed` fields

**Conflict**: P2 added these fields to `RobotStatus.msg` and population code.
P1 already had them.

**Resolution**: No merge needed. P1 was the superior implementation with both
the msg fields (`bool at_entrance`, `bool return_failed`) and the population
code in writer (`msg.at_entrance = msg.state == "HOME"`) and executor
(`status.at_entrance = self.homing == "back at the entrance"`).

---

## Conflict 7: Standalone dashboard `main()`

**Conflict**: P1 had a minimal `main()` in `web.py`. P2 had a full standalone
version with argparse, snapshot loading, DemoController with tick loop thread,
and `serve()` function.

**Resolution**: Replaced P1's minimal `main()` with P2's full version. Added
`bind_address()` and `serve()` helper functions. The standalone mode allows
running the dashboard without ROS 2 for testing and demonstration.

---

## Conflict 8: Test coverage for merged features

**Conflict**: P1's `test_dashboard.py` had 3 tests (routes, assets, harness views).
P2's `test_dashboard.py` had 5 tests (added E-STOP and jury report tests).

**Resolution**: Merged P2's two additional tests into the unified `test_dashboard.py`:
- `test_estop_endpoint_halts_all_robots`: Verifies E-STOP endpoint accepts reason,
  returns 200, calls `send_estop` callback
- `test_jury_mission_report_exporter_elements_and_sections`: Verifies HTML has
  "Generate Mission Report" button, JS has all 4 required handbook deliverables,
  print trigger is wired

**Result**: 5 tests in unified `test_dashboard.py`, all passing.

---

## Conflict 9: `Callable` import in `web.py`

**Conflict**: P1's `web.py` imported `from typing import List, Literal`. P2
needed `Callable` for the `estop` and `send_estop` parameters.

**Resolution**: Added `Callable` to the import: `from typing import Callable, List, Literal`.

---

## Conflict 10: Package directory structure

**Conflict**: Initial copy of source packages only copied outer directories
(package.xml, setup.py, resource/) but not the inner Python module directories
(e.g., `living_map_command_post/living_map_command_post/node.py`).

**Resolution**: Copied all 8 inner Python packages from Project 1 source using
`cp -r`. Verified all packages have their inner module directories with
`__init__.py` and all expected `.py` files.

---

## Non-conflicts (verified identical or compatible)

These items were checked and found to be either identical across sources or
already present in the P1 base with no conflicting modification:

- `RobotStatus.msg` fields (P1 already had `at_entrance` and `return_failed`)
- All 7 `.msg` files (identical across sources)
- All 4 `.srv` files (identical across sources)
- `CMakeLists.txt` for interfaces (lists all msg/srv files correctly)
- `CMakeLists.txt` for dashboard (installs web/ directory)
- `CMakeLists.txt` for bringup (installs launch, scripts, config)
- All `setup.py` entry_points (verified all 12 targets resolve)
- All `package.xml` dependencies (identical across sources)
- All cross-package imports (verified all resolve to existing files)
- `conftest.py` path setup (covers all 7 Python packages)
- `pytest.ini` configuration (correct testpaths and norecursedirs)
- Config files in `config/` (identical across sources)
- Gazebo world and robot models (identical across sources)
- Launch files (identical across sources)

---

## Test validation

After all merges, the unified test suite was run:

```
178 passed, 1 skipped in 0.73s
```

The 1 skipped test (`test_byte_multi_array_accepts_compact_frame_on_ros_host`)
requires a running ROS 2 environment and is expected to skip on non-ROS hosts.
All 178 other tests pass, including the 2 newly merged E-STOP and jury report
tests.
