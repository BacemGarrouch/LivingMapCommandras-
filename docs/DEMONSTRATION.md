# Demonstration Procedure

> Step-by-step guide for demonstrating the unified LivingMap system to a jury or
> evaluator. Covers both the full ROS 2 simulation and the headless information-flow
> demo.

## Prerequisites

| Requirement | Specification |
|---|---|
| Operating system | Ubuntu 24.04 LTS Desktop |
| ROS | ROS 2 Jazzy |
| Simulator | Gazebo Harmonic (via `ros-jazzy-ros-gz`) |
| Navigation | Nav2, SLAM Toolbox |
| Resources | 8+ CPU cores, 16 GB RAM, working OpenGL desktop |
| Build | Project built with `./scripts/build.sh` |

## Option A: Full simulation demonstration

### Step 1: Launch the simulation

In terminal 1:

```bash
cd ~/IEEE_TSYP
mkdir -p runtime
./scripts/run_demo.sh 2>&1 | tee runtime/demo.log
```

Wait for:
- Gazebo window showing the mine environment with three robots
- RViz window showing the occupancy map
- Console output indicating all nodes have started

In terminal 2:

```bash
cd ~/IEEE_TSYP
./scripts/health_check.sh
```

Confirm all robots are READY and the Writer is PAUSED.

### Step 2: Open the dashboard

Open a browser to **http://localhost:8081**.

The command post view shows:
- Live SVG map of the mine (updates via WebSocket)
- Three robot markers (writer, executor, firebot) at the entrance
- Empty telemetry bar (will populate as robots move)
- E-STOP button (red, top-right)
- "Generate Mission Report" button
- Mission controls panel

### Step 3: Start the demo

1. Select the Writer outcome: **Destroyed**, **Stuck**, or **Returns**
2. Click **Run full demo**

The simulation will:
1. Writer explores the mine, building the occupancy map
2. Event sensor detects victims, gas zones, and fire
3. Writer deploys beacons at standoff positions near each event
4. Beacons relay through the RF mesh to the gateway
5. Gateway translates and forwards to the command post

Observe in the dashboard:
- The Writer's trail extends as it explores
- Beacon markers appear (colored by event type)
- Gas zones show purple exclusion circles
- The telemetry bar shows battery voltage and RSSI

### Step 4: Observe the fleet response

After the Writer's sortie ends (destroyed, stuck, or returned):

1. **Fire response**: The fire robot is dispatched to extinguish the fire
   - Watch the fire marker turn from flame-orange to green when resolved
   - The fire robot writes RESOLVED into the beacon

2. **Victim rescue**: The rescue robot is dispatched in priority order
   - Victims show triage priority badges (P1/P2/P3)
   - Each victim marker shows ASSISTED when resolved

3. **Return**: Each robot returns to the entrance
   - Robot detail shows "back at the entrance" when `at_entrance` is true

### Step 5: Demonstrate E-STOP

At any point during the mission:

1. Click the red **E-STOP** button in the dashboard
2. All robots immediately stop (zero velocity published to `/cmd_vel`)
3. The button shows "STOPPING..." state with a 2-second cooldown
4. The fleet enters HALTED state (no auto-resume)

This demonstrates the end-to-end safety chain: browser button to REST API to
ROS Twist publishers.

### Step 6: Generate the jury mission report

After the mission completes (or at any point):

1. Click **Generate Mission Report**
2. A new browser window opens with a printable HTML report containing:
   - **KPI grid**: Mission duration, objectives resolved, hazard breaches, entrance egress
   - **Section 1**: Mission Duration and Sortie Timeline
   - **Section 2**: Beacons Detected vs. Resolved (table with all beacons)
   - **Section 3**: Hazard Avoidance Verification (audit of hazard zone breaches)
   - **Section 4**: Confirmation that All Robots Safely Returned to Entrance
   - **Jury sign-off**: Signature area for evaluators
3. Use the browser's print function (Ctrl+P) to save as PDF

### Step 7: Demonstrate the harness

Open **http://localhost:8081/harness** in a new tab.

The harness view adds:
- **Placement bar**: Drag victims, gas, fire to new positions
- **Fault injection panel**:
  - "Destroy Writer" — simulates writer failure
  - "Stuck Writer" — simulates writer getting stuck
  - "Destroy Beacon" — removes a relay from the mesh
  - "Cut Satellite Link" — cuts the gateway-to-command-post link
  - "Restore Satellite Link" — restores the link
- **Restart panel**: Choose speed (normal/fast/very_fast) and mode (autonomous/guided)

### Step 8: Demonstrate return home

If the Writer is exploring (not yet FAILED/STUCK/HOME):

1. In the harness, click "Return Home" (or use the mission dispatch)
2. The gateway publishes on `/living_map/writer_return_request`
3. The Writer transitions to returning state
4. The Writer navigates back to the entrance
5. Robot status shows `at_entrance: true`

### Step 9: Stop and reset

Press **Ctrl+C** in terminal 1 to stop the simulation.

```bash
./scripts/reset_demo.sh
```

This clears persistent beacon state and runtime files for a clean replay.

## Option B: Headless information-flow demo

For demonstration without ROS 2 or Gazebo (e.g., on a laptop without GPU):

```bash
cd ~/IEEE_TSYP
python3 tools/headless_demo.py
```

This exercises:
- Beacon message encoding and decoding
- Radio mesh frame relay
- Gateway translation from RF frames to ROS messages
- Executor mission planning from inherited beacon memories

It does **not** validate physical navigation, SLAM, or Gazebo behaviour.

## Option C: Standalone dashboard demo

To demonstrate the dashboard without the full simulation:

```bash
cd ~/IEEE_TSYP
python3 -m living_map_command_post.web --snapshot docs/results/run_return_state.json
```

This loads a recorded gateway snapshot and serves the dashboard with that
static state. Useful for showing the UI, jury report, and telemetry bar
without running the full stack.

## Key talking points for jury demonstration

1. **Memory belongs to the environment**: Beacons persist independently of the
   Writer. Even if the Writer is destroyed, the map and memories survive.

2. **Communication boundary is explicit**: Nothing crosses the mine boundary
   except through the gateway. The link sim models real-world latency and
   outages.

3. **Fleet safety**: Fire before victims. E-STOP halts everything. No auto-resume.

4. **Compact protocol**: 33-byte CRC-protected frames. Efficient mesh relay.

5. **Return verification**: `at_entrance` and `return_failed` provide concrete
   return status for jury verification.

6. **Jury report**: Printable PDF with all required handbook deliverables.

7. **178 automated tests**: Protocol, mesh, transport, fleet, dashboard, and
   integration tests all pass.

## Troubleshooting during demonstration

| Problem | Solution |
|---|---|
| Gazebo blank | Check GPU drivers; retry with `LIVING_MAP_RVIZ=false` |
| Robots frozen | Check `/clock` topic; wait for Nav2 lifecycle activation |
| Dashboard not loading | Verify port 8081; check `curl http://localhost:8081/api/state` |
| E-STOP not working | Verify gateway node is running; check `/cmd_vel` topics |
| Jury report blank | Ensure popup blocker is disabled; check browser console |
| Writer not returning | Verify `writer_return_request` topic; check writer state |
