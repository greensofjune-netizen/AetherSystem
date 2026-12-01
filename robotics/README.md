# Robotics reference sources

These files are **reference-only integration examples**, not controller-ready
motion programs. The repository's autonomy contract blocks physical actuation.
No source here opens a robot network socket, publishes a ROS 2 trajectory, or
executes an ABB/KUKA motion command.

## Local proof

- Rust: validates and serializes a finite kinematic frame. It has no networking
  dependency and does not transmit.
- ROS 2: validates six joint values and produces a preview object. Importing it
  does not require ROS 2, publish a trajectory, or move hardware.
- ABB RAPID: syntax-shaped reference stub with physical operations removed.
- KUKA KRL: syntax-shaped reference stub with EKI and motion removed.
- FANUC KAREL: six-value `X Y Z W P R` frame reference with S3 networking,
  file I/O, position/integer register writes, and teach-pendant handshake
  removed.
- G-code: validates a six-value frame against an explicit machine profile,
  bounds and feed rate, then exports a no-overwrite local reference file. Live
  serial streaming and tool/process enable commands are disabled.
- Farm/agriculture: `T-FARM-001` is a parametric tomato-support draft. It is not
  load-rated, UV-certified, root-safe, or field-proven. Its validator reports
  each missing physical and machine proof rather than converting a design target
  into a success claim.

ABB RobotStudio/RAPID, KUKA, and FANUC KAREL toolchains are not installed in this
repository. Their files are therefore **not vendor-compiler validated**.
A robot-specific
adapter must be reviewed against controller firmware/options, tool/base data,
payload, work envelope, singularities, speed/zone limits, safety PLC,
emergency-stop behavior, and an independent simulator dry-run before any
physical action can even be proposed.

Passing tests proves local schema/output behavior only. It does not prove robot
compatibility, safety, calibration, accuracy, or authorization.
