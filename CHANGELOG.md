# Kestrel | Turret Mount changelog

## 1.3.0 (2026-12-26)

- **Easy wiring:** on a newly placed mount, one button on **Fire** is enough. Your own wires arm it, so you only mount a gun. It finds targets itself, or uses **Target**, **Aim**, or **Yaw** and **Pitch** when you wire them. Mounts from older saves work as before; turn on **Easy wiring** in their settings to use it.
- **Filter:** wire a Player Filter from Circuit in, and the turret only targets the players it lets through, plus hostile NPCs. It never targets its owner.
- **Use** switches a wired turret off, and it stays off, through saves too, until Use again or **Enable** going from off to on.
- Aim at the mount, or read it with Wire, to see why it is not firing, such as "Waiting for Fire" or "Switched off by hand".
- New inputs: **HoldFire** aims without firing, **Rest** turns back to the middle, and **TargetPlayers** switches players on or off as targets.
- The mount is placed only from Circuit's parts list (Q → Circuit). It is no longer in Sandbox's Entities tab.
- Without Buildkit | Circuit a new mount cannot be placed. Saved mounts still load and work.
- Placing it from Circuit is checked against Sandbox's spawn limits and the game's spawn rules.

## 1.2.0 (2026-12-24)

- Runs in normal s&box Sandbox again and needs nothing else. Sandbox Extender is no longer used.
- No feature of the mount is removed.

## 1.1.0 (uploaded 2026-12-24)

- Needs Sandbox Extender. It no longer loads in normal Sandbox.
- Works with Buildkit | Circuit: the turret carries its own Circuit part, so you can wire it, steer it and read it back.
- The mount keeps its Signal and player-targeting mode when a gun is mounted or removed.
- The base has a new recessed nameplate.
- The Circuit part stays after the scripts are rebuilt in the same session.

## 1.0.0

First Workshop release (last updated 2026-12-21).
