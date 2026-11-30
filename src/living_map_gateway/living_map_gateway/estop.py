"""Emergency stop as a radio broadcast from the gateway.

The command post sits beyond the long-distance link and has no direct line to
any robot, so an emergency stop is an uplink command like every other. The
gateway turns it into one broadcast on the mine radio. Only robots the mesh can
currently route to will hear it; the acknowledgement says exactly which ones,
so the operator never sees "all robots stopped" when one is out of reach.
"""
from __future__ import annotations

import json


def estop_delivery(engaged: bool, robot_routes: dict, robots: dict) -> dict:
    """Decide who hears an E-STOP (or release) broadcast.

    ``robot_routes`` is the mesh topology's per-robot route table and
    ``robots`` the gateway's latest telemetry per robot. A destroyed robot
    (state FAILED) cannot act on anything, so it is reported separately.
    """
    reachable, unreachable, lost = [], [], []
    for robot_id in sorted(set(robot_routes) | set(robots)):
        if (robots.get(robot_id) or {}).get("state") == "FAILED":
            lost.append(robot_id)
        elif (robot_routes.get(robot_id) or {}).get("connected"):
            reachable.append(robot_id)
        else:
            unreachable.append(robot_id)
    verb = "E-STOP broadcast" if engaged else "E-STOP release broadcast"
    if reachable:
        message = f"{verb} heard by {', '.join(reachable)}"
    else:
        message = f"{verb} sent, but no robot is in radio reach"
    if unreachable:
        message += f"; OUT OF REACH: {', '.join(unreachable)}"
    if lost:
        message += f"; lost: {', '.join(lost)}"
    return {"engaged": bool(engaged), "reachable": reachable, "unreachable": unreachable,
            "lost": lost, "message": message, "success": bool(reachable)}


def broadcast_payload(engaged: bool, robots: list[str], request_id: str) -> str:
    """The message carried on ``inside/estop``. Robots obey only if they are listed."""
    return json.dumps({"engaged": bool(engaged), "robots": list(robots), "request_id": request_id},
                      separators=(",", ":"))


def applies_to(payload: str, robot_id: str) -> bool | None:
    """Return the engaged flag if this broadcast reaches ``robot_id``, else None."""
    try:
        data = json.loads(payload)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict) or robot_id not in (data.get("robots") or []):
        return None
    return bool(data.get("engaged"))
