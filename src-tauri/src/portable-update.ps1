# Input arrives only after the Tauri updater has verified the signature.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.IO.Compression
$root = [IO.Directory]::GetCurrentDirectory()
$parent = [Diagnostics.Process]::GetProcessById([int]$env:AURUM_PARENT_PID)
$version = $env:AURUM_TARGET
if ($version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid version' }
function Assert-LocalFile([string]$path) {
    if ([IO.File]::GetAttributes($path) -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked path' }
}
Assert-LocalFile $root
Assert-LocalFile (Join-Path $root 'binaries')
$exe = Join-Path $root 'Aurum.exe'
if ($parent.MainModule.FileName -ne $exe -or [IO.File]::Exists((Join-Path $root '.aurum-installed'))) { throw 'Unexpected installation' }
$names = @('binaries\AurumTaskbar.exe','LICENSE.txt','Aurum.exe')
$prefix = "Aurum-$version-Windows-x64-Portable/"
$stream = [IO.MemoryStream]::new()
[Console]::OpenStandardInput().CopyTo($stream)
$stream.Position=0
$zip = [IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read)
$stage = Join-Path $root ('.aurum-update-'+[Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($stage)
$done = @()
$started = $false
try {
    foreach ($name in $names) {
        $target = Join-Path $root $name
        $leaf = [IO.Path]::GetFileName($name)
        if ([IO.File]::Exists($target)) { Assert-LocalFile $target }
        elseif ($name -ne 'LICENSE.txt') { throw 'Missing executable' }
        $key = $prefix+$name.Replace('\','/')
        $items = @($zip.Entries | Where-Object { $_.FullName.Replace('\','/') -ceq $key })
        if ($items.Count -ne 1 -or ($items[0].Length -le 0 -or $items[0].Length -gt 134217728)) { throw 'Invalid archive' }
        $output = [IO.File]::Open((Join-Path $stage $leaf), 'CreateNew', 'Write', 'None')
        try { $inputFile=$items[0].Open(); try { $inputFile.CopyTo($output) } finally { $inputFile.Dispose() } }
        finally { $output.Dispose() }
    }
    $zip.Dispose()
    [Console]::WriteLine('READY')
    if (!$parent.WaitForExit(30000)) { throw 'Exit timeout' }
    $started = $true
    foreach ($name in $names) {
        $target = Join-Path $root $name
        $leaf = [IO.Path]::GetFileName($name)
        $source = Join-Path $stage $leaf
        $backup = Join-Path $stage ($leaf+'.old')
        if ([IO.File]::Exists($target)) { [IO.File]::Replace($source,$target,$backup) }
        else { [IO.File]::Move($source,$target) }
        $done += $name
    }
    $child = [Diagnostics.Process]::Start($exe)
    if ($child.WaitForExit(4000)) { throw 'Startup failed' }
} catch {
    if (!$started) { throw }
    [array]::Reverse($done)
    foreach ($name in $done) {
        $target = Join-Path $root $name
        $backup = Join-Path $stage ([IO.Path]::GetFileName($name)+'.old')
        if ([IO.File]::Exists($backup)) { [IO.File]::Replace($backup,$target,$backup+'.failed') }
        else { [IO.File]::Move($target,$backup+'.failed') }
    }
    [IO.File]::WriteAllText((Join-Path $stage 'rollback.txt'),'Aurum update failed. Previous binaries restored.')
    [void][Diagnostics.Process]::Start($exe)
    return
}
foreach ($name in $names) {
    [IO.File]::Delete((Join-Path $stage ([IO.Path]::GetFileName($name)+'.old')))
}
[IO.Directory]::Delete($stage)
