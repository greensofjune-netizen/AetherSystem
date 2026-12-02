# Robotics Interlock Architecture — Design

Status: **DESIGN ONLY — no hardware integration exists or is authorized by
this document.** This records the gate architecture that any future physical
actuation must pass through. It extends, and never weakens, the shared
fail-closed autonomy policy (`src/aether_engine/autonomy_policy.py`), which
already requires explicit human approval **and** verified device-specific
interlocks for every `PHYSICAL_ACTUATION` action, with no override path.

## Principles

1. **Fail closed, always.** Unknown devices, unknown actions, expired
   approvals, and unverifiable interlocks all resolve to *no motion*.
2. **Approval is per action, not per session.** A human approves one named
   action on one named device with explicit parameters; approval cannot be
   inherited, cached across actions, or granted by model output.
3. **Interlocks are verified, not declared.** A device claiming an emergency
   stop is not a device with an emergency stop; every interlock must be
   exercised and observed before the gate opens, every session.
4. **Simulation first.** Every action must run and pass in simulation before
   the same code path is permitted near hardware. The simulator and the
   hardware adapter present identical interfaces, so the gate cannot tell a
   test from a drill — but the registry can tell both from the real thing.
5. **The table deliberates; it never actuates.** No chat, agent, Round Table,
   or scheduled workflow may hold an approval token. Only the interactive
   human surface can mint one.

## The gate, in order

```
Request → Device registry → Action allowlist → Human approval (fresh, specific)
        → Interlock verification drill → Bounded execution → Telemetry record
```

- **Device registry.** Static, human-edited list of known devices with their
  declared interlocks (e-stop, soft limits, watchdog heartbeat, torque and
  velocity bounds). Devices absent from the registry fail closed.
- **Action allowlist.** Named, parameter-bounded actions per device (for
  example `arm.move_joint(j, θ)` with hard joint limits). Free-form commands
  are structurally impossible, not merely forbidden.
- **Approval token.** Single-use, short-lived (minutes), bound to the device,
  action, and parameter hash. Minted only by the human at the Command Deck;
  recorded in the evidence ledger with who/what/when.
- **Interlock drill.** Before each approved action: heartbeat round-trip,
  e-stop assertion and release observed, soft-limit probe acknowledged. Any
  drill step failing or timing out voids the token.
- **Bounded execution.** Watchdog-supervised, time-capped, parameter-clamped,
  with the e-stop line monitored for the whole motion. Loss of heartbeat
  halts motion at the adapter, not in Python.
- **Telemetry record.** Every token minted, drill performed, action run, and
  halt taken is appended to the evidence ledger — including refusals.

## ROS2 position

ROS2 is the intended adapter layer when hardware work begins (`ros2` runtime
currently **NOT_INSTALLED**, as the Command Deck honestly reports). The
adapter will expose only the allowlisted actions as services; raw topic
publication from the engine side is out of scope by design. Simulation-first
means Gazebo or an equivalent must pass the identical gate before any
physical bring-up is even scheduled.

## What this document does not do

It grants no capability, approves no action, and schedules no hardware
purchase. It exists so that when wheels or arms arrive, the boundaries will
already have been older than the robot — which is the correct age order for
boundaries and robots.
