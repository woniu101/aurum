#Requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.IO
param([string]$Path = "$PSScriptRoot/../.runtime-auth/Aurum-Signing-Backup.enc")
. "$PSScriptRoot/signing-common.ps1"
$Path = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
if (Test-Path -LiteralPath $Path) { throw '目标已存在，请用 -Path 选择新的文件名。' }
$data = @{}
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
    Write-Host "已导出  $Path"
} finally {
    $aes.Dispose()
    [Array]::Clear($key)
    [Array]::Clear($payload)
}
