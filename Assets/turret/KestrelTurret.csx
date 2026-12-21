/// Kestrel uses Sandbox signals directly, so no addon mount order is required.
[Title( "Kestrel Turret Mount" ), Icon( "track_changes" )]
public sealed class KestrelTurret : Component, Component.IPressable
{
    [Sync( SyncFlags.FromHost )] public BaseSandboxWeapon Gun { get; private set; }
    [Sync( SyncFlags.FromHost )] public bool Armed { get; private set; }
    [Sync( SyncFlags.FromHost )] public bool Tracking { get; private set; }
    [Sync( SyncFlags.FromHost )] public int Mode { get; private set; }
    [Sync( SyncFlags.FromHost )] public float Pan { get; private set; }
    [Sync( SyncFlags.FromHost )] public float Tilt { get; private set; }

    [Sync( SyncFlags.FromHost )] public float MaxHealth { get; private set; } = 250f;
    [Sync( SyncFlags.FromHost )] public float Health { get; private set; } = 250f;
    float previousHealth = 250f;
    double hitUntil;

    // Native Prop receives damage on the existing two colliders and handles breakage.
    // The weapon has its own network root. Release it before the retainer disappears.
    Prop housing;

    void ReleaseMount()
    {
        Disarm();
        if ( Gun.IsValid() && !Gun.IsHeld ) TurretGun.Detach( Gun, null );
        ResetMount();
    }

    [SignalInput] public bool Enable { get; set; }
    [SignalInput] public bool Fire { get; set; }
    [Property, Sync( SyncFlags.FromHost ), Hide, SignalOutput.Bool]
    public SignalOutput Locked { get; set; } = new();
    [Property, Sync( SyncFlags.FromHost ), Hide, SignalOutput.Bool]
    public SignalOutput Mounted { get; set; } = new();

    GameObject swivel;
    GameObject cradle;
    GameObject mount;
    GameObject target;
    Guid keeper;
    double nextPress;
    double nextScan;
    double alignedSince;
    bool connected;

    GameObject Child( GameObject parent, string name )
    {
        if ( parent.IsValid() )
            foreach ( var node in parent.Children )
                if ( node.Name == name ) return node;
        return null;
    }

    bool Ready()
    {
        if ( mount.IsValid() && swivel.IsValid() && cradle.IsValid() ) return true;
        swivel = Child( GameObject, "Yaw" );
        cradle = Child( swivel, "Cradle" );
        mount = Child( cradle, "Mount" );
        return mount.IsValid();
    }

    string ModeName()
    {
        var group = Mode >= 2 ? "Hostile NPCs + other players" : "Hostile NPCs";
        return group + (Mode % 2 == 1 ? " / Signal" : " / Auto");
    }

    public bool CanPress( IPressable.Event e ) => Health > 0;
    public bool Pressing( IPressable.Event e ) => false;
    public void Release( IPressable.Event e ) { }
    public bool Press( IPressable.Event e )
    {
        Operate( Input.Down( "duck" ), Input.Down( "run" ) );
        return true;
    }

    public IPressable.Tooltip? GetTooltip( IPressable.Event e )
    {
        var text = "Mount active gun";
        if ( Gun.IsValid() )
        {
            text = Armed ? (Tracking ? "Locked / Disarm" : "Armed / Disarm") : "Safe / Arm";
            if ( Input.Down( "duck" ) ) text = "Detach gun";
            else if ( !Armed && Input.Down( "run" ) ) text = "Change mode";
            text += "  •  " + ModeName();
        }
        return new IPressable.Tooltip( MathF.Ceiling( Health ).ToString() + "/" + MaxHealth.ToString() + " HP  •  " + text, "track_changes", null );
    }

    void Tell( Connection client, string message )
    {
        Sandbox.UI.Notices.SendNotice( client, "track_changes", Color.White, message, 4f );
    }

    [Rpc.Host]
    public void Operate( bool remove, bool cycle )
    {
        var caller = Rpc.Caller;
        if ( Health <= 0 || caller is null || caller != GameObject.GetComponent<Ownable>()?.Owner || !Active || !Ready() ) return;
        if ( Time.NowDouble < nextPress ) return;
        nextPress = Time.NowDouble + 0.25;
        var player = Player.FindForConnection( caller );
        if ( !player.IsValid() || player.Health <= 0 ) return;
        var eye = player.EyeTransform;
        var sight = Scene.Trace.Ray( eye.Position, eye.Position + eye.Rotation.Forward * 128f )
            .IgnoreGameObjectHierarchy( player.GameObject ).Run();
        if ( sight.StartedSolid || !sight.Hit || sight.GameObject?.Root != GameObject ) return;
        if ( !Gun.IsValid() )
        {
            ResetMount();
            if ( remove || cycle ) return;
            Gun = TurretGun.Attach( player, mount );
            if ( !Gun.IsValid() )
            {
                Tell( caller, "Equip a Sandbox firearm or RPG, then press Use." );
                return;
            }
            Tilt = KestrelGrip.Travel( Gun, Tilt );
            Pose();
            TurretGun.Pose( Gun, mount );
            keeper = caller.Id;
            connected = true;
            Mounted.Emit( this, true, player );
            Tell( caller, "Mounted safe. Use to arm, Run + Use for mode, Duck + Use to detach." );
            return;
        }
        if ( keeper != caller.Id ) return;
        if ( remove )
        {
            Disarm();
            if ( !TurretGun.Detach( Gun, player ) )
            {
                Tell( caller, "Safe. Unable to release the gun." );
                return;
            }
            ResetMount();
            Tell( caller, "Gun detached." );
            return;
        }
        if ( cycle )
        {
            if ( !Armed ) Mode = (Mode + 1) % 4;
            Tell( caller, Armed ? "Disarm before changing modes." : ModeName() );
            return;
        }
        if ( Armed ) Disarm();
        else Armed = true;
        Tell( caller, (Armed ? "Armed — " : "Safe — ") + ModeName() );
    }

