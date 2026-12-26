/// Circuit's parts list is the only way to place a mount, so its part has to be registered before any mount
/// exists. Host only; clients receive the Circuit piece from the host.
public sealed class KestrelStartup : GameObjectSystem
{
    System.IDisposable hook;
    double next;

    public KestrelStartup( Scene scene ) : base( scene )
    {
        // An editor scene never starts, and a hook kept there goes stale when the scripts are rebuilt.
        if ( scene.IsEditor ) return;
        hook = Scene.AddHook( GameObjectSystem.Stage.StartUpdate, -100, Ensure, "Kestrel", "Circuit part" );
    }

    // Circuit may load after the turret, and a map change clears the installer, so look once a second.
    void Ensure()
    {
        if ( Scene != Game.ActiveScene || Time.NowDouble < next ) return;
        next = Time.NowDouble + 1;
        KestrelCircuitLoader.Load();
    }

    public override void Dispose()
    {
        hook?.Dispose();
        hook = null;
        base.Dispose();
    }
}
