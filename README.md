# Kestrel Turret Mount

[Subscribe on Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3860449104)

![Kestrel Turret Mount](Art/mount.png)

A standalone Sandbox entity for facepunch.sandbox. Mount the addon in Sandbox and look under Entities → Construction for **Kestrel Turret Mount**. The spawn menu assigns the owner. Place it on a flat surface and freeze the base if needed.

| Owner action | Result |
| --- | --- |
| Equip a gun, aim at the base and press Use | Mount the same weapon in safe mode |
| Use again | Arm or disarm |
| Run + Use while safe | Cycle NPC Auto, NPC Signal, NPC + players Auto, NPC + players Signal |
| Duck + Use | Disarm and return the gun. If inventory cannot accept it, the gun drops beside the mount. |

The mount starts with 250 HP. Aim at the base to see remaining health. Hits flash the cradle red. Destruction disarms the mount and drops its original gun for pickup.

The cradle turns amber when armed and red after lock. The turret tracks hostile Sandbox combat NPCs by default. The two player modes also target other living players, including teammates. The owner is excluded from selection. Projectile spread and explosions can still hurt bystanders. The host checks owner, reach, visibility, muzzle clearance and a continuous 0.2 second alignment interval. A blocked shot breaks lock. Loss of the owner disarms the turret.

## Wiring

No Wire tool or Circuit dependency is needed. In Signal modes, arm locally, then hold the native Sandbox **Enable** input high to track and **Fire** high to allow shooting after lock. **Mounted** and **Locked** are boolean outputs. Use Sandbox signal connections with compatible Circuit outputs. Auto modes ignore the two inputs.

## Compatibility

The host drops the active weapon through its inventory and links the original independent weapon to the mount. Native FirePrimary handles firing and cooldowns. No extra ammunition is created by this addon. Detach to reload if needed. The supported gun families are BaseBulletWeapon and RpgWeapon, requiring drop permission, a Rigidbody and a valid ModelCollider. Stock candidates checked against installed source and prefab data are USP, Colt 1911, revolver, MP5, M4A1, sniper, shotgun and RPG. Melee, throwables, tools and arbitrary custom weapon implementations are outside this adapter.

## Verification

Run Tools/Check.ps1 with PowerShell 7 and FACEPUNCH_ENGINE set. This checks the prefab graph, binds the addon scripts as C# against installed Sandbox source and engine references, exercises the actual turn and fire predicates and checks stock weapon component types. Art/check.py runs in Blender from the project root and reimports the three FBXs and checks 361 pitch angles. Art/mount.png is the refined Blender render, Art/before.png is the first pass.

Offline checks do not exercise Sandbox's script interpreter, asset compiler or network play. In a disposable Sandbox game, verify spawn and owner-only mounting, gun fit, aim and ammunition on each weapon, blocked and friendly targets, signal inputs and outputs, late guest visibility, safe return on detach and pickup after removal or disconnect. Save/duplicate support is unverified. Detach before saving or duplicating.

## Rebuild the artwork

From the repository root, run Art/geometry.py and then Art/prepare.py with Blender. Run Art/bake.py with Python and NumPy, then run Art/mount.py with Blender. The generated textures and models are included in Assets.

## In-game weapon fit

[View all eight stock guns in the mount](Art/gun-audit/all-guns.png)
