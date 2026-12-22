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
$deskConfig = Join-Path $root 'hardware/aurum-desk/firmware/p7/local.config'
$deskPin = 'ADEE8D18D5436E72935C8707028B87260DF54C732E7EBD2327D3B0B5694A8D32'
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

function Protect-SigningDirectory([string]$Directory) {
    $acl = Get-Acl -LiteralPath $Directory
    $acl.SetAccessRuleProtection($true, $false)
    $acl.SetAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        [Security.Principal.WindowsIdentity]::GetCurrent().User, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow'))
    Set-Acl -LiteralPath $Directory -AclObject $acl
}

function Test-DeskIdentity([byte[]]$Bytes) {
    $rsa = [RSA]::Create()
    try {
        $rsa.ImportFromPem([Text.Encoding]::ASCII.GetString($Bytes))
        $pin = [Convert]::ToHexString([SHA256]::HashData($rsa.ExportSubjectPublicKeyInfo()))
        if ($rsa.KeySize -ne 3072 -or $pin -cne $deskPin) { throw 'fingerprint' }
        # Require the corresponding private key, not just the public PEM.
        $probe = [RandomNumberGenerator]::GetBytes(32)
        $sig = $rsa.SignData($probe, [HashAlgorithmName]::SHA256, [RSASignaturePadding]::Pss)
        if (!$rsa.VerifyData($probe, $sig, [HashAlgorithmName]::SHA256, [RSASignaturePadding]::Pss)) { throw 'signature' }
        Write-Host "Desk OTA 公钥 SHA-256  $pin"
    } catch { throw '桌摆 OTA 私钥无效或与项目公钥指纹不符。' }
    finally { $rsa.Dispose() }
}

function Get-DeskConfigLine([string]$KeyPath) {
    if ($KeyPath -match '["\r\n]') { throw 'OTA 路径无效。' }
    $line = 'CONFIG_SECURE_BOOT_SIGNING_KEY="' + $KeyPath.Replace('\','/') + '"'
    if ((Test-Path -LiteralPath $deskConfig) -and [File]::ReadAllText($deskConfig).Trim() -ne $line) {
        throw 'p7/local.config 与指定 OTA 路径不一致，拒绝覆盖。'
    }
    return $line
}

function Get-DeskPath([string]$Directory) {
    $full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Directory)
    $keyPath = Join-Path $full 'ota-c1.pem'
    foreach ($path in @($keyPath, $deskConfig)) {
        $item = [FileInfo]::new($path)
        while ($null -ne $item) {
            if ((Test-Path -LiteralPath $item.FullName) -and
                ((Get-Item -Force -LiteralPath $item.FullName).Attributes -band [FileAttributes]::ReparsePoint)) {
                throw '桌摆签名路径不能包含链接。'
            }
            $item = if ($item -is [FileInfo]) { $item.Directory } else { $item.Parent }
        }
    }
    return $keyPath
}
