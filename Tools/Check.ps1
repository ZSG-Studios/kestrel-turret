# Offline check. No editor, game, code generators or script VM involved.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
# The master engine, as the buildkit beside this folder picks it: FACEPUNCH_ENGINE names Steam's after a Steam start.
$picker=Join-Path (Split-Path $root) 'buildkit/tools/Engine.ps1'
if(!(Test-Path -LiteralPath $picker)){throw "This check needs the buildkit folder beside $root (missing $picker). It does not guess an engine."}
. $picker
$engine=Get-MasterEngine
$code="$engine/addons/sandbox/Code"
$sent=Get-Content "$root/Assets/turret/kestrel.sent" -Raw | ConvertFrom-Json
$prefab=Get-Content "$root/Assets/$($sent.Prefab)" -Raw | ConvertFrom-Json
$ids=@{}
function Test-KestrelObject($node){
 foreach($item in @($node)+$node.Components){
  $ids.Add([guid]$item.__guid, $true)
  if ($item.Model -and !(Test-Path "$root/Assets/$($item.Model)")){ throw "Missing $($item.Model)" }
 }
 foreach($child in $node.Children){Test-KestrelObject $child}
}
Test-KestrelObject $prefab.RootObject
if($ids.Count -ne 12 -or $prefab.RootObject.Components.__type -notcontains 'KestrelTurret'){throw "Unexpected graph $($ids.Count)"}
$housing=@($prefab.RootObject.Components | Where-Object __type -eq 'Sandbox.Prop')
if ($housing.Count -ne 1 -or $housing[0].Health -ne 250 -or !$housing[0].__enabled) {throw 'Missing 250 HP damage receiver'}
"Prefab graph OK"
$refs=[System.Collections.Generic.List[Microsoft.CodeAnalysis.MetadataReference]]::new()
foreach($file in Get-ChildItem "$PSHOME/ref/*.dll"){ $refs.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile($file.FullName)) }
foreach($file in ([xml](Get-Content "$code/sandbox.csproj" -Raw)).Project.ItemGroup.Reference.Include){
 if($file){$refs.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile([IO.Path]::GetFullPath("$code/$file")))}
}
$trees=[System.Collections.Generic.List[Microsoft.CodeAnalysis.SyntaxTree]]::new()
$trees.Add([Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText('global using static Sandbox.Internal.GlobalGameNamespace;'))
foreach($file in Get-ChildItem "$code/*" -Filter *.cs -Recurse){
 $trees.Add([Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText([IO.File]::ReadAllText($file.FullName)))
}
$scripts=Get-ChildItem "$root/Assets/turret/*.csx"
foreach($file in $scripts){
 $trees.Add([Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText([IO.File]::ReadAllText($file.FullName),$null,$file.Name))
}
$build=[Microsoft.CodeAnalysis.CSharp.CSharpCompilation]::Create('KestrelCheck',$trees,$refs)
foreach($tree in $trees){
 if(!$tree.FilePath){continue}
 $problems=$build.GetSemanticModel($tree).GetDiagnostics() | Where-Object Severity -eq Error
 if ($problems){$problems | ForEach-Object ToString; throw "Invalid $($tree.FilePath)" }
 "C# source binding OK $($tree.FilePath)"
}
# Execute the exact engine-independent control methods from this version.
$logic = ($trees | Where-Object FilePath -eq KestrelTurret.csx).GetRoot().DescendantNodes() |
    Where-Object { $_ -is [Microsoft.CodeAnalysis.CSharp.Syntax.MethodDeclarationSyntax] -and $_.Identifier.Text -in @('Turn','Permit') } |
    ForEach-Object ToString
$test = Add-Type -TypeDefinition ("using System; public static class KestrelLogic {" + ($logic -join [Environment]::NewLine) + "}") -PassThru
foreach ($mask in 0..31) {
    $actual = $test::Permit(($mask -band 1) -gt 0,($mask -band 2) -gt 0,($mask -band 4) -gt 0,($mask -band 8) -gt 0,($mask -band 16) -gt 0)
    if ($actual -ne ($mask -in 3,11,19,27,31)) { throw "Safety state $mask" }
}
if($test::Turn(179,-179,1) -ne 180 -or $test::Turn(-179,179,1) -ne -180 -or $test::Turn(179,-179,4) -ne -179 -or $test::Turn(0,70,8) -ne 8){throw 'Slew or yaw wrap failed'}
"Control checks passed, 32 firing states and 4 aim steps"
foreach($name in 'usp','colt1911','revolver','mp5','m4a1','sniper','shotgun','rpg'){
    $entry=Get-ChildItem "$engine/addons/sandbox/Assets/weapons" -Recurse -Filter "$name.sent"
    $reference=(Get-Content $entry.FullName -Raw | ConvertFrom-Json).Prefab
    $parts=(Get-Content "$engine/addons/sandbox/Assets/$reference" -Raw | ConvertFrom-Json).RootObject.Components.__type
    $weapon=$parts | Where-Object {$_ -match 'Weapon$'}
    $kind=$build.GetTypeByMetadataName($weapon)
    while($kind -and $kind.Name -notin 'BaseBulletWeapon','RpgWeapon'){$kind=$kind.BaseType}
    if(!$kind -or $parts -notcontains 'Sandbox.ModelCollider' -or $parts -notcontains 'Sandbox.Rigidbody'){throw "Unsupported $name"}
}
"Eight stock firearm component graphs and class hierarchies verified"
# Execute production methods with offline doubles for time, authority and model identities.
$turret = ($trees | Where-Object FilePath -eq KestrelTurret.csx).GetRoot()
$grip = ($trees | Where-Object FilePath -eq KestrelGrip.csx).GetRoot().Members[0]
$geometry = ($grip.Members | Where-Object { $_.ToString().StartsWith('void Piece(') })
if (!$geometry) { throw 'Grip geometry boundary changed' }
$fit = $grip.ToString().Split('void Piece(')[0] + '}'
$methods = $turret.Members[0].Members | Where-Object { $_ -is [Microsoft.CodeAnalysis.CSharp.Syntax.MethodDeclarationSyntax] }
$drive = ($methods | Where-Object Identifier -Match '^Drive$').ToString()
$update = ($methods | Where-Object Identifier -Match '^OnFixedUpdate$').Body.Statements
# Extract the contiguous power/mode decision before any engine side effects.
$inputGate = @()
foreach ($stmt in $update) {
    if ($stmt.ToString().StartsWith('if ( remote && rising')) { break }
    if ($inputGate.Count -or $stmt.ToString().StartsWith('var wired =')) { $inputGate += $stmt.ToString() }
}
if ($inputGate.Count -lt 8) { throw 'Control gate boundary changed' }
$edges = @"
using System;
using System.Collections.Generic;
namespace KestrelOffline {
public class BaseSandboxWeapon {}
public class UspWeapon : BaseSandboxWeapon {}
public class RevolverWeapon : BaseSandboxWeapon {}
public class Colt1911Weapon : BaseSandboxWeapon {}
public class Mp5Weapon : BaseSandboxWeapon {}
public class M4a1Weapon : BaseSandboxWeapon {}
public class SniperWeapon : BaseSandboxWeapon {}
public class ShotgunWeapon : BaseSandboxWeapon {}
public class RpgWeapon : BaseSandboxWeapon {}
public class GameObject {}
public record struct Vector3(float x, float y, float z) {
    public static Vector3 Left => new(0,1,0);
    public static Vector3 operator +(Vector3 a, Vector3 b) => new(a.x+b.x,a.y+b.y,a.z+b.z);
    public static Vector3 operator *(Vector3 a, float k) => new(a.x*k,a.y*k,a.z*k);
}
$fit
$($turret.Members[1].ToString())
public class Checks {
    static class Time { public static double NowDouble; }
    static class Networking { public static bool IsHost; }
    bool Armed = true, Enable = true, Fire = true, reloadHeld;
    int Mode = 1, lastMode;
    float range;
    double deadline;
    KestrelDrive command;
    bool allowed;
    void Forget() { allowed = false; }
    $drive
    $($logic -join [Environment]::NewLine)
    void Evaluate() {
        allowed = false;
        $($inputGate -join [Environment]::NewLine)
        allowed = Permit(Armed,true,wired,power,trigger);
    }
    void Expect(bool expected) {
        Evaluate();
        if (allowed != expected) throw new Exception("Gate mismatch at " + Time.NowDouble);
    }
    public static void Run() {
        var t = new Checks();
        var c = new KestrelDrive { Enable=true, Fire=true, TargetRange=5000 };
        Networking.IsHost = false;
        t.Drive(c);
        if (t.command != null) throw new Exception("Client changed command");
        Networking.IsHost = true;
        t.Drive(c);
        Time.NowDouble = .35;
        t.Expect(true);
        if(t.range != 1800) throw new Exception("Range cap");
        Time.NowDouble = .350001;
        t.Expect(false);
        t.Drive(c);
        t.Expect(true);
        foreach (int mode in new[]{int.MinValue,-1,0,1,2,3,4,int.MaxValue}) {
            c.TargetingMode=mode;
            t.Expect(mode >= 0 && mode <= 3);
        }
        c.TargetingMode=0;
        c.Fire=false; t.Expect(false);
        c.Fire=true; c.Enable=false; t.Expect(false);
        Networking.IsHost=false; t.Drive(null); t.Expect(false);
        Networking.IsHost=true; t.reloadHeld=true; t.Drive(null); t.Expect(true);
        if(t.reloadHeld) throw new Exception("Disconnect retained reload");
        t.Armed=false; t.Expect(false);
        var guns = new BaseSandboxWeapon[]{new UspWeapon(),new Colt1911Weapon(),new RevolverWeapon(),new Mp5Weapon(),new M4a1Weapon(),new SniperWeapon(),new ShotgunWeapon(),new RpgWeapon()};
        int[] min={-90,-90,-90,-82,-79,-61,-65,-69}, max={90,90,90,90,88,77,79,90};
        if (KestrelGrip.ForGun(null)!=null || KestrelGrip.ForGun(new BaseSandboxWeapon())!=null) throw new Exception("Unsupported profile");
        for(int i=0;i<guns.Length;i++) {
            var g=KestrelGrip.ForGun(guns[i]);
            if(g==null || !(g.Width>0 && g.Length>0 && g.Lift>0) || !float.IsFinite(g.Offset.x+g.Offset.y+g.Offset.z)) throw new Exception("Invalid fit " + i);
            for(int quarter=-720;quarter<=720;quarter++) {
                float a=quarter/4f;
                if(KestrelGrip.Travel(guns[i],a)!=Math.Clamp(a,min[i],max[i])) throw new Exception("Travel " + i + " " + a);
            }
        }
        for(int a=-180;a<=180;a+=5) for(int b=-180;b<=180;b+=5) foreach(float step in new[]{0f,.5f,5f,180f}) {
            float v=Turn(a,b,step);
            float d=Math.Abs((float)Math.IEEERemainder(b-a,360));
            if(!(v>=-180 && v<=180) || Math.Abs(Math.IEEERemainder(v-a,360))!=Math.Min(d,step) ||
               Math.Abs(Math.IEEERemainder(b-v,360))!=Math.Max(0,d-step)) throw new Exception("Turn " + a + " " + b);
        }
    }
}
}
"@
Add-Type -TypeDefinition $edges
[KestrelOffline.Checks]::Run()
"Offline host gate, timeout, mode, 11,528 pitch and 21,316 yaw cases passed"
