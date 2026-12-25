# Kestrel Turret Mount

[Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3860449104) | [DEV](https://steamcommunity.com/sharedfiles/filedetails/?id=3860470050)

![Kestrel Turret Mount](Art/mount.jpg)

Enable one edition of **Kestrel | Turret Mount** in s&box Sandbox. It needs no other addon. Look under Entities → Construction for **Kestrel Turret Mount**. The spawn menu assigns the owner. Place it on a flat surface and freeze the base if needed.

| Owner action | Result |
| --- | --- |
| Equip a gun, aim at the base and press Use | Mount the same weapon in safe mode |
| Use again | Arm or disarm |
| Run + Use while safe, with a gun mounted | Cycle NPC Auto, NPC Signal, NPC + players Auto, NPC + players Signal |
| Duck + Use | Disarm and return the gun. If inventory cannot accept it, the gun drops beside the mount. |

The mount starts with 250 HP. Aim at the base to see remaining health. Hits flash the cradle red. Destruction disarms the mount and drops its original gun for pickup.

The cradle turns amber when armed and red after lock. The turret tracks hostile Sandbox combat NPCs by default. The two player modes also target other living players, including teammates. The owner is excluded from selection. Projectile spread and explosions can still hurt bystanders. The host checks owner, reach, visibility, muzzle clearance and a continuous 0.2 second alignment interval. A blocked shot breaks lock. Loss of the owner disarms the turret. With an RPG mounted, the turret does not fire at targets closer than 512 units.

See the [control API](Api.md) for host commands, native signal handback, telemetry and controller checks.

## Wiring

No Wire tool or Circuit dependency is needed. In Signal modes, arm locally, then hold the native Sandbox **Enable** input high to track and **Fire** high to allow shooting after lock. **Mounted** and **Locked** are boolean outputs. Use Sandbox signal connections with compatible Circuit outputs. Auto modes ignore the two inputs. Disarming prevents Kestrel from issuing shots. Independent Sandbox signal and seat bindings on a dropped weapon can still fire that weapon. Disconnect those controls before mounting if you need the turret to have exclusive control.

Without Circuit, use Signal mode and arm the turret yourself. In Signal modes with any Circuit input wired, control comes from Circuit and an unwired input reads false; removing the last wire returns control to the native inputs. Auto modes ignore Circuit inputs too. Missing controller updates stop tracking after 0.35 seconds. Targeting Mode 0 chooses an eligible target automatically, 1 tracks Target Entity, 2 aims at Aim Position in world space, and 3 uses base-relative Yaw and Pitch in degrees (positive pitch points down). A manual bearing alone cannot fire at empty space. Existing player-mode, owner, range, obstruction and lock checks still apply. Positive Target Range values can reduce the 1800-unit limit. Reload requests a native reload on a rising edge when the gun permits it. A dropped weapon generally has no reserve inventory. No ammunition is granted.

Each stock fit has a two-sided actuator cover around the trigger guard and a separate padded support under the body. The launcher uses an offset guard. [Compare side and close-up views](Art/actuator-audit/all-guns.png). The labels show mechanical travel. The narrower targeting cone still applies. Travel checks sampled stock renderer triangles every degree at zero pan against the yoke and base. They do not prove clearance for every continuous rotation or modified weapon. Both padded shoes contact the model by design. Firing reports a successful mount-issued shot for 120 ms. Ammo reads the native primary clip or reserve for clipless weapons and preserves the engine value of -1 on uninitialized guns.

## Circuit

The mount needs no other addon. With BuildKit Circuit enabled too, it is also a Circuit part. Circuit support lives in `Assets/turret/circuit` as text, and `KestrelCircuitLoader.csx` loads it only once Circuit's types exist. Never turn those files back into `.csx`: the engine disables a whole addon when a script names a type nothing supplies.

### Wiring and inspection

Place **Kestrel Turret** from Q → Circuit (under Construction), or spawn **Kestrel Turret Mount** from Sandbox Entities. The host checks for owned mounts every quarter second and attaches the Circuit component to the original root. Aim Wire at the base to connect or inspect it. Settings, at placement or live from Wire: **Wire control** (Signal mode), **Target players** and **Range** (used when Range is unwired; zero means the full 1800). The range applies only in Signal modes with at least one input wired.

| Input | Type | Meaning |
| --- | --- | --- |
| Enable, Fire, Reload | Bool | Independent requests. Missing links read false. |
| Aim | Vector | World point |
| Target | Entity | Requested target |
| Yaw, Pitch | Number | Local angles in degrees |
| Mode | Number | 0 automatic hostile, 1 entity, 2 world point, 3 local angles |
| Range | Number | Overrides Default Range |

| Output | Type |
| --- | --- |
| Mounted, Locked, Firing, Armed | Bool |
| Health, Ammo | Number |
| Target | Entity |
| Position | Vector |
| Weapon | String |

Circuit controls wiring and editing permissions. The owner selects Signal mode with **Wire control** or Run+Use and still arms locally. The mode survives mounting and detaching a weapon. The turret retains its own targeting and firing checks. Any live control link takes over from native inputs, so wire Enable and Fire separately. Removing the last live input releases control. Output-only inspection leaves native signals available.

### Wire readout

All 18 rows fit Circuit v1’s default 256 characters. Flags show 1 or 0. Entity rows show set or a dash. Numbers may round to whole units or thousands (k). A hash indicates overflow. Long weapon names end in ~. Only the displayed text is compacted. Wires carry the original values.

## Compatibility

The host drops the active weapon through its inventory and links the original independent weapon to the mount. Native FirePrimary handles firing and cooldowns. A mounted gun does not use up ammunition: it keeps firing and Ammo stays where it was. The supported gun families are BaseBulletWeapon and RpgWeapon, requiring drop permission, a Rigidbody and a valid ModelCollider. Stock candidates checked against installed source and prefab data are USP, Colt 1911, revolver, MP5, M4A1, sniper, shotgun and RPG. Melee, throwables, tools and arbitrary custom weapon implementations are outside this adapter.

## Verification

With a [buildkit](https://github.com/ZSG-Studios/buildkit) checkout in a folder named `buildkit` beside this one, run `pwsh -NoProfile -File Tools/Check.ps1` from the project root; it checks against the master engine named in [`buildkit/tools/Engine.ps1`](https://github.com/ZSG-Studios/buildkit/blob/main/tools/Engine.ps1). This checks the prefab graph, binds the addon scripts as C# against installed Sandbox source and engine references, exercises the actual turn and fire predicates and checks stock weapon component types. The offline suite also checks the 250 HP housing, command timeout, mode changes and yaw and pitch limits.

Offline checks do not exercise Sandbox's script interpreter, asset compiler or network play. In a disposable Sandbox game, verify spawn and owner-only mounting, gun fit, aim and ammunition on each weapon, blocked and friendly targets, signal inputs and outputs, late guest visibility, safe return on detach and pickup after removal or disconnect.

Saving or duplicating with a gun mounted is unverified. Detach before saving or duplicating.
