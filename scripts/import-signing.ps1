#Requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.IO
param(
    [string]$Path,
    [switch]$VerifyOnly,
    [switch]$CompareLocal,
    [switch]$DeskOnly,
    [switch]$ClientsOnly,
    [string]$DeskDirectory = "$HOME/.aurum/desk"
)
. "$PSScriptRoot/signing-common.ps1"
if ($CompareLocal -and !$VerifyOnly) { throw '-CompareLocal 仅用于 -VerifyOnly。' }
if ($DeskOnly -and $ClientsOnly) { throw '不能同时指定 -DeskOnly 和 -ClientsOnly。' }
if (!$Path) {
    $Path = "$auth/Aurum-Signing-Backup-v2.enc"
    if (![File]::Exists($Path)) { $Path = "$auth/Aurum-Signing-Backup.enc" }
}
if (!$DeskOnly -and !$VerifyOnly -and (Test-Path -LiteralPath $signing)) { throw '签名目录已存在，拒绝覆盖。可用 -VerifyOnly 仅验证，或 -DeskOnly 单独恢复桌摆。' }
$file = Get-Item -LiteralPath $Path
if ($file.Length -le 51 -or $file.Length -gt 1048576) { throw '备份大小异常。' }
$raw = [File]::ReadAllBytes($file.FullName)
$format = [Text.Encoding]::ASCII.GetString($raw,0,7)
if ($format -cnotin @('AURUM01','AURUM02')) { throw '备份格式不匹配。' }
$header = [byte[]]$raw[0..6]
$key = Get-BackupKey $raw[7..22]
$aes = [AesGcm]::new($key,16)
$payload = [byte[]]::new($raw.Length-51)
try {
    $aes.Decrypt([byte[]]$raw[23..34],[byte[]]$raw[51..($raw.Length-1)],[byte[]]$raw[35..50],$payload,$header)
} catch { throw '迁移密码错误或文件损坏。' }
finally { $aes.Dispose(); [Array]::Clear($key) }
try {
    $data = [Text.Encoding]::UTF8.GetString($payload) | ConvertFrom-Json -AsHashtable
} finally { [Array]::Clear($payload) }
Test-SigningIdentity $data
$hasDesk = $format -ceq 'AURUM02'
if ($hasDesk -ne $data.ContainsKey('ota-c1.pem')) { throw '备份版本与密钥清单不一致。' }
if ($hasDesk) {
    $bytes = [Convert]::FromBase64String($data['ota-c1.pem'])
    try { Test-DeskIdentity $bytes } finally { [Array]::Clear($bytes) }
} elseif ($DeskOnly) { throw '旧备份不含桌摆 OTA 私钥。' }
else { Write-Host 'AURUM01 旧备份仅含 Windows 和 Android，桌摆密钥不受影响。' }
if ($CompareLocal) {
    foreach ($name in $names) {
        $local = [File]::ReadAllBytes("$signing/$name")
        try {
            if ([Convert]::ToBase64String($local) -cne $data[$name]) { throw "本机文件不一致 $name" }
        } finally { [Array]::Clear($local) }
    }
    if ($hasDesk) {
        $local = [File]::ReadAllBytes((Get-DeskPath $DeskDirectory))
        try {
            if ([Convert]::ToBase64String($local) -cne $data['ota-c1.pem']) { throw '本机桌摆密钥不一致。' }
        } finally { [Array]::Clear($local) }
    }
    Write-Host '备份中的密钥文件与本机逐字节一致。'
}
if ($VerifyOnly) { Write-Host '备份校验通过，未写入签名目录。'; return }
$installDesk = $hasDesk -and !$ClientsOnly
if ($installDesk) {
    $deskPath = Get-DeskPath $DeskDirectory
    $configLine = Get-DeskConfigLine $deskPath
    $parent = Split-Path $deskPath -Parent
    if (Test-Path -LiteralPath $deskPath) { throw '桌摆 OTA 私钥已存在，拒绝覆盖。' }
    if (!(Test-Path -LiteralPath (Split-Path $deskConfig) -PathType Container)) { throw '缺少项目固件 p7 目录。' }
}
[void][Directory]::CreateDirectory($auth)
$tmp = Join-Path $auth ('import-' + [guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $tmp)
$deskStage = $null
$installed = $false
$configured = $false
try {
    if ($installDesk) {
        [void][Directory]::CreateDirectory($parent)
        $deskStage = Join-Path $parent ('import-' + [guid]::NewGuid().ToString('N'))
        [void](New-Item -ItemType Directory -Path $deskStage)
        Protect-SigningDirectory $deskStage
        $bytes = [Convert]::FromBase64String($data['ota-c1.pem'])
        try { Write-NewFile "$deskStage/ota-c1.pem" $bytes } finally { [Array]::Clear($bytes) }
        [File]::Move("$deskStage/ota-c1.pem", $deskPath)
        $installed = $true
        if (![File]::Exists($deskConfig)) {
            Write-NewFile $deskConfig ([Text.Encoding]::UTF8.GetBytes($configLine + "`n"))
            $configured = $true
        }
        if ($DeskOnly) { Write-Host '已恢复桌摆 OTA 签名及本机配置。'; return }
    }
    Protect-SigningDirectory $tmp
    foreach ($name in $names) { Write-NewFile "$tmp/$name" ([Convert]::FromBase64String($data[$name])) }
    foreach ($field in @('password','tauriPassword')) {
        if (!$data.ContainsKey($field)) { continue }
        $name = if ($field -eq 'password') { 'AurumAndroid.dpapi' } else { 'AurumWindows.dpapi' }
        $protected = ConvertTo-SecureString $data[$field] -AsPlainText -Force | ConvertFrom-SecureString
        Write-NewFile "$tmp/$name" ([Text.Encoding]::ASCII.GetBytes($protected))
    }
    [Directory]::Move($tmp,$signing)
    Write-Host '已恢复正式签名。请在发布前验证 Windows 测试签名及 Android 证书。'
} catch {
    if ($configured) { [File]::Delete($deskConfig) }
    if ($installed) { [File]::Delete($deskPath) }
    throw
} finally {
    if ($deskStage -and [Directory]::Exists($deskStage)) {
        [File]::Delete("$deskStage/ota-c1.pem")
        [Directory]::Delete($deskStage)
    }
    if (Test-Path -LiteralPath $tmp) {
        foreach ($name in ($names + @('AurumAndroid.dpapi','AurumWindows.dpapi'))) {
            [File]::Delete("$tmp/$name")
        }
        [Directory]::Delete($tmp)
    }
}
