#Requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.Security.Cryptography.X509Certificates
using namespace System.IO
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (!$IsWindows) { throw '请在 Windows PowerShell 7.4+ 运行。' }
$root = Split-Path $PSScriptRoot -Parent
$auth = Join-Path $root '.runtime-auth'
$signing = Join-Path $auth 'signing'
$header = [Text.Encoding]::ASCII.GetBytes("AURUM01")
$names = @('aurum.key','aurum.key.pub','AurumAndroid.p12')
foreach ($dir in @($auth,$signing)) {
    if ((Test-Path -LiteralPath $dir) -and ((Get-Item -Force -LiteralPath $dir).Attributes -band [FileAttributes]::ReparsePoint)) {
        throw '签名目录不能是链接。'
    }
}

function Get-BackupKey([byte[]]$Salt, [switch]$ConfirmPassword) {
    $pass = Read-Host '输入独立迁移密码（至少 16 个字符）' -AsSecureString
    try {
        if ($pass.Length -lt 16) { throw '迁移密码太短。' }
        $plain = [Net.NetworkCredential]::new('', $pass).Password
        if ($ConfirmPassword) {
            $repeat = Read-Host '再次输入迁移密码' -AsSecureString
            try {
                if (!$plain.Equals([Net.NetworkCredential]::new('', $repeat).Password)) { throw '两次输入不同。' }
            } finally { $repeat.Dispose() }
        }
        return ,([Rfc2898DeriveBytes]::Pbkdf2($plain, $Salt, 600000, [HashAlgorithmName]::SHA256, 32))
    } finally { $pass.Dispose() }
}

function Test-SigningIdentity($Data) {
    $expected = (Get-Content -Raw -LiteralPath "$root/src-tauri/tauri.conf.json" | ConvertFrom-Json).plugins.updater.pubkey
    $public = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($Data.'aurum.key.pub')).Trim()
    if (!$public.Equals($expected.Trim())) { throw 'Windows 更新公钥与当前项目不一致。' }
    if ([Convert]::FromBase64String($Data.'aurum.key').Length -eq 0) { throw 'Windows 私钥缺失。' }
    $bytes = [Convert]::FromBase64String($Data.'AurumAndroid.p12')
    try {
        $cert = [X509Certificate2]::new($bytes, [string]$Data.password, [X509KeyStorageFlags]::EphemeralKeySet)
        try {
            if (!$cert.HasPrivateKey) { throw 'Android 私钥缺失。' }
            Write-Host "Android 证书 SHA-256  $($cert.GetCertHashString([HashAlgorithmName]::SHA256))"
        } finally { $cert.Dispose() }
    } finally { [Array]::Clear($bytes) }
}

function Write-NewFile([string]$Path, [byte[]]$Bytes) {
    $stream = [File]::Open($Path, [FileMode]::CreateNew, [FileAccess]::Write, [FileShare]::None)
    try { $stream.Write($Bytes) } finally { $stream.Dispose() }
}
