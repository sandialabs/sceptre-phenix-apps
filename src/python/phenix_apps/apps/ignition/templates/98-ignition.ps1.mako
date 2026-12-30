## phenix ignition app (gwbk restore, gateway start)
$ErrorActionPreference = 'Stop'

$staged = 'C:\restore.gwbk'
$data = 'C:\Program Files\Inductive Automation\Ignition\data'

% if context.get('paired'):
# 99-ignition-redundancy starts the gateway; once setup has begun a reboot must not stop it
$status = $null
try { . C:\phenix\ignition-redundancy.ps1; $status = Read-PhenixStatus } catch { $status = $null }
if ($status -and $status.run_id -eq '${paired.run_id}') {
    Write-Host "[ IGNITION ] Redundancy setup already began, leaving gateway as it is"
    echo "[ IGNITION ] Redundancy setup already began, leaving gateway as it is"
} else {
% endif
Write-Host "[ IGNITION ] Stopping gateway"
echo "[ IGNITION ] Stopping gateway"
# the service may still be starting at boot; give up quietly if it will not stop
$service = Get-Service -Name Ignition -ErrorAction SilentlyContinue
$deadline = (Get-Date).AddMinutes(5)
while ($service -and $service.Status -ne 'Stopped' -and (Get-Date) -lt $deadline) {
    Stop-Service -Name Ignition -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $service.Refresh()
}

% if context.get('paired'):
# redundancy setup reports a restore that is still staged
if ((Test-Path $staged) -and $service -and $service.Status -eq 'Stopped') {
% else:
if (Test-Path $staged) {
% endif
    Write-Host "[ IGNITION ] Staging restore of $staged"
    echo "[ IGNITION ] Staging restore of $staged"
    # the gateway restores a timestamped __restore file found in its data dir on start
    $stamp = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    Move-Item -Path $staged -Destination (Join-Path $data ("__restore_{0}.gwbk" -f $stamp)) -Force
}

% if context.get('paired'):
Write-Host "[ IGNITION ] Leaving gateway for redundancy setup to start"
echo "[ IGNITION ] Leaving gateway for redundancy setup to start"
}
% else:
Write-Host "[ IGNITION ] Starting gateway"
echo "[ IGNITION ] Starting gateway"
Start-Service -Name Ignition
Write-Host "[ IGNITION ] configured!"
echo "[ IGNITION ] configured!"
% endif
