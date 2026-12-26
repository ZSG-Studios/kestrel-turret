# Kestrel control API

The [standalone component](Assets/turret/KestrelTurret.csx) supports native Sandbox signals and one host-side controller. Mount `turret/kestrel.prefab` through normal Sandbox ownership rules. Keep owner interactions on the base. The controller cannot attach a weapon or arm the mount.

## Choose one controller

| Mode | Targets | Control source |
|---|---|---|
| 0 | Hostile NPCs | Auto |
| 1 | Hostile NPCs | Signal |
| 2 | Hostile NPCs and other players | Auto |
| 3 | Hostile NPCs and other players | Signal |

Signal modes read boolean inputs `Enable` and `Fire`. Enable permits tracking. Fire requests shots after lock. Outputs `Mounted` and `Locked` report mount and target state. Auto modes ignore the remote command and both inputs.

A server adapter can call `turret.Drive(KestrelDrive value)` while it owns control. Validate the owner's rights in the adapter. The method checks host execution and stores the supplied object by reference. Use a fresh command per update and keep one writer per turret. No Circuit classes are required.

```cs
// Server example for a locally armed Signal mount. Track only.
turret.Drive( new KestrelDrive
{
    TargetingMode = 0,
    TargetRange = 900f,
    Enable = true,
    Fire = false
} );
```

Refresh within 0.35 seconds, for example every 0.1 seconds. A stale command stops tracking in Signal mode. Send a command with `Enable = false` to inhibit remote control while connected. **Calling `Drive(null)` hands control back to native inputs.** If native signals are already high, the armed mount can resume tracking and firing. Disarm before handing back control when firing would be unsafe.

## Command fields

`TargetingMode` is independent of the owner's mode. Positive `TargetRange` values limit range to at most 1800 units. Zero or negative selects the normal 1800-unit range. Supply finite values.

| TargetingMode | Required fields |
|---|---|
| 0 | Automatic selection within the owner's target policy |
| 1 | `HasTarget = true` and a valid `TargetEntity` |
| 2 | `HasAim = true` and world-space `AimPosition` |
| 3 | `HasYaw` or `HasPitch` with base-relative degrees in `Yaw` and `Pitch`. Positive pitch points down. Both numeric fields must be finite. |

Manual aim must still intersect an eligible subject within the weapon's travel limits. Owner exclusion, sight, muzzle clearance and alignment checks still apply. A rising `Reload` requests a native reload when permitted. An edge sent while disarmed or unpowered is consumed. Send false before requesting another reload.

## Readback and checks

Read synchronized `Gun`, `Armed`, `Tracking`, `Mode`, `Pan`, `Tilt`, `Health` and `MaxHealth` on the component. Sample `TargetEntity`, `TargetPosition`, `IsMounted`, `WeaponName`, `Ammo` and `Firing` on the host. Firing reports a short 120 ms window and may be missed by a slow sampler.

With an authorized test owner, check a disabled command, an expired command with native inputs high, explicit handback, a blocked target and an empty mount. Verify the original weapon is released once on destruction. Test any optional Circuit adapter separately from the standalone addon.
