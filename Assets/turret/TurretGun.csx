// Host only. Keep the actual weapon, including its magazine, rates and native effects.
public static class TurretGun
{
    public static bool Supported( BaseSandboxWeapon gun )
    {
        return gun.IsValid() && (gun is BaseBulletWeapon || gun is RpgWeapon);
    }

    public static BaseSandboxWeapon Attach( Player player, GameObject mount )
    {
        if ( !Networking.IsHost || !player.IsValid() || !mount.IsValid() ) return null;
        var root = mount.Root;
        if ( root.GetComponentInChildren<BaseSandboxWeapon>( true ).IsValid() ) return null;
        var inventory = player.GetComponent<PlayerInventory>();
        if ( !inventory.IsValid() ) return null;
        var gun = inventory.ActiveWeapon as BaseSandboxWeapon;
        if ( !Supported( gun ) || gun.Owner != player || !gun.CanBeDropped ) return null;
        var body = gun.GetComponent<Rigidbody>( true );
        var shape = gun.GetComponent<ModelCollider>( true );
        if ( !body.IsValid() || !shape.IsValid() || !shape.Model.IsValid() || shape.Model.IsError ) return null;

        // Respect game drop restrictions and switch off the held item normally.
        inventory.Drop( gun );
        if ( !gun.IsValid() || gun.IsHeld || gun.Inventory.IsValid() || !gun.IsDropped ) return null;
        body.Velocity = Vector3.Zero;
        body.AngularVelocity = Vector3.Zero;
        body.MotionEnabled = false;
        shape.Enabled = false;
        // Keep an independent network root so deleting the pedestal cannot delete the gun.

        // Same two-ended grouping as Sandbox ManualLink.CreatePair. This prevents
        // touch pickup of a mounted gun without changing its bindings or signals.
        var seat = new GameObject( root, false, "kestrel-retainer" );
        var clip = new GameObject( gun.GameObject, false, "kestrel-grip" );
        seat.AddComponent<ManualLink>().Body = clip;
        clip.AddComponent<ManualLink>().Body = seat;
        clip.NetworkSpawn();
        seat.NetworkSpawn();
        Pose( gun, mount );
        return gun;
    }

    public static bool Connected( BaseSandboxWeapon gun, GameObject root )
    {
        if ( !Supported( gun ) || gun.IsHeld || !gun.IsDropped ) return false;
        foreach ( var child in gun.GameObject.Children )
        {
            if ( child.Name != "kestrel-grip" || child.IsDestroyed ) continue;
            var link = child.GetComponent<ManualLink>( true );
            if ( !link.IsValid() || !link.Body.IsValid() || link.Body.IsDestroyed || link.Body.Parent != root ) continue;
            if ( link.Body.GetComponent<ManualLink>( true )?.Body == child ) return true;
        }
        return false;
    }

    public static void Pose( BaseSandboxWeapon gun, GameObject mount )
    {
        if ( !Networking.IsHost || !Supported( gun ) || !mount.IsValid() || gun.IsHeld ) return;

        var shape = gun.GetComponent<ModelCollider>( true );
        if ( !shape.IsValid() || !shape.Model.IsValid() || shape.Model.IsError ) return;

        // Preserve authored roll while aligning the actual standalone muzzle to +X.
        var local = gun.WorldRotation.Inverse * gun.AimRay.Forward;
        var alignment = Rotation.LookAt( local, MathF.Abs( local.z ) > 0.99f ? Vector3.Right : Vector3.Up ).Inverse;
        var fit = KestrelGrip.ForGun( gun );
        if ( fit is not null )
        {
            gun.WorldRotation = mount.WorldRotation * alignment;
            gun.WorldPosition = mount.WorldPosition + mount.WorldRotation * fit.Offset;
            return;
        }
        var center = alignment * (shape.Model.Bounds.Center * gun.WorldScale);
        // Project the dropped model's real extents into cradle space. Wide receivers
        // rest on the jaw tops rather than clipping into the five-unit throat.
        var half = shape.Model.Bounds.Size * gun.WorldScale * 0.5f;
        var front = alignment.Forward * half.x;
        var side = alignment.Right * half.y;
        var up = alignment.Up * half.z;
        var height = MathF.Abs( front.z ) + MathF.Abs( side.z ) + MathF.Abs( up.z );
        var width = MathF.Abs( front.y ) + MathF.Abs( side.y ) + MathF.Abs( up.y );
        if ( width > 2.5f ) height += 2.19f;
        gun.WorldRotation = mount.WorldRotation * alignment;
        gun.WorldPosition = mount.WorldPosition + mount.WorldRotation * (Vector3.Up * height - center);
    }

    public static bool Fire( BaseSandboxWeapon gun, GameObject mount, Player player )
    {
        if ( !Networking.IsHost || !Supported( gun ) || !mount.IsValid() || gun.IsHeld ) return false;
        if ( !Connected( gun, mount.Root ) ) return false;
        if ( Vector3.Dot( gun.AimRay.Forward, mount.WorldRotation.Forward ) < 0.995f ) return false;
        return gun.FirePrimary( player.IsValid() ? player.GameObject : null );
    }

    public static bool Detach( BaseSandboxWeapon gun, Player player )
    {
        if ( !Networking.IsHost || !Supported( gun ) || gun.IsHeld || !gun.IsDropped ) return false;

        foreach ( var child in gun.GameObject.Children )
        {
            if ( child.Name != "kestrel-grip" ) continue;
            var link = child.GetComponent<ManualLink>( true );
            if ( !link.IsValid() || !link.Body.IsValid() || link.Body.Name != "kestrel-retainer" ) continue;
            var peer = link.Body.GetComponent<ManualLink>( true );
            if ( !peer.IsValid() || peer.Body != child ) continue;
            // A queued destroy must not leave the retiring grip on the returned gun.
            child.SetParent( null, true );
            child.Destroy();
            break;
        }
        // Keep dropped weapons off the deck even when a duplicate blocks inventory return.
        var position = gun.WorldPosition + Vector3.Up * 8f;
        var side = gun.WorldRotation.Right;
        var ray = gun.Scene.Trace.Ray( position, position + side * 40f ).IgnoreGameObjectHierarchy( gun.GameObject ).Run();
        if ( ray.Hit || ray.StartedSolid ) side = -side;
        var drop = gun.Scene.Trace.Ray( position, position + side * 40f ).IgnoreGameObjectHierarchy( gun.GameObject ).Run();
        if ( !drop.StartedSolid ) position = drop.EndPosition - side * 3f;

        var body = gun.GetComponent<Rigidbody>( true );
        if ( body.IsValid() ) { body.MotionEnabled = true; body.Velocity = side * 42f; }
        var shape = gun.GetComponent<ModelCollider>( true );
        if ( shape.IsValid() ) shape.Enabled = true;
        gun.WorldPosition = position;

        // A duplicate taken by PlayerInventory can become an ammo donation.
        // Leave the original pickup in the world instead if it cannot return intact.
        if ( !player.IsValid() ) return true;
        var inventory = player.GetComponent<PlayerInventory>();
        if ( !inventory.IsValid() || inventory.HasWeapon( gun.GameObject ) ) return true;
        if ( inventory.Take( gun, false ) && gun.IsValid() && gun.Inventory == inventory )
            inventory.SwitchWeapon( gun, false );
        return true;
    }
}
