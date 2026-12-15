param([switch]$InitializeKey)
$ErrorActionPreference='Stop'
$root = Split-Path -Parent $PSScriptRoot
$version=(Get-Content -LiteralPath "$root/package.json" -Raw | ConvertFrom-Json).version
if ($version -notmatch '^\d+\.\d+\.\d+$') { throw 'Stable version required' }
$dir = Join-Path $root '.runtime-auth/signing'
$key = Join-Path $dir 'AurumAndroid.p12'
$secret = Join-Path $dir 'AurumAndroid.dpapi'
if ($InitializeKey) {
    if (Test-Path -LiteralPath $key) { throw 'Existing key, run without -InitializeKey' }
    if (Test-Path -LiteralPath $secret) { throw 'Existing protected password' }
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    $bytes=New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $env:AURUM_STORE_PASSWORD=[Convert]::ToBase64String($bytes)
    ConvertTo-SecureString $env:AURUM_STORE_PASSWORD -AsPlainText -Force | ConvertFrom-SecureString | Set-Content -LiteralPath $secret
    & "$env:JAVA_HOME/bin/keytool.exe" -genkeypair -keystore $key -alias aurum -storetype PKCS12 -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Aurum' -storepass:env AURUM_STORE_PASSWORD -keypass:env AURUM_STORE_PASSWORD
    if ($LASTEXITCODE) { throw 'Could not create signing key' }
}
if (!$env:AURUM_KEYSTORE) {
    $env:AURUM_KEYSTORE=$key
    $pw = Get-Content -LiteralPath $secret | ConvertTo-SecureString
    $env:AURUM_STORE_PASSWORD = [Net.NetworkCredential]::new('aurum',$pw).Password
}
if (!$env:AURUM_STORE_PASSWORD -or !(Test-Path -LiteralPath $env:AURUM_KEYSTORE -PathType Leaf)) { throw 'Missing Android release credentials' }
Push-Location "$root/android"
try {
    & .\gradlew.bat :app:assembleRelease --no-configuration-cache
    if ($LASTEXITCODE) { throw 'Android release failed' }
} finally {
    Pop-Location
    $env:AURUM_STORE_PASSWORD=$null
    $env:AURUM_KEYSTORE=$null
}
$source = "$root/android/app/build/outputs/apk/release"
$metadata = Get-Content -LiteralPath "$source/output-metadata.json" -Raw | ConvertFrom-Json
$item = $metadata.elements[0]
if ($metadata.applicationId -ne 'io.github.woniu101.aurum' -or $item.versionName -ne $version -or $item.outputFile -ne 'app-release.apk') { throw 'Unexpected output metadata' }
$tools = Get-ChildItem -LiteralPath "$env:ANDROID_HOME/build-tools" -Directory | Where-Object { $_.Name -match '^\d+\.\d+\.\d+$' } | Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1
& "$($tools.FullName)/apksigner.bat" verify --verbose --print-certs "$source/app-release.apk"
if ($LASTEXITCODE) { throw 'APK signature verification failed' }
$out = Join-Path $root 'releases'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$name="Aurum-$version-Android.apk"
Copy-Item -LiteralPath "$source/app-release.apk" -Destination "$out/$name" -Force
$info = [ordered]@{
    version=$version; versionCode=$item.versionCode; minSdk=$metadata.minSdkVersionForDexing
    url="https://github.com/woniu101/aurum/releases/download/v$version/$name"
    size=(Get-Item -LiteralPath "$out/$name").Length
    sha256=(Get-FileHash -LiteralPath "$out/$name" -Algorithm SHA256).Hash.ToLowerInvariant()
    notes=[IO.File]::ReadAllText("$root/docs/release-notes.md").Trim()
}
if (!$info.minSdk) { throw 'Missing minSdk' }
[IO.File]::WriteAllText("$out/android.json",($info | ConvertTo-Json),[Text.UTF8Encoding]::new($false))
