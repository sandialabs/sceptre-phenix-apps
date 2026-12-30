$ErrorActionPreference = 'Stop'
try {
    . C:\phenix\ignition-redundancy.ps1
    $desired = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('${desired_b64}')) | ConvertFrom-Json
    Invoke-PhenixRedundancy -Desired $desired
} catch {
    # 98-ignition leaves the gateway stopped, so it must be started even if setup cannot run,
    # unless it is a backup that could go Active and later overwrite the master's tags
    $settings = 'C:\Program Files\Inductive Automation\Ignition\data\redundancy.xml'
    if ((Test-Path -LiteralPath $settings) -and [IO.File]::ReadAllText($settings) -match 'redundancy\.noderole["'']\s*>\s*Backup\s*<') {
        echo '[ IGNITION ] Redundancy: setup could not run, not starting the backup'
    } else {
        Start-Service -Name Ignition -ErrorAction Continue
    }
    throw
}
