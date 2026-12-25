# dora-mujoco-husky

A MuJoCo-based Clearpath Husky mobile-robot simulation node. It consumes
velocity commands, steps a physics-accurate Husky model, and emits the robot's
position and velocity feedback.

## Behavior

On startup the node downloads the required Husky meshes, loads the
`husky/husky.xml` MuJoCo model, and opens a passive viewer window by default. With `HEADLESS=true`,
it runs the same physics simulation without a viewer.

For each `cmd_vel` input it:

- reads linear velocity from index 0 (clamped to [-2.0, 2.0] m/s) and angular
  velocity from index 5 (clamped to [-3.0, 3.0] rad/s),
- converts them to left/right wheel velocities (wheel radius 0.17775 m, track
  width 0.59 m) and applies them to the four wheel actuators,
- advances the simulation one step and syncs the viewer if enabled,
- emits the base `position` (qpos[:3]) and `velocity` (qvel[:3]).

Inputs other than `cmd_vel` are ignored.

## Inputs

- `cmd_vel`: velocity command array. Index 0 = linear velocity (m/s, clamped to
  [-2.0, 2.0]); index 5 = angular velocity (rad/s, clamped to [-3.0, 3.0]).

## Outputs

- `position`: base position `[x, y, z]` from MuJoCo `qpos`, float64.
- `velocity`: base velocity `[vx, vy, vz]` from MuJoCo `qvel`, float64.

## Environment variables

- `HEADLESS` (default: `false`): set to `true` or `1` to disable the
  viewer when running on a machine without a graphical display.

## Usage

Drive the sim from a gamepad and inspect its output:

```yaml
nodes:
  - id: gamepad
    hub: gamepad@^0.5
    inputs:
      tick: dora/timer/millis/10
    outputs:
      - cmd_vel

  - id: mujoco_husky
    hub: dora-mujoco-husky@^0.5
    inputs:
      cmd_vel: gamepad/cmd_vel
    outputs:
      - position
      - velocity
```

Set `HEADLESS: "true"` in the simulation node's `env:` mapping when
running without a display. Meshes are still required on startup.

## Build

```bash
pip install .
```

## Headless smoke test

With the DORA 1.1.0 CLI and Python bindings installed in an active environment,
install this node from its source directory, then run:

```bash
uv pip install . "dora-rs==1.1.0" "dora-rs-cli==1.1.0"
dora run tests/headless-smoke/dataflow.yml --stop-after 120s
```

The first run needs network access to download the meshes (allow more startup
time if needed). The test sends one velocity command and checks that both
outputs contain three finite float64 values before printing
`VERIFIED_HUSKY_OUTPUT`. No gamepad or display is needed.
