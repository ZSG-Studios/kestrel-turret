// Contact sections measured across the dropped Sandbox model, in its native units.
// The rearward shoe offset keeps the grip and magazine behind the moving saddle.
public sealed class KestrelGrip
{
    public float X;
    public float Width;
    public float Length;
    public float Lift;
    public Vector3 Offset;

    public static KestrelGrip Fit( float x, float station, float bottom, float half, float length, float lift )
    {
        var fit = new KestrelGrip();
        fit.X = x;
        fit.Width = half;
        fit.Length = length;
        fit.Lift = lift;
        fit.Offset = new Vector3( x - station, 0, lift - bottom );
        return fit;
    }

    public static KestrelGrip ForGun( BaseSandboxWeapon gun )
    {
        if ( gun is RevolverWeapon ) return Fit( -2.35f, 3.15f, 4.41f, .37f, 2.6f, 1.56f );
        if ( gun is UspWeapon ) return Fit( -2.35f, 2.82f, 3.45f, .52f, 2.32f, 1.56f );
        if ( gun is Colt1911Weapon ) return Fit( -2.4f, 2.24f, 3.70f, .45f, 2.24f, 1.67f );
        if ( gun is M4a1Weapon ) return Fit( -2.1f, 7.94f, 6.19f, 1.365f, 3.1f, 1.6f );
        if ( gun is Mp5Weapon ) return Fit( -2.43f, 8.54f, 7.109f, .88f, 2.62f, 1.48f );
        if ( gun is ShotgunWeapon ) return Fit( -1.62f, 5.4f, 4.24f, 1.045f, 3.45f, 1.36f );
        if ( gun is SniperWeapon ) return Fit( -2.15f, 4.4f, 4.912f, .94f, 3.2f, 1.38f );
        if ( gun is RpgWeapon )
        {
            var tube = Fit( 1.52f, -5.25f, 4.85f, 1.85f, 1.1f, 2.02f );
            tube.Offset += new Vector3( 0, -.061f, 0 );
            return tube;
        }
        return null;
    }

    // Last clear degree before the stock world mesh reaches the yoke or foot.
    // Negative pitch raises the muzzle. The visibility cone remains independent.
    public static float Travel( BaseSandboxWeapon gun, float pitch )
    {
        if ( gun is UspWeapon || gun is Colt1911Weapon ) return Math.Clamp( pitch, -64f, 90f );
        if ( gun is RevolverWeapon ) return Math.Clamp( pitch, -55f, 90f );
        if ( gun is M4a1Weapon ) return Math.Clamp( pitch, -46f, 80f );
        if ( gun is Mp5Weapon ) return Math.Clamp( pitch, -47f, 90f );
        if ( gun is ShotgunWeapon ) return Math.Clamp( pitch, -53f, 66f );
        if ( gun is SniperWeapon ) return Math.Clamp( pitch, -59f, 71f );
        if ( gun is RpgWeapon ) return Math.Clamp( pitch, -69f, 49f );
        return pitch;
    }

    GameObject shoe;
    GameObject left;
    GameObject right;

    GameObject Piece( GameObject mount, string part, Vector3 offset, float yaw, Vector3 size )
    {
        var obj = new GameObject( mount, false, part );
        obj.NetworkMode = NetworkMode.Never;
        obj.Flags |= GameObjectFlags.NotSaved;
        obj.LocalPosition = offset;
        obj.LocalRotation = Rotation.FromYaw( yaw );
        obj.LocalScale = size;
        obj.AddComponent<ModelRenderer>().Model = Model.Load( "turret/models/" + part + ".vmdl" );
        obj.Enabled = true;
        return obj;
    }

    public void Show( GameObject mount )
    {
        var origin = new Vector3( X, 0, 0 );
        shoe = Piece( mount, "ct_shoe", origin, 0, new Vector3( Length, 4.96f, Lift ) );
        var pad = new Vector3( Length / 3.2f, 2.48f - Width, 1 );
        left = Piece( mount, "ct_jaw", new Vector3( X, Width, Lift ), 0, pad );
        right = Piece( mount, "ct_jaw", new Vector3( X, -Width, Lift ), 180, pad );
    }

    public void Clear()
    {
        if ( shoe.IsValid() ) shoe.Destroy();
        if ( left.IsValid() ) left.Destroy();
        if ( right.IsValid() ) right.Destroy();
    }
}
