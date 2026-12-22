#Requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.IO
param(
    [string]$Path,
    [switch]$ClientsOnly,
    [string]$DeskDirectory = "$HOME/.aurum/desk"
)
. "$PSScriptRoot/signing-common.ps1"
$format = if ($ClientsOnly) { 'AURUM01' } else { 'AURUM02' }
$header = [Text.Encoding]::ASCII.GetBytes($format)
if (!$Path) {
    $Path = if ($ClientsOnly) { "$auth/Aurum-Signing-Backup.enc" } else { "$auth/Aurum-Signing-Backup-v2.enc" }
}
$Path = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
if (Test-Path -LiteralPath $Path) { throw '目标已存在，请用 -Path 选择新的文件名。' }
$data = @{}
if (!$ClientsOnly) {
    $deskPath = Get-DeskPath $DeskDirectory
    $null = Get-DeskConfigLine $deskPath
    if (![File]::Exists($deskPath)) { throw '缺少桌摆 OTA 私钥。仅备份客户端时显式使用 -ClientsOnly。' }
    $bytes = [File]::ReadAllBytes($deskPath)
    try {
        Test-DeskIdentity $bytes
        $data['ota-c1.pem'] = [Convert]::ToBase64String($bytes)
    } finally { [Array]::Clear($bytes) }
}
foreach ($name in $names) {
    $file = Get-Item -LiteralPath "$signing/$name"
    if ($file.Attributes -band [FileAttributes]::ReparsePoint) { throw '不导出链接。' }
    $data[$name] = [Convert]::ToBase64String([File]::ReadAllBytes($file.FullName))
}
$secret = Get-Content -LiteralPath "$signing/AurumAndroid.dpapi" | ConvertTo-SecureString
try { $data.password = [Net.NetworkCredential]::new('', $secret).Password } finally { $secret.Dispose() }
Test-SigningIdentity $data
$existing = $env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD
if (Test-Path -LiteralPath "$signing/AurumWindows.dpapi") {
    $localPassword = Get-Content -LiteralPath "$signing/AurumWindows.dpapi" | ConvertTo-SecureString
    try { $existing = [Net.NetworkCredential]::new('', $localPassword).Password } finally { $localPassword.Dispose() }
}
if ($existing) { $data.tauriPassword = $existing }
elseif ((Read-Host 'Windows 更新私钥是否另设了密码？有则输入 y，无则回车') -eq 'y') {
    $pw = Read-Host '输入原 Windows 更新签名密码' -AsSecureString
    try { $data.tauriPassword = [Net.NetworkCredential]::new('', $pw).Password } finally { $pw.Dispose() }
}
$salt = [RandomNumberGenerator]::GetBytes(16)
$nonce = [RandomNumberGenerator]::GetBytes(12)
$key = Get-BackupKey $salt -ConfirmPassword
$payload = [Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Compress))
$aes = [AesGcm]::new($key, 16)
try {
    $tag = [byte[]]::new(16)
    $cipher = [byte[]]::new($payload.Length)
    $aes.Encrypt($nonce, $payload, $cipher, $tag, $header)
    Write-NewFile $Path ($header + $salt + $nonce + $tag + $cipher)
    Write-Host "已导出 $format  $Path"
} finally {
    $aes.Dispose()
    [Array]::Clear($key)
    [Array]::Clear($payload)
}
