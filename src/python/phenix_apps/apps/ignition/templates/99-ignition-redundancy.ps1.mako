$ErrorActionPreference = 'Stop'
try {
    . C:\phenix\ignition-redundancy.ps1
    $desired = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('${desired_b64}')) | ConvertFrom-Json
    Invoke-PhenixRedundancy -Desired $desired
} finally {
    # 98-ignition leaves the gateway stopped, so it must be started even if setup cannot run
    Start-Service -Name Ignition -ErrorAction Continue
}
