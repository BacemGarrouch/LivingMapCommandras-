# Limitations and Known Issues

> Honest assessment of what the unified LivingMap system does and does not do,
> and where simulation simplifications differ from real-world expectations.

## Simulation scope

### Phase 1 simulation only

This project is a **simulation**. It does not include physical robots, physical
radio hardware, or real-world testing. All navigation, sensing, communication
and actuation occur in Gazebo Harmonic with ROS 2 Jazzy.

### Ideal odometry

Navigation uses Gazebo's ground-truth odometry. Real robots would experience
wheel slip, drift, and encoder degradation. The SLAM Toolbox integration
mitigates this in principle, but the simulation does not model odometry error.

### Event sensing uses configured zones

Events (victims, gas, fire) are detected using configured Gazebo zones, not
real sensors (thermal cameras, gas detectors, victim detection algorithms).
The `living_map_events` node reads zone configuration and publishes
`DetectedEvent` messages when a robot enters a zone.

### Timed actions

Fire extinguishing and victim assistance are **timed actions** at a standoff
position. There is no physical interaction with the Gazebo world (no water
spray, no victim extraction animation). The action completes after a configured
duration and writes `RESOLVED` to the beacon.

## Communication model

### Single gateway

There is exactly one gateway at the mine entrance. The architecture supports
multiple gateways in principle, but only one is implemented and tested.

### RF model is simulated

The radio mesh uses a piecewise RF curve with wall attenuation. This is a
reasonable model but does not capture multipath fading, interference, antenna
radiation patterns, or real radio hardware behaviour. RSSI values are modelled,
not measured.

### Long-distance link is simulated

The satellite/microwave link between gateway and command post uses a
store-and-forward model with configurable latency, bandwidth and seeded packet
loss. It does not model real satellite communication characteristics.

### No radio hardware integration

The `SerialTransport` class exists for physical radio integration via pyserial,
but it has only been tested with `SimTransport` in simulation. The serial radio
test script (`tools/test_serial_radio.py`) exists but requires physical hardware.

## Fleet limitations

### No gas neutralization

The fleet has no gas neutralization robot. Gas hazards remain active throughout
the mission and are avoided by navigation. The `MISSION_COMPLETE` state can be
reached without gas resolution.

### `MISSION_COMPLETE` interpretation

`MISSION_COMPLETE` currently means the robot finished processing its targets.
It can include skipped targets or an unconfirmed beacon update, and it precedes
the end of the return journey. Success should be assessed from individual target
results, `RESOLVED` memories and return details together. See
[failure analysis](failure_analysis.md#interpreting-completion).

### No sensor-based contradiction

A robot cannot contradict an old memory with new sensor data. If a beacon
records a fire that has already been extinguished by another robot, the
`RESOLVED` flag handles this. But if a beacon records a victim that is no
longer present, there is no sensor-based mechanism to mark it stale.

### Rescue robot single-target

The rescue robot processes victims in priority order but does not batch-assist
multiple victims in a single sortie. Each victim requires a separate brief and
return cycle (though the fleet state machine handles this).

## Dashboard limitations

### E-STOP does not cancel Nav2 goals

The E-STOP publishes zero-velocity Twist to all robots' `/cmd_vel` topics. This
halts physical movement immediately. However, it does not cancel pending Nav2
navigation goals. After E-STOP, Nav2 may resume driving toward the previous
goal when velocity commands resume. The fleet state machine prevents auto-resume
(`HALTED` state), but Nav2's internal goal queue is not cleared.

### Jury report requires browser print support

The jury mission report opens in a new browser window and uses `window.print()`
for PDF export. Popup blockers may prevent the new window from opening; the
code falls back to an in-page modal, but print-to-PDF may not work in that mode.

### Telemetry is modelled, not measured

The telemetry bar's battery voltage estimation uses a LiFePO4 discharge curve
interpolation from the `battery_percent` field. This is a modelled voltage, not
a measured cell voltage. The RSSI bars reflect the mesh simulation's RSSI
values, not real radio signal strength.

### No historical replay

The dashboard shows the current state in real time. It does not support
replaying past mission states or scrubbing through a timeline. Recorded
snapshots exist in `docs/results/` but are not viewable in the dashboard.

## Build and deployment

### Ubuntu 24.04 only

The project is tested on Ubuntu 24.04 LTS with ROS 2 Jazzy and Gazebo Harmonic.
Other Linux distributions, macOS, or Windows are not supported for the full
simulation. The headless demo (`tools/headless_demo.py`) and the test suite
can run on any platform with Python 3.10+.

### GPU required for Gazebo

Gazebo uses GPU-based LiDAR rendering. A desktop session with working OpenGL
is required. Virtual machines need 3D acceleration enabled. Headless servers
cannot run the full simulation.

### Resource requirements

The full three-robot simulation benefits from 8+ CPU cores and 16 GB RAM.
On lower-spec machines, RViz can be disabled (`LIVING_MAP_RVIZ=false`) to
reduce load.

### No CI/CD pipeline

The project does not include continuous integration configuration. Tests must
be run manually via `./scripts/test.sh` or `python -m pytest tests/`.

## Future work

### Physical implementation

The [implementation plan](implementation_plan.md) describes the path to physical
robots, including hardware selection, budget estimates, milestones and
acceptance criteria. This is the primary next step.

### Multi-gateway support

The architecture could be extended to support multiple gateways for redundant
communication paths. The protocol and gateway design are amenable to this, but
it is not implemented.

### Gas neutralization

Adding a gas neutralization robot would complete the fleet. The fleet state
machine and beacon protocol support the concept (gas is an event type with
resolve capability), but no robot is implemented.

### Sensor-based memory contradiction

A mechanism for robots to mark old memories as stale based on current sensor
data would improve reliability. This requires defining a sensor model and a
contradiction protocol extension.

### Nav2 goal cancellation on E-STOP

Integrating Nav2 goal cancellation (`action_client.cancel_goal()`) into the
E-STOP flow would provide a cleaner stop. Currently, the HALTED state in the
fleet FSM prevents auto-resume, but Nav2's internal state is not cleared.