    void SetLock( bool value )
    {
        if ( Tracking == value ) return;
        Tracking = value;
        Locked.Emit( this, value );
    }

    void Forget()
    {
        target = null;
        alignedSince = 0;
        SetLock( false );
    }

    void Disarm()
    {
        Armed = false;
        Forget();
    }

    void ResetMount()
    {
        Disarm();
        Gun = null;
        Mode = 0;
        keeper = Guid.Empty;
        if ( connected ) Mounted.Emit( this, false );
        connected = false;
    }

    KestrelGrip grip;
    BaseSandboxWeapon shownGun;

    void RefreshGrip()
    {
        if ( shownGun == Gun && Gun.IsValid() ) return;
        if ( grip is not null ) grip.Clear();
        grip = null;
        shownGun = Gun;
        if ( !Gun.IsValid() ) return;
        grip = KestrelGrip.ForGun( Gun );
        if ( grip is not null ) grip.Show( mount );
    }

    protected override void OnDisabled()
    {
        if ( grip is not null ) grip.Clear();
        grip = null;
        shownGun = null;
        if ( !Networking.IsHost ) return;
        ReleaseMount();
    }

    protected override void OnDestroy()
    {
        if ( Networking.IsHost && Gun.IsValid() && !Scene.IsDestroyed )
            ReleaseMount();
    }

    void Pose()
    {
        swivel.LocalRotation = Rotation.FromYaw( Pan );
        cradle.LocalRotation = Rotation.FromPitch( KestrelGrip.Travel( Gun, Tilt ) );
    }

    protected override void OnUpdate()
    {
        if ( !Ready() ) return;
        if ( !Networking.IsHost ) Pose();
        if ( Gun.IsValid() || grip is not null ) RefreshGrip();
        if ( Health < previousHealth ) hitUntil = Time.NowDouble + 0.16;
        previousHealth = Health;
        var renderer = cradle.GetComponent<ModelRenderer>();
        if ( renderer.IsValid() )
        {
            var tint = Tracking ? new Color( 1f, 0.32f, 0.24f ) : (Armed ? new Color( 1f, 0.8f, 0.46f ) : Color.White);
            if ( Time.NowDouble < hitUntil ) tint = new Color( 2f, 0.12f, 0.05f );
            if ( renderer.Tint != tint ) renderer.Tint = tint;
        }
    }

    // Stable tracking while visible. A blocked line breaks the dwell immediately.
    Vector3 AimPoint( GameObject subject )
    {
        var human = subject.GetComponent<Player>();
        if ( human.IsValid() ) return human.EyeTransform.Position - Vector3.Up * 10f;
        return subject.GetComponent<Sandbox.Npcs.CombatNpc.CombatNpc>().EyePosition - Vector3.Up * 10f;
    }

    // Account for the bore sitting above the trunnion. Measuring from the
    // current muzzle instead would vary the reach test as the cradle turns.
    float RequiredTilt( Vector3 point )
    {
        var offset = point - cradle.WorldPosition;
        var height = Vector3.Dot( Gun.AimRay.Position - cradle.WorldPosition, cradle.WorldRotation.Up );
        var angle = Rotation.LookAt( WorldRotation.Inverse * offset.Normal, Vector3.Up ).Angles();
        return angle.pitch + MathF.Asin( Math.Clamp( height / offset.Length, -1f, 1f ) ) * 57.29578f;
    }

