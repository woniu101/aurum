#Requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.Security.Cryptography.X509Certificates
$ErrorActionPreference = 'Stop'
$base = Join-Path $env:TEMP ('Aurum-test-' + [guid]::NewGuid().ToString('N'))
$store = "$base/.runtime-auth/signing"
$env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = 'fixture'
$fixturePhrase = [guid]::NewGuid().ToString()
function Read-Host { ConvertTo-SecureString $fixturePhrase -AsPlainText -Force }
function Assert-Rejected([scriptblock]$operation, $pattern) {
    try { & $operation } catch { if ($_.Exception.Message -match $pattern) { return }; throw }
    throw 'Unexpected success'
}
try {
    [void](New-Item -ItemType Directory -Path "$base/scripts",$store,"$base/src-tauri")
    Copy-Item "$PSScriptRoot/../scripts/*signing*.ps1" "$base/scripts"
    '{"plugins":{"updater":{"pubkey":"test"}}}' | Set-Content "$base/src-tauri/tauri.conf.json"
    'test' | Set-Content "$store/aurum.key.pub"
    'fixture' | Set-Content "$store/aurum.key"
    $rsa = [RSA]::Create(2048)
    $req = [CertificateRequest]::new('CN=test',$rsa,[HashAlgorithmName]::SHA256,[RSASignaturePadding]::Pkcs1)
    $cert = $req.CreateSelfSigned([DateTimeOffset]::Now.AddMinutes(-1),[DateTimeOffset]::Now.AddDays(1))
    $pw = [guid]::NewGuid().ToString()
    [IO.File]::WriteAllBytes("$store/AurumAndroid.p12",$cert.Export([X509ContentType]::Pfx,$pw))
    ConvertTo-SecureString $pw -AsPlainText -Force | ConvertFrom-SecureString | Set-Content "$store/AurumAndroid.dpapi"
    $export = "$base/scripts/export-signing.ps1"
    $import = "$base/scripts/import-signing.ps1"
    $desk = "$base/desk"
    $config = "$base/hardware/aurum-desk/firmware/p7/local.config"
    [void](New-Item -ItemType Directory -Path $desk,(Split-Path $config))
    & $export -ClientsOnly
    Assert-Rejected { & $export -ClientsOnly } '已存在'
    Assert-Rejected { & $import -DeskOnly -DeskDirectory $desk } '不含桌摆'
    Assert-Rejected { & $import } '拒绝覆盖'
    & $import -VerifyOnly
    Rename-Item -LiteralPath $store -NewName original
    $correct = $fixturePhrase
    $fixturePhrase = 'incorrect-passphrase'
    Assert-Rejected { & $import } '密码错误'
    $fixturePhrase = $correct
    $bytes = [IO.File]::ReadAllBytes("$base/.runtime-auth/Aurum-Signing-Backup.enc")
    $bytes[60] = $bytes[60] -bxor 1
    [IO.File]::WriteAllBytes("$base/bad.enc",$bytes)
    Assert-Rejected { & $import "$base/bad.enc" } '文件损坏'
    & $import
    foreach ($name in 'aurum.key','aurum.key.pub','AurumAndroid.p12') {
        if ((Get-FileHash "$store/$name").Hash -ne (Get-FileHash "$base/.runtime-auth/original/$name").Hash) { throw 'File mismatch' }
    }
    foreach ($name in 'AurumAndroid','AurumWindows') {
        $expected = if ($name -eq 'AurumAndroid') { $pw } else { 'fixture' }
        $result = Get-Content "$store/$name.dpapi" | ConvertTo-SecureString
        if ([Net.NetworkCredential]::new('', $result).Password -cne $expected) { throw 'DPAPI mismatch' }
    }
    Assert-Rejected { & $export -DeskDirectory $desk } '缺少桌摆'
    $ota = [RSA]::Create(3072)
    $pin = [Convert]::ToHexString([SHA256]::HashData($ota.ExportSubjectPublicKeyInfo()))
    $common = "$base/scripts/signing-common.ps1"
    $src = [IO.File]::ReadAllText($common)
    [IO.File]::WriteAllText($common, ($src -replace "'[A-F0-9]{64}'","'$pin'"))
    $pem = "$desk/ota-c1.pem"
    [IO.File]::WriteAllText($pem,$ota.ExportSubjectPublicKeyInfoPem())
    Assert-Rejected { & $export -DeskDirectory $desk } '私钥无效'
    [IO.File]::WriteAllText($pem,$ota.ExportPkcs8PrivateKeyPem())
    $hash = (Get-FileHash $pem).Hash
    & $export -DeskDirectory $desk
    $v2 = "$base/.runtime-auth/Aurum-Signing-Backup-v2.enc"
    & $import -VerifyOnly -CompareLocal -DeskDirectory $desk
    if (Test-Path $config) { throw 'VerifyOnly wrote config' }
    Assert-Rejected { & $import -DeskOnly -DeskDirectory $desk } '拒绝覆盖'
    [IO.File]::Delete($pem)
    & $import -DeskOnly -DeskDirectory $desk
    if ((Get-FileHash $pem).Hash -ne $hash -or (Get-Content $config -Raw).Trim() -ne ('CONFIG_SECURE_BOOT_SIGNING_KEY="'+$pem.Replace('\','/')+'"')) { throw 'Desk only mismatch' }
    $bytes = [IO.File]::ReadAllBytes($v2)
    $bytes[6] = 49
    [IO.File]::WriteAllBytes("$base/bad.enc",$bytes)
    Assert-Rejected { & $import "$base/bad.enc" -VerifyOnly } '文件损坏'
    Rename-Item -LiteralPath $store -NewName restoredV1
    & $import -ClientsOnly
    Rename-Item -LiteralPath $store -NewName clients
    [IO.File]::Delete($pem)
    [IO.File]::WriteAllText($config,'conflict')
    Assert-Rejected { & $import -DeskDirectory $desk } '拒绝覆盖'
    if ((Test-Path $store) -or (Test-Path $pem)) { throw 'Partial import' }
    [IO.File]::Delete($config)
    & $import -DeskDirectory $desk
    if ((Get-FileHash $pem).Hash -ne $hash -or !(Test-Path "$store/AurumAndroid.dpapi")) { throw 'Combined restore mismatch' }
    $ota.Dispose()
    Write-Host 'PASS'
} finally {
    if ((Split-Path $base -Parent) -eq $env:TEMP -and (Split-Path $base -Leaf) -match '^Aurum-test-[0-9a-f-]{36}$') {
        Remove-Item -LiteralPath $base -Recurse -Force
    }
}
