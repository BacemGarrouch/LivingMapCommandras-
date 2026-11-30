## What and why

<!-- One or two sentences. Link the handbook task (e.g. Task 2.6) if there is one. -->

## Area

- [ ] Member 1 · radio, protocol, gateway (`living_map_gateway`, `living_map_beacons`)
- [ ] Member 2 · dispatcher (`living_map_command_post`)
- [ ] Member 3 · datum, map, keep-outs (`coordinate.py`, `map_codec.py`, `policy.py`, `config/gps_anchor.yaml`)
- [ ] Member 4 · dashboard (`living_map_dashboard`, `web.py`)
- [ ] Robot-team contract (topics, messages): agreed with the robot team?

## How it was checked

- [ ] `python -m pytest -q`
- [ ] `./scripts/run_standalone.sh` and tried in the browser
- [ ] Run under ROS 2 / Gazebo (say what you ran)