    bool Visible( GameObject subject )
    {
        if ( !subject.IsValid() || !subject.Active ) return false;
        var human = subject.GetComponent<Player>();
        if ( human.IsValid() )
        {
            if ( Mode < 2 || human.Health <= 0 || human.Network.Owner is null || human.Network.Owner.Id == keeper ) return false;
        }
        else
        {
            var npc = subject.GetComponent<Sandbox.Npcs.CombatNpc.CombatNpc>();
            if ( !npc.IsValid() || npc.Friendly || npc.Health <= 0 ) return false;
        }
        var point = AimPoint( subject );
        var offset = point - mount.WorldPosition;
        var minimum = Gun is RpgWeapon ? 512f : 48f;
        if ( offset.Length < minimum || offset.Length > 1800f ) return false;
        var elevation = Vector3.Dot( offset.Normal, WorldRotation.Up );
        if ( elevation < -0.55f || elevation > 0.93f ) return false;
        var pitch = RequiredTilt( point );
        if ( KestrelGrip.Travel( Gun, pitch ) != pitch ) return false;
        var trace = Scene.Trace.Ray( mount.WorldPosition, point ).IgnoreGameObjectHierarchy( GameObject ).Run();
        return !trace.StartedSolid && trace.Hit && trace.GameObject?.Root == subject.Root;
    }

    void Consider( GameObject candidate )
    {
        if ( target.IsValid() && (candidate.WorldPosition - WorldPosition).Length >= (target.WorldPosition - WorldPosition).Length ) return;
        if ( Visible( candidate ) ) target = candidate;
    }

    void Seek()
    {
        nextScan = Time.NowDouble + 0.2;
        foreach ( var npc in Scene.GetAllComponents<Sandbox.Npcs.CombatNpc.CombatNpc>() )
            Consider( npc.GameObject );
        if ( Mode >= 2 )
            foreach ( var player in Scene.GetAllComponents<Player>() ) Consider( player.GameObject );
    }

    public static bool Permit( bool armed, bool tracking, bool wired, bool power, bool trigger )
    {
        return armed && tracking && (!wired || (power && trigger));
    }

    public static float Turn( float current, float desired, float step )
    {
        var distance = desired - current;
        if ( distance > 180f ) distance -= 360f;
        if ( distance < -180f ) distance += 360f;
        var result = current + Math.Clamp( distance, -step, step );
        if ( result > 180f ) result -= 360f;
        if ( result < -180f ) result += 360f;
        return result;
    }

    protected override void OnFixedUpdate()
    {
        if ( !Networking.IsHost || !Ready() ) return;
        if ( !housing.IsValid() ) housing = GameObject.GetComponent<Prop>();
        if ( housing.IsValid() && Health != housing.Health ) Health = housing.Health;
        if ( Health <= 0 )
        {
            if ( Gun.IsValid() ) ReleaseMount();
            return;
        }
        if ( !Gun.IsValid() )
        {
            if ( connected ) ResetMount();
            return;
        }
        var owner = GameObject.GetComponent<Ownable>()?.Owner;
        if ( owner is null || owner.Id != keeper || !TurretGun.Connected( Gun, GameObject ) )
        {
            Disarm();
            if ( Gun.IsHeld || TurretGun.Detach( Gun, null ) ) ResetMount();
            return;
        }
        var player = Player.FindForConnection( owner );
        if ( !player.IsValid() || player.Health <= 0 ) Disarm();
        TurretGun.Pose( Gun, mount );
        var wired = Mode % 2 == 1;
        if ( !Armed || (wired && !Enable) )
        {
            Forget();
            return;
        }
        if ( !Visible( target ) )
        {
            Forget();
            if ( Time.NowDouble < nextScan ) return;
            Seek();
            if ( !target.IsValid() ) return;
        }
        var point = AimPoint( target );
        var local = WorldRotation.Inverse * (point - Gun.AimRay.Position).Normal;
        var bearing = Rotation.LookAt( local, Vector3.Up ).Angles();
        Pan = Turn( Pan, bearing.yaw, 160f * Time.Delta );
        Tilt = KestrelGrip.Travel( Gun, Turn( Tilt, RequiredTilt( point ), 105f * Time.Delta ) );
        Pose();
        TurretGun.Pose( Gun, mount );
        var muzzle = Gun.AimRay;
        var forward = muzzle.Forward;
        var obstruction = Scene.Trace.Ray( mount.WorldPosition, muzzle.Position )
            .IgnoreGameObjectHierarchy( GameObject ).IgnoreGameObjectHierarchy( Gun.GameObject ).Run();
        var distance = (point - muzzle.Position).Length;
        var path = Scene.Trace.Ray( muzzle.Position, muzzle.Position + forward * (distance + 24f) )
            .IgnoreGameObjectHierarchy( GameObject ).Run();
        if ( obstruction.Hit || obstruction.StartedSolid || Vector3.Dot( forward, (point - muzzle.Position).Normal ) < 0.9998f ||
            path.StartedSolid || !path.Hit || path.GameObject?.Root != target.Root )
        {
            alignedSince = 0;
            SetLock( false );
            return;
        }
        if ( alignedSince == 0 ) alignedSince = Time.NowDouble;
        SetLock( Time.NowDouble - alignedSince >= 0.2 );
        if ( Gun.IsValid() && Permit( Armed, Tracking, wired, Enable, Fire ) ) TurretGun.Fire( Gun, mount, player );
    }
}
