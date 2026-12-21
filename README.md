# Kestrel Turret Mount

[Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3860449104) | [DEV](https://steamcommunity.com/sharedfiles/filedetails/?id=3860470050)

![Kestrel Turret Mount](Art/mount.png)

Enable one edition of **Kestrel | Turret Mount** in Sandbox. Look under Entities → Construction for **Kestrel Turret Mount**. The spawn menu assigns the owner. Place it on a flat surface and freeze the base if needed.

| Owner action | Result |
| --- | --- |
| Equip a gun, aim at the base and press Use | Mount the same weapon in safe mode |
| Use again | Arm or disarm |
| Run + Use while safe | Cycle NPC Auto, NPC Signal, NPC + players Auto, NPC + players Signal |
| Duck + Use | Disarm and return the gun. If inventory cannot accept it, the gun drops beside the mount. |

The mount starts with 250 HP. Aim at the base to see remaining health. Hits flash the cradle red. Destruction disarms the mount and drops its original gun for pickup.

The cradle turns amber when armed and red after lock. The turret tracks hostile Sandbox combat NPCs by default. The two player modes also target other living players, including teammates. The owner is excluded from selection. Projectile spread and explosions can still hurt bystanders. The host checks owner, reach, visibility, muzzle clearance and a continuous 0.2 second alignment interval. A blocked shot breaks lock. Loss of the owner disarms the turret.

See the [control API](Api.md) for host commands, native signal handback, telemetry and controller checks.

## Wiring

No Wire tool or Circuit dependency is needed. In Signal modes, arm locally, then hold the native Sandbox **Enable** input high to track and **Fire** high to allow shooting after lock. **Mounted** and **Locked** are boolean outputs. Use Sandbox signal connections with compatible Circuit outputs. Auto modes ignore the two inputs. Disarming prevents Kestrel from issuing shots. Independent Sandbox signal and seat bindings on a dropped weapon can still fire that weapon. Disconnect those controls before mounting if you need the turret to have exclusive control.

The separate CircuitBridge adapter requires both Circuit and Kestrel. The standalone mount exposes native signals without the adapter. Use Signal mode and arm the turret yourself. With a bridge input wired, Enable and Fire come from Circuit. A disconnected bridge returns to native inputs. Missing controller updates stop tracking after 0.35 seconds. Targeting Mode 0 chooses an eligible target automatically, 1 tracks Target Entity, 2 aims at Aim Position in world space, and 3 uses base-relative Yaw and Pitch in degrees (positive pitch points down). A manual bearing alone cannot fire at empty space. Existing player-mode, owner, range, obstruction and lock checks still apply. Positive Target Range values can reduce the 1800-unit limit. Reload requests a native reload on a rising edge when the gun permits it. A dropped weapon generally has no reserve inventory. No ammunition is granted.

Each stock fit has a two-sided actuator cover around the trigger guard and a separate padded support under the body. The launcher uses an offset guard. [Compare side and close-up views](Art/actuator-audit/all-guns.png). The labels show mechanical travel. The narrower targeting cone still applies. Travel checks sampled stock renderer triangles every degree at zero pan against the yoke and base. They do not prove clearance for every continuous rotation or modified weapon. Both padded shoes contact the model by design. Firing reports a successful mount-issued shot for 120 ms. Ammo reads the native primary clip or reserve for clipless weapons and preserves the engine value of -1 on uninitialized guns.

## Compatibility

The host drops the active weapon through its inventory and links the original independent weapon to the mount. Native FirePrimary handles firing and cooldowns. No extra ammunition is created by this addon. Detach to reload if needed. The supported gun families are BaseBulletWeapon and RpgWeapon, requiring drop permission, a Rigidbody and a valid ModelCollider. Stock candidates checked against installed source and prefab data are USP, Colt 1911, revolver, MP5, M4A1, sniper, shotgun and RPG. Melee, throwables, tools and arbitrary custom weapon implementations are outside this adapter.

## Verification

Set `FACEPUNCH_ENGINE` to the local s&box installation and run `pwsh -NoProfile -File Tools/Check.ps1` from the project root. This checks the prefab graph, binds the addon scripts as C# against installed Sandbox source and engine references, exercises the actual turn and fire predicates and checks stock weapon component types. The offline suite also checks the 250 HP housing, command timeout, mode changes and yaw and pitch limits.

Offline checks do not exercise Sandbox's script interpreter, asset compiler or network play. In a disposable Sandbox game, verify spawn and owner-only mounting, gun fit, aim and ammunition on each weapon, blocked and friendly targets, signal inputs and outputs, late guest visibility, safe return on detach and pickup after removal or disconnect. Save/duplicate support is unverified. Detach before saving or duplicating.
