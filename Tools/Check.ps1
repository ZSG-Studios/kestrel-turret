# Offline check. No editor, game, code generators or script VM involved.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$engine=$env:FACEPUNCH_ENGINE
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
