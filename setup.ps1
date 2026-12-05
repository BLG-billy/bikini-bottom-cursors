param(
    [ValidateSet('Install', 'Restore')]
    [string]$Action = 'Install'
)

$ErrorActionPreference = 'Stop'
$schemeName = 'Bikini Bottom Residents - Motion'
$registryPath = 'Control Panel\Cursors'
$installFolder = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Cursors\BikiniBottomResidentsMotion'
$backupPath = Join-Path $installFolder 'previous-settings.clixml'
$files = [ordered]@{}
foreach ($line in (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'roles.txt'))) {
    $role, $file = $line -split '\|', 2
    if ($role -notmatch '^[A-Za-z]+$' -or $file -notmatch ('^' + $role + '\.(cur|ani)$')) {
        throw "Invalid cursor mapping: $line"
    }
    $files.Add($role, $file)
}
$roles = @($files.Keys)
if ($roles.Count -ne 17) { throw 'The theme needs 17 pointer roles.' }
$trackedNames = @('', 'Scheme Source') + $roles

function Read-RegistryValues($Key, $Names) {
    $presentNames = $Key.GetValueNames()
    foreach ($name in $Names) {
        $present = $presentNames -contains $name
        $value = $null
        $kind = $null
        if ($present) {
            $value = $Key.GetValue($name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            $kind = $Key.GetValueKind($name).ToString()
        }
        [pscustomobject]@{ Name = $name; Present = $present; Value = $value; Kind = $kind }
    }
}

function Write-RegistryValues($Key, $Values) {
    foreach ($entry in $Values) {
        if ($entry.Present) {
            $Key.SetValue($entry.Name, $entry.Value, [Microsoft.Win32.RegistryValueKind]$entry.Kind)
        } else {
            $Key.DeleteValue($entry.Name, $false)
        }
    }
}

function Update-Cursors {
    if (-not [BikiniBottom.CursorApi]::Refresh(0x57, 0, [IntPtr]::Zero, 2)) {
        throw 'Windows could not refresh the mouse pointers.'
    }
}

Add-Type @"
using System;
using System.Runtime.InteropServices;
namespace BikiniBottom {
    public static class CursorApi {
        [DllImport("user32.dll", EntryPoint = "SystemParametersInfoW", SetLastError = true)]
        public static extern bool Refresh(uint action, uint parameter, IntPtr data, uint flags);
    }
}
"@

$userSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$mutex = New-Object Threading.Mutex($false, "Local\BikiniBottomCursors-$userSid")
$owned = $false
$cursorKey = $null
$schemes = $null
try {
    try { $owned = $mutex.WaitOne(5000) } catch [Threading.AbandonedMutexException] { $owned = $true }
    if (-not $owned) { throw 'Another cursor setup is already running.' }

    if ($Action -eq 'Restore' -and -not (Test-Path -LiteralPath $backupPath -PathType Leaf)) {
        Write-Host 'No previous settings were saved by this theme.'
        return
    }

    $cursorKey = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($registryPath)
    $schemes = $cursorKey.CreateSubKey('Schemes')
    $before = [pscustomobject]@{
        Values = @(Read-RegistryValues $cursorKey $trackedNames)
        Scheme = @(Read-RegistryValues $schemes @($schemeName))
    }

    if ($Action -eq 'Install') {
        $sourcePaths = @(foreach ($role in $roles) {
            $source = Join-Path $PSScriptRoot ("cursors\" + $files[$role])
            if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Missing cursor file: $($files[$role])" }
            $source
        })
        New-Item -ItemType Directory -Force -Path $installFolder | Out-Null
        Copy-Item -LiteralPath $sourcePaths -Destination $installFolder -Force
        $paths = @(foreach ($role in $roles) { Join-Path $installFolder $files[$role] })
        if (-not (Test-Path -LiteralPath $backupPath -PathType Leaf)) {
            $temporaryBackup = "$backupPath.tmp"
            $before | Export-Clixml -LiteralPath $temporaryBackup
            Move-Item -LiteralPath $temporaryBackup -Destination $backupPath
        }
        try {
            for ($index = 0; $index -lt $roles.Count; $index++) {
                $cursorKey.SetValue($roles[$index], $paths[$index], [Microsoft.Win32.RegistryValueKind]::String)
            }
            $schemes.SetValue($schemeName, ($paths -join ','), [Microsoft.Win32.RegistryValueKind]::String)
            $cursorKey.SetValue('', $schemeName, [Microsoft.Win32.RegistryValueKind]::String)
            $cursorKey.SetValue('Scheme Source', 1, [Microsoft.Win32.RegistryValueKind]::DWord)
            Update-Cursors
        } catch {
            Write-RegistryValues $cursorKey $before.Values
            Write-RegistryValues $schemes $before.Scheme
            Update-Cursors
            throw
        }
        Write-Host 'Bikini Bottom Residents cursor scheme installed.'
    } else {
        $previous = Import-Clixml -LiteralPath $backupPath
        try {
            Write-RegistryValues $cursorKey $previous.Values
            Write-RegistryValues $schemes $previous.Scheme
            Update-Cursors
        } catch {
            Write-RegistryValues $cursorKey $before.Values
            Write-RegistryValues $schemes $before.Scheme
            Update-Cursors
            throw
        }
        Remove-Item -LiteralPath $backupPath
        Write-Host 'Previous mouse pointer settings restored.'
    }
} finally {
    if ($null -ne $schemes) { $schemes.Close() }
    if ($null -ne $cursorKey) { $cursorKey.Close() }
    if ($owned) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
