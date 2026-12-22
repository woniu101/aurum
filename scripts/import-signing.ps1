#Requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.IO
param([string]$Path = "$PSScriptRoot/../.runtime-auth/Aurum-Signing-Backup.enc", [switch]$VerifyOnly)
. "$PSScriptRoot/signing-common.ps1"
if (!$VerifyOnly -and (Test-Path -LiteralPath $signing)) { throw '签名目录已存在，拒绝覆盖。可用 -VerifyOnly 仅验证。' }
$file = Get-Item -LiteralPath $Path
if ($file.Length -le 51 -or $file.Length -gt 1048576) { throw '备份大小异常。' }
$raw = [File]::ReadAllBytes($file.FullName)
if ([Text.Encoding]::ASCII.GetString($raw,0,7) -cne 'AURUM01') { throw '备份格式不匹配。' }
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
if ($VerifyOnly) { Write-Host '备份校验通过，未写入签名目录。'; return }
[void][Directory]::CreateDirectory($auth)
$tmp = Join-Path $auth ('import-' + [guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $tmp)
try {
    $acl = Get-Acl -LiteralPath $tmp
    $acl.SetAccessRuleProtection($true, $false)
    $acl.SetAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        [Security.Principal.WindowsIdentity]::GetCurrent().User, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow'))
    Set-Acl -LiteralPath $tmp -AclObject $acl
    foreach ($name in $names) { Write-NewFile "$tmp/$name" ([Convert]::FromBase64String($data[$name])) }
    foreach ($field in @('password','tauriPassword')) {
        if (!$data.ContainsKey($field)) { continue }
        $name = if ($field -eq 'password') { 'AurumAndroid.dpapi' } else { 'AurumWindows.dpapi' }
        $protected = ConvertTo-SecureString $data[$field] -AsPlainText -Force | ConvertFrom-SecureString
        Write-NewFile "$tmp/$name" ([Text.Encoding]::ASCII.GetBytes($protected))
    }
    [Directory]::Move($tmp,$signing)
    Write-Host '已恢复正式签名。请在发布前验证 Windows 测试签名及 Android 证书。'
} finally {
    if (Test-Path -LiteralPath $tmp) {
        foreach ($name in ($names + @('AurumAndroid.dpapi','AurumWindows.dpapi'))) {
            [File]::Delete("$tmp/$name")
        }
        [Directory]::Delete($tmp)
    }
}
