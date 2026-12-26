// Contact sections measured across the dropped Sandbox model, in its native units.
// The low jaws seat on the exterior guard rail. Height clears the pistol grip and magazine.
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
        fit.Offset = new Vector3( x - station, 0f, lift - bottom );
        return fit;
    }

    public static KestrelGrip ForGun( BaseSandboxWeapon gun )
    {
        if ( gun is UspWeapon ) return Fit( -1.1f, 0.48f, 2.524f, 0.28f, 1.1f, 2.9f )
            .Cover( -1.05f, 1.41f, 1.3f, 0.62f ).Support( 2.8f, 3.448f, 0.517f, 1.85f, 0.6f );
        if ( gun is RevolverWeapon ) return Fit( -1.4f, -1f, 2.03f, 0.254f, 1.08f, 2.44f )
            .Cover( -1.92f, 0.03f, 1.36f, 0.45f ).Support( 3.1f, 4.413f, 0.25f, 1.75f, 0.35f );
        if ( gun is Colt1911Weapon ) return Fit( -1.2f, -0.46f, 2.559f, 0.169f, 1.15f, 2.99f )
            .Cover( -1.45f, 0.52f, 1.15f, 0.5f ).Support( 2.2f, 3.704f, 0.455f, 1.54f, 0.56f );
        if ( gun is Mp5Weapon ) return Fit( -2.75f, 0.02f, 3.981f, 0.286f, 1.35f, 4.45f )
            .Cover( -1.46f, 1.2f, 1.52f, 0.56f ).Support( 6.55f, 6.98f, 0.933f, 1.08f, 0.48f );
        if ( gun is M4a1Weapon ) return Fit( -2.5f, -0.38f, 4.33f, 0.249f, 1.11f, 4.78f )
            .Cover( -1.44f, 0.51f, 1.35f, 0.865f ).Support( 5.8f, 6.188f, 1.365f, 1.35f, 1.5f );
        if ( gun is SniperWeapon ) return Fit( -2.97f, -4.46f, 3.21f, 0.235f, 1.31f, 2.1f )
            .Cover( -5.82f, -3.42f, 1.32f, 0.43f ).Support( 1.58f, 4.832f, 0.894f, 1f, 0.58f );
        if ( gun is ShotgunWeapon ) return Fit( -3.45f, -5.29f, 3.374f, 0.25f, 1.45f, 3.72f )
            .Cover( -6.32f, -3.81f, 1.24f, 0.69f ).Support( 1.58f, 4.307f, 0.895f, 0.86f, 0.75f );
        if ( gun is RpgWeapon ) return Fit( -0.9f, 10.45f, 2.164f, 0.283f, 1.2f, 3.25f )
            .Cover( 8.55f, 11.53f, 2.37f, 0.56f ).Support( 12.61f, 5.311f, 1.129f, 0.39f, 0.39f ).OffsetTube();
        return null;
    }

    // Last clear degree before the stock world mesh reaches the yoke or foot.
    // Negative pitch raises the muzzle. The visibility cone remains independent.
    public static float Travel( BaseSandboxWeapon gun, float pitch )
    {
        if ( gun is UspWeapon ) return Math.Clamp( pitch, -90f, 90f );
        if ( gun is RevolverWeapon ) return Math.Clamp( pitch, -90f, 90f );
        if ( gun is Colt1911Weapon ) return Math.Clamp( pitch, -90f, 90f );
        if ( gun is Mp5Weapon ) return Math.Clamp( pitch, -82f, 90f );
        if ( gun is M4a1Weapon ) return Math.Clamp( pitch, -79f, 88f );
        if ( gun is SniperWeapon ) return Math.Clamp( pitch, -61f, 77f );
        if ( gun is ShotgunWeapon ) return Math.Clamp( pitch, -65f, 79f );
        if ( gun is RpgWeapon ) return Math.Clamp( pitch, -69f, 90f );
        return pitch;
    }

    float panelX, panelLength, panelHeight, panelClearance;
    float bodyX, bodyZ, bodyWidth, bodyLength, bodyHeight;
    readonly List<GameObject> pieces = new();

    KestrelGrip Cover( float rear, float front, float height, float clearance )
    {
        panelX = (front + rear) * .5f + Offset.x;
        panelLength = front - rear;
        panelHeight = height;
        panelClearance = clearance;
        return this;
    }

    KestrelGrip OffsetTube()
    {
        Offset += Vector3.Left * 1.16f;
        return this;
    }

    KestrelGrip Support( float station, float floor, float half, float length, float height )
    {
        bodyX = station + Offset.x;
        bodyZ = floor + Offset.z;
        bodyWidth = half;
        bodyLength = length;
        bodyHeight = height;
        return this;
    }
    void Piece( GameObject mount, string part, Vector3 offset, float yaw, Vector3 size )
    {
        var obj = new GameObject( mount, false, part );
        obj.NetworkMode = NetworkMode.Never;
        obj.Flags |= GameObjectFlags.NotSaved;
        obj.LocalPosition = offset;
        obj.LocalRotation = Rotation.FromYaw( yaw );
        obj.LocalScale = size;
        obj.AddComponent<ModelRenderer>().Model = Model.Load( "turret/models/" + part + ".vmdl" );
        obj.Enabled = true;
        pieces.Add( obj );
    }

    public void Show( GameObject mount )
    {
        // The actuator halves sit on the lower guard shoe. Their inner faces
        // are outside the trigger sweep, with the controls visible from either side.
        Piece( mount, "ct_shoe", new Vector3( X, 0, 0 ), 0, new Vector3( Length, 2.8f, Lift ) );
        var center = Offset.y > 0 ? -.25f : 0f;
        var cover = new Vector3( panelLength, .63f, panelHeight );
        Piece( mount, "ct_actuator", new Vector3( panelX, center + panelClearance, Lift ), 0, cover );
        Piece( mount, "ct_actuator", new Vector3( panelX, center - panelClearance, Lift ), 180, cover );

        // Independent forward saddle carries the receiver, leaving space for the magazine.
        var mid = Offset.y;
        var outer = mid > 0 ? 1.28f : MathF.Max( 1.4f, bodyWidth + .62f );
        var pad = new Vector3( bodyLength / 3.2f, outer - bodyWidth, bodyHeight / 1.6f );
        Piece( mount, "ct_shoe", new Vector3( bodyX, mid, 0 ), 0, new Vector3( bodyLength, outer * 2, bodyZ ) );
        Piece( mount, "ct_jaw", new Vector3( bodyX, mid + bodyWidth, bodyZ ), 0, pad );
        Piece( mount, "ct_jaw", new Vector3( bodyX, mid - bodyWidth, bodyZ ), 180, pad );
    }

    public void Clear()
    {
        foreach ( var part in pieces )
            if ( part.IsValid() ) part.Destroy();
        pieces.Clear();
    }
}
