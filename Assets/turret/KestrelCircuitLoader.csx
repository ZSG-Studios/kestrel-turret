/// The Circuit piece names Circuit's types, and the engine disables a whole addon when one of its scripts names a
/// type nothing supplies. So it ships as text in turret/circuit and is loaded only once Circuit is there.
/// Nothing here may name a Circuit type. KestrelStartup asks in every game scene, and each turret asks too.

public sealed class KestrelCircuitLoader
{
    // Host only. Clients receive the Circuit piece from the host.
    public static void Load()
    {
        if ( !Game.IsPlaying || !Networking.IsHost ) return;
        if ( Game.TypeLibrary.GetType( "KestrelCircuitInstallerBridge" ) is null )
        {
            // Circuit may arrive after the turret. A Circuit that did not fit is not tried again in this scene.
            if ( Game.TypeLibrary.GetType( "CircuitExtensions" ) is null ) return;
            if ( Game.Scripting.Globals.Get<Scene>( "kestrel.circuit.failed.scene", null ) == Game.ActiveScene ) return;
            if ( Add( "kestrel_circuit/KestrelCircuit.csx", "turret/circuit/KestrelCircuit.txt" ) )
                Add( "kestrel_circuit/KestrelCircuitInstaller.server.csx", "turret/circuit/KestrelCircuitInstaller.txt" );
        }
        // Makes the installer's scene object again after a map change. Nothing is stored: a script rebuild
        // gives these classes new types, and a stored one would no longer match.
        if ( Game.TypeLibrary.GetType( "KestrelCircuitInstallerBridge" ) is not null )
            Game.TypeLibrary.Create<KestrelCircuitBridge>( "KestrelCircuitInstallerBridge" )?.Attach();
    }

    // A Circuit that no longer fits leaves nothing behind, and the turret carries on without it.
    static bool Add( string name, string source )
    {
        var reason = "";
        try
        {
            // A plain loop: the load may have replaced this script, and the engine then refuses a lambda.
            foreach ( var x in Game.Scripting.LoadFile( name, FileSystem.Mounted.ReadAllText( source ) ).Diagnostics )
                if ( reason == "" && x.FilePath == name ) reason = x.ToString();
            if ( reason == "" ) return true;

            // RemoveFile is refused while a script runs. An empty file takes the part's classes and errors out too.
            Game.Scripting.LoadFile( name, "// This part did not load." );
        }
        catch ( System.Exception e )
        {
            if ( reason == "" ) reason = e.Message;
        }
        Fail( reason );
        return false;
    }

    static void Fail( string reason )
    {
        Game.Scripting.Globals.Set<Scene>( "kestrel.circuit.failed.scene", Game.ActiveScene );
        Log.Warning( $"Kestrel: Circuit support did not load. {reason}" );
    }
}

/// What the turret calls in the Circuit piece. The loader may not name its types.
public class KestrelCircuitBridge
{
    public virtual void Attach() { }
}
