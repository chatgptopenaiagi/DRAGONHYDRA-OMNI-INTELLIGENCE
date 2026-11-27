# Manual release acceptance on a disposable GitHub-hosted Windows machine.
param(
    [Parameter(Mandatory)][string]$Root,
    [string]$Assets,
    [switch]$Child
)
$ErrorActionPreference = 'Stop'
if ($Child) {
    try {
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
        $principal = [Security.Principal.WindowsPrincipal]::new($identity)
        if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            throw 'Expected a standard Windows account'
        }
        if ($identity.User.Value -ne (Get-Content (Join-Path $Root 'expected-sid.txt')).Trim()) {
            throw 'Unexpected test account'
        }
        $env:TEMP = (New-Item -ItemType Directory -Path (Join-Path $Root 'temporary files')).FullName
        $env:TMP = $env:TEMP
        $env:PYTHONDONTWRITEBYTECODE = '1'
        $menu = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'Microsoft/Windows/Start Menu/Programs'
        New-Item -Force -ItemType Directory -Path $menu | Out-Null
        $output = & (Join-Path $Root 'runner/python.exe') -I (Join-Path $Root 'verify_windows.py') (Join-Path $Root 'assets') (Join-Path $Root 'Windows tests été') --normal-registration 2> (Join-Path $Root 'driver-errors.txt')
        if ($LASTEXITCODE -ne 0) { throw "Acceptance exited with $LASTEXITCODE" }
        $result = ($output -join [Environment]::NewLine) | ConvertFrom-Json -AsHashtable
        if ($result.administrator_token -or !$result.normal_registration) { throw 'Unexpected registration mode' }
        $result.standard_account_created = $true
        $result.tested_at = [DateTime]::UtcNow.ToString('o')
        $result | ConvertTo-Json -Depth 7 | Set-Content (Join-Path $Root 'result.json') -Encoding utf8
    } catch {
        $_.Exception.Message | Set-Content (Join-Path $Root 'failure.txt')
        exit 1
    }
    exit 0
}
if (!$env:GITHUB_ACTIONS -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Run the manual workflow on a disposable GitHub-hosted Windows runner.'
}
$storage = New-Item -ItemType Directory -Path $Root
$Root = $storage.FullName
$assetDir = New-Item -ItemType Directory -Path (Join-Path $Root 'assets')
$assetsExpected = 'DRAGONHYDRA-OMNI.exe','DRAGONHYDRA-OMNI-Setup.exe','DRAGONHYDRA-OMNI-Windows-Portable.zip','DRAGONHYDRA-OMNI-WebServer-Portable.zip'
foreach ($asset in $assetsExpected) { Copy-Item -LiteralPath (Join-Path $Assets $asset) -Destination $assetDir }
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'verify_windows.py') -Destination $Root
$script = Join-Path $Root 'standard.ps1'
Copy-Item -LiteralPath $PSCommandPath -Destination $script
$zip = Join-Path $Root 'python.zip'
Invoke-WebRequest -TimeoutSec 90 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip' -OutFile $zip
Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $Root 'runner')
$signature = Get-AuthenticodeSignature (Join-Path $Root 'runner/python.exe')
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notlike '*Python Software Foundation*') {
    throw 'Test driver signature failed verification'
}
$name = 'DhQa' + [Guid]::NewGuid().ToString('N').Substring(0,9)
$taskName = 'DRAGONHYDRA-Acceptance-' + $name
$account = $null
$scheduled = $false
try {
    $password = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32)) + '!Qa5'
    $secure = ConvertTo-SecureString $password -AsPlainText -Force
    $account = New-LocalUser -Name $name -Password $secure -Description 'Disposable release acceptance' -AccountExpires (Get-Date).AddHours(1)
    $group = Get-LocalGroup -SID 'S-1-5-32-545'
    if (!(Get-LocalGroupMember -Group $group | Where-Object SID -eq $account.SID)) {
        Add-LocalGroupMember -Group $group -Member $account
    }
    $admins = Get-LocalGroup -SID 'S-1-5-32-544'
    if (Get-LocalGroupMember -Group $admins | Where-Object SID -eq $account.SID) {
        throw 'Temporary account belongs to Administrators'
    }
    $sid = $account.SID.Value
    $sid | Set-Content (Join-Path $Root 'expected-sid.txt')
    & icacls.exe $Root /grant ("*" + $sid + ':(OI)(CI)M') | Out-Null
    if ($LASTEXITCODE) { throw 'Could not grant the test account access to the acceptance directory' }
    $argsForChild = '-NoProfile -NonInteractive -WindowStyle Hidden -File "' + $script + '" -Root "' + $Root + '" -Child'
    $action = New-ScheduledTaskAction -Execute (Get-Command pwsh).Source -Argument $argsForChild -WorkingDirectory $Root
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 7) -AllowStartIfOnBatteries
    Register-ScheduledTask -TaskName $taskName -Action $action -User "$env:COMPUTERNAME\$name" -Password $password -RunLevel Limited -Settings $settings | Out-Null
    $scheduled = $true
    $password = $null
    $secure.Dispose()
    Start-ScheduledTask -TaskName $taskName
    $deadline = (Get-Date).AddMinutes(7)
    do {
        Start-Sleep -Seconds 3
        $state = Get-ScheduledTask -TaskName $taskName
        $info = Get-ScheduledTaskInfo -TaskName $taskName
        if ($info.LastRunTime.Year -ge 2025 -and $state.State -ne 'Running') { break }
    } while ((Get-Date) -lt $deadline)
    if (!(Test-Path -LiteralPath (Join-Path $Root 'result.json'))) {
        if (Test-Path -LiteralPath (Join-Path $Root 'failure.txt')) { Get-Content (Join-Path $Root 'failure.txt') }
        if (Test-Path -LiteralPath (Join-Path $Root 'driver-errors.txt')) { Get-Content (Join-Path $Root 'driver-errors.txt') }
        throw "Standard account did not finish the suite. Task status $($info.LastTaskResult)"
    }
    Get-Content -Raw -LiteralPath (Join-Path $Root 'result.json')
} finally {
    if ($scheduled) {
        if ((Get-ScheduledTask -TaskName $taskName).State -eq 'Running') { Stop-ScheduledTask -TaskName $taskName }
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    }
    if ($account -and (Get-LocalUser -Name $name).SID -eq $account.SID) {
        Remove-LocalUser -SID $account.SID
    }
}

