param([switch]$CleanHistory)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$releaseRoot = [IO.Path]::GetFullPath((Join-Path $root 'releases'))
if ($releaseRoot -ne (Join-Path $root 'releases')) { throw 'Unexpected release path' }
if ((Test-Path -LiteralPath $releaseRoot) -and ((Get-Item -LiteralPath $releaseRoot).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Release directory cannot be a link' }
$version = (Get-Content -LiteralPath (Join-Path $root 'package.json') -Raw | ConvertFrom-Json).version
if ($version -notmatch '^\d+\.\d+\.\d+(-[A-Za-z0-9.-]+)?$') { throw 'Invalid release version' }
$stage = Join-Path $root ('.qa/release-' + $version + '-' + [guid]::NewGuid().ToString('N'))
$portableName = "Aurum-$version-Windows-x64-Portable"
$portable = Join-Path $stage $portableName
$web = Join-Path $stage 'Web'
$service = Join-Path $stage 'Service'
foreach ($path in @($releaseRoot,$portable,(Join-Path $portable 'binaries'),$web,$service,(Join-Path $service 'service'))) { New-Item -ItemType Directory -Path $path -Force | Out-Null }
function Copy-File([string]$source,[string]$destination) {
    Copy-Item -LiteralPath (Join-Path $root $source) -Destination $destination -Force
}
Copy-File 'src-tauri/target/release/Aurum.exe' (Join-Path $portable 'Aurum.exe')
Copy-File 'src-tauri/binaries/AurumTaskbar.exe' (Join-Path $portable 'binaries/AurumTaskbar.exe')
foreach ($folder in @($portable,$web,$service)) { Copy-File 'LICENSE' (Join-Path $folder 'LICENSE.txt') }
# Promotional media is deployed from the repository to Pages, not shipped as release assets.
foreach ($item in Get-ChildItem -LiteralPath (Join-Path $root 'dist-web')) {
    if ($item.Name -eq 'showcase') { continue }
    Copy-Item -LiteralPath $item.FullName -Destination $web -Recurse -Force
}
foreach ($name in @('worker.ts','dev.mjs','worker.wrangler.toml')) { Copy-File "service/$name" (Join-Path $service 'service') }
New-Item -ItemType Directory -Path (Join-Path $service 'service/pages') -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $root '.qa/pages-api') -Destination (Join-Path $service 'pages-api') -Recurse -Force
$pagesConfig=(Get-Content -LiteralPath (Join-Path $root 'service/pages/wrangler.toml') -Raw).Replace('../../.qa/pages-api','../../pages-api')
[IO.File]::WriteAllText((Join-Path $service 'service/pages/wrangler.toml'),$pagesConfig,[Text.UTF8Encoding]::new($false))
$servicePackage = @{name='aurum-market-service';version=$version;type='module';private=$true;license='MIT';scripts=@{'service:dev'='node --experimental-strip-types service/dev.mjs';'service:deploy'='npx wrangler@4 pages deploy ../../pages-api --project-name aurum-api --branch main --cwd service/pages';'service:deploy-worker'='npx wrangler@4 deploy --config service/worker.wrangler.toml'}} | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText((Join-Path $service 'package.json'),$servicePackage,[Text.UTF8Encoding]::new($false))
$setupName = "Aurum-$version-Windows-x64-Setup.exe"
Copy-File "src-tauri/target/release/bundle/nsis/Aurum_${version}_x64-setup.exe" (Join-Path $releaseRoot $setupName)
Copy-File "src-tauri/target/release/bundle/nsis/Aurum_${version}_x64-setup.exe.sig" (Join-Path $releaseRoot "$setupName.sig")
& node (Join-Path $PSScriptRoot 'release-manifest.mjs')
if ($LASTEXITCODE -ne 0) { throw 'Update manifest failed' }
# Bundle the signed release manifest, rather than the first-publish placeholder.
New-Item -ItemType Directory -Path (Join-Path $web 'updates') -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $releaseRoot 'latest.json') -Destination (Join-Path $web 'updates/latest.json') -Force
$archives = @(
    @{Name="$portableName.zip";Paths=@($portable)},
    @{Name="Aurum-$version-Web.zip";Paths=@((Get-ChildItem -LiteralPath $web).FullName)},
    @{Name="Aurum-$version-Service.zip";Paths=@((Get-ChildItem -LiteralPath $service).FullName)}
)
foreach ($archive in $archives) {
    $target = Join-Path $releaseRoot $archive.Name
    Compress-Archive -LiteralPath $archive.Paths -DestinationPath $target -CompressionLevel Optimal -Force
    $zip = [IO.Compression.ZipFile]::OpenRead($target)
    try {
        foreach ($entry in $zip.Entries) {
            if ($entry.FullName -match '\.runtime|hosts\.yml|\.sqlite|(^|/)\.env') { throw "Private data in archive: $($entry.FullName)" }
            if (-not $entry.FullName.EndsWith('/')) { $stream=$entry.Open();try { $stream.CopyTo([IO.Stream]::Null) } finally { $stream.Dispose() } }
        }
    } finally { $zip.Dispose() }
}
$zipPath=Join-Path $releaseRoot "$portableName.zip"
if (!$env:TAURI_SIGNING_PRIVATE_KEY -and !$env:TAURI_SIGNING_PRIVATE_KEY_PATH) { throw 'Portable signing credentials missing' }
& (Join-Path $root 'node_modules/.bin/tauri.cmd') signer sign --app-version $version $zipPath | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Portable signing failed' }
$portableInfo=Get-Content -LiteralPath (Join-Path $releaseRoot 'latest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$targetInfo=$portableInfo.platforms.'windows-x86_64'
$targetInfo.url="https://github.com/woniu101/aurum/releases/download/v$version/$portableName.zip"
$targetInfo.signature=[IO.File]::ReadAllText("$zipPath.sig").Trim()
[IO.File]::WriteAllText((Join-Path $releaseRoot 'portable.json'),($portableInfo|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
$portableTarget=[IO.Path]::GetFullPath((Join-Path $releaseRoot $portableName))
if (-not $portableTarget.StartsWith($releaseRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe portable target' }
if (Test-Path -LiteralPath $portableTarget) {
    $all=@(Get-Item -LiteralPath $portableTarget)+@(Get-ChildItem -LiteralPath $portableTarget -Recurse -Force)
    if (@($all | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }).Count -gt 0) { throw 'Portable target contains links' }
    foreach ($item in $all) {
        if ($item.FullName -eq $portableTarget) { continue }
        $rel=$item.FullName.Substring($portableTarget.Length+1).Replace('\','/')
        if ($rel -notin @('Aurum.exe','binaries','binaries/AurumTaskbar.exe','LICENSE','LICENSE.txt')) { throw 'Portable directory has additional user files' }
    }
    Move-Item -LiteralPath $portableTarget -Destination (Join-Path $stage 'previous-portable')
}
Copy-Item -LiteralPath $portable -Destination $releaseRoot -Recurse -Force
$fileNames = @($setupName,"$setupName.sig",'latest.json','portable.json') + @($archives.Name)
$hashes = foreach ($name in $fileNames) {
    $stream=[IO.File]::OpenRead((Join-Path $releaseRoot $name))
    $algorithm=[Security.Cryptography.SHA256]::Create()
    try { ([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-','').ToLowerInvariant() + '  ' + $name }
    finally { $stream.Dispose(); $algorithm.Dispose() }
}
[IO.File]::WriteAllLines((Join-Path $releaseRoot 'SHA256SUMS.txt'),[string[]]$hashes,[Text.UTF8Encoding]::new($false))
if ($CleanHistory) {
    $keep = @($portableName,"$portableName.zip.sig",'SHA256SUMS.txt',"Aurum-$version-Android.apk","Aurum-$version-Android-Debug.apk",'android.json') + $fileNames
    $prefix = $releaseRoot.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    foreach ($old in Get-ChildItem -LiteralPath $releaseRoot) {
        if ($keep -contains $old.Name -or $old.Name -notmatch '^(Aurum[-_]|checksums-)') { continue }
        $absolute = [IO.Path]::GetFullPath($old.FullName)
        if (-not $absolute.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase) -or ($old.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unsafe history cleanup target' }
        $pending=[Collections.Generic.Stack[string]]::new()
        if ($old.PSIsContainer) { $pending.Push($absolute) }
        while ($pending.Count -gt 0) {
            foreach ($child in Get-ChildItem -LiteralPath $pending.Pop() -Force) {
                if ($child.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Nested link in old release; cleanup stopped' }
                if ($child.PSIsContainer) { $pending.Push($child.FullName) }
            }
        }
        Write-Output "Removing verified old release: $($old.Name)"
        Remove-Item -LiteralPath $absolute -Recurse -Force
    }
}
Write-Output "Prepared Aurum $version in $releaseRoot"
