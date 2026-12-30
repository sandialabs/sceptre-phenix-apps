function Write-PhenixJson($Path, $Value) {
    $temporary = $Path + '.tmp'
    [IO.File]::WriteAllText($temporary, ($Value | ConvertTo-Json -Depth 10 -Compress), (New-Object Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $temporary -Destination $Path -Force
}

# phenix-startup.log only keeps what startup scripts write to the output stream.
function Write-PhenixLog($Message) { Write-Output ('[ IGNITION ] Redundancy: ' + $Message) }

# phenix-startup.log is rewritten at every boot, so what must outlast a reboot is kept
# beside phenix's own startup status.
function Open-PhenixRegistry { return [Microsoft.Win32.RegistryKey]::OpenBaseKey('LocalMachine', 'Registry64') }

function Get-PhenixStatusText {
    $key = (Open-PhenixRegistry).OpenSubKey('SOFTWARE\phenix')
    if (-not $key) { return }
    try { return $key.GetValue('ignition-redundancy') } finally { $key.Dispose() }
}

function Set-PhenixStatusText($Text) {
    $key = (Open-PhenixRegistry).CreateSubKey('SOFTWARE\phenix')
    try {
        $key.SetValue('ignition-redundancy', $Text)
        # Windows may otherwise hold the change in memory and lose it when the VM is reset.
        $key.Flush()
    } finally { $key.Dispose() }
}

function Write-PhenixStatus($Value) { Set-PhenixStatusText ($Value | ConvertTo-Json -Compress) }

function Read-PhenixStatus {
    try { return Get-PhenixStatusText | ConvertFrom-Json } catch { return }
}

function Save-PhenixProgress($Result, $Step, $Waiting) {
    if ($Result.step -eq $Step -and $Result.waiting -eq $Waiting) { return }
    if ($Result.waiting -ne $Waiting) { Write-PhenixLog ('waiting at {0}: {1}' -f $Step, $Waiting) }
    $Result.step = $Step
    $Result.waiting = $Waiting
    Write-PhenixStatus $Result
}

# Setup retries every other exception until its deadline.
function New-PhenixPermanentError($Message) { return [NotSupportedException]::new($Message) }

function Get-PhenixRemaining($Deadline) {
    $remaining = ($Deadline - [DateTime]::UtcNow).TotalSeconds
    if ($remaining -le 0) { throw [TimeoutException]::new('Redundancy setup deadline elapsed') }
    return [Math]::Max(1, [int][Math]::Ceiling($remaining))
}

function Get-PhenixGatewayInfo($Address, $Desired, $Deadline) {
    $hostAddress = $Address
    if ($Address.Contains(':')) { $hostAddress = '[' + $Address + ']' }
    $timeout = [Math]::Min($Desired.request_timeout, (Get-PhenixRemaining $Deadline))
    $response = Invoke-WebRequest -UseBasicParsing -Uri ("http://{0}:{1}/system/gwinfo" -f $hostAddress, $Desired.web_port) -TimeoutSec $timeout
    $content = $response.Content
    if ($content -is [byte[]]) { $content = [Text.Encoding]::UTF8.GetString($content) }
    $info = @{}
    foreach ($entry in $content.Split(';')) {
        $parts = $entry.Split([char[]]@('='), 2)
        if ($parts.Count -eq 2) {
            if ($info.ContainsKey($parts[0])) { throw 'Ambiguous native gateway-info response' }
            $info[$parts[0]] = $parts[1]
        }
    }
    if (-not $info.ContainsKey('ContextStatus')) { throw 'Invalid native gateway-info response' }
    if ($info.ContextStatus -eq 'RUNNING' -and $info.Version -notmatch '^8\.3\.') {
        throw (New-PhenixPermanentError 'Ignition redundancy requires Ignition 8.3')
    }
    return $info
}

function Stop-PhenixIgnition($Deadline) {
    $service = Get-Service -Name Ignition
    if ($service.Status -ne 'Stopped') {
        $service.Stop()
        $service.WaitForStatus('Stopped', [TimeSpan]::FromSeconds((Get-PhenixRemaining $Deadline)))
        $service.Refresh()
    }
    if ($service.Status -ne 'Stopped') { throw 'Ignition service did not stop; files were not changed' }
}

function Assert-PhenixIgnitionStopped {
    if ((Get-Service -Name Ignition).Status -ne 'Stopped') {
        throw 'Ignition must be stopped before changing identity or approvals'
    }
}

function Set-PhenixProperty($Xml, $Name, $Value) {
    $entry = @($Xml.properties.entry | Where-Object { $_ -and $_.GetAttribute('key') -eq $Name })
    if ($entry.Count -gt 1) { throw 'Duplicate native redundancy property' }
    if ($entry.Count -eq 0) {
        $item = $Xml.CreateElement('entry')
        $item.SetAttribute('key', $Name)
        $Xml.DocumentElement.AppendChild($item) | Out-Null
    } else { $item = $entry[0] }
    $item.InnerText = [string]$Value
}

function Get-PhenixRedundancyXml($Data) {
    $path = Join-Path $Data 'redundancy.xml'
    $xml = New-Object Xml.XmlDocument
    $xml.XmlResolver = $null
    if (Test-Path -LiteralPath $path) {
        $xml.Load($path)
    } else {
        $xml.LoadXml('<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE properties SYSTEM "http://java.sun.com/dtd/properties.dtd"><properties/>')
    }
    if ($xml.DocumentElement.Name -ne 'properties') { throw 'Invalid native redundancy.xml' }
    $doctype = $xml.DocumentType
    $propertiesDtd = 'http://java.sun.com/dtd/properties.dtd'
    if ($doctype -and ($doctype.Name -ne 'properties' -or $doctype.SystemId -ne $propertiesDtd -or $doctype.PublicId -or $doctype.InternalSubset)) {
        throw (New-PhenixPermanentError 'Invalid native redundancy.xml DOCTYPE')
    }
    # Java properties reject an empty internal DTD subset; PowerShell $null becomes an empty string here.
    $nativeDoctype = $xml.CreateDocumentType('properties', [NullString]::Value, $propertiesDtd, [NullString]::Value)
    if ($doctype) {
        $xml.ReplaceChild($nativeDoctype, $doctype) | Out-Null
    } else {
        $xml.InsertBefore($nativeDoctype, $xml.DocumentElement) | Out-Null
    }
    return $xml
}

function Save-PhenixRedundancyXml($Data, $Xml) {
    Assert-PhenixIgnitionStopped
    $path = Join-Path $Data 'redundancy.xml'
    $temporary = $path + '.tmp'
    $Xml.Save($temporary)
    Move-Item -LiteralPath $temporary -Destination $path -Force
}

function Get-PhenixJoinWait($Data) {
    $xml = Get-PhenixRedundancyXml $Data
    $entry = @($xml.properties.entry | Where-Object { $_ -and $_.GetAttribute('key') -eq 'redundancy.joinwaittime' })
    $value = 0
    if ($entry.Count -eq 1 -and [int]::TryParse($entry[0].InnerText, [ref]$value) -and $value -gt 0) { return $value }
    return 30000
}

function Get-PhenixRole($Data) {
    $xml = Get-PhenixRedundancyXml $Data
    return [string]($xml.properties.entry | Where-Object { $_ -and $_.GetAttribute('key') -eq 'redundancy.noderole' } | ForEach-Object { $_.InnerText })
}

function Get-PhenixGatewayNetwork($Data) {
    $path = Join-Path $Data 'config\resources\core\ignition\gateway-network-settings\config.json'
    $gan = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    if ($gan.securityPolicy -ne 'ApprovedOnly') {
        throw (New-PhenixPermanentError 'Gateway Network securityPolicy must be ApprovedOnly; policy was not changed')
    }
    return [pscustomobject]@{path=$path; config=$gan}
}

function Set-PhenixRedundancySettings($Data, $Desired, $JoinWait) {
    Assert-PhenixIgnitionStopped
    $xml = Get-PhenixRedundancyXml $Data
    $network = Get-PhenixGatewayNetwork $Data
    Set-PhenixProperty $xml 'redundancy.noderole' $Desired.role
    Set-PhenixProperty $xml 'redundancy.gan.host' ''
    Set-PhenixProperty $xml 'redundancy.standbyactivitylevel' 'Cold'
    Set-PhenixProperty $xml 'redundancy.autodetectlocalinterface' 'false'
    Set-PhenixProperty $xml 'redundancy.bindinterface' $Desired.local_ip
    Set-PhenixProperty $xml 'redundancy.gan.port' $Desired.port
    Set-PhenixProperty $xml 'redundancy.gan.enableSsl' 'true'
    Set-PhenixProperty $xml 'redundancy.joinwaittime' $JoinWait
    if ($Desired.role -eq 'Backup') {
        Set-PhenixProperty $xml 'redundancy.gan.host' $Desired.peer_ip
    }
    foreach ($field in @('requireSSL', 'requireTwoWayAuth', 'allowIncoming')) {
        $network.config | Add-Member -NotePropertyName $field -NotePropertyValue $true -Force
    }
    Write-PhenixJson $network.path $network.config
    Save-PhenixRedundancyXml $Data $xml
}

function Set-PhenixStandalone($Data, $JoinWait) {
    $xml = Get-PhenixRedundancyXml $Data
    Set-PhenixProperty $xml 'redundancy.noderole' 'Independent'
    Set-PhenixProperty $xml 'redundancy.gan.host' ''
    if ($JoinWait) { Set-PhenixProperty $xml 'redundancy.joinwaittime' $JoinWait }
    Save-PhenixRedundancyXml $Data $xml
}

function Get-PhenixIdentity($Data) {
    $path = Join-Path $Data 'config\local\ignition\gateway-network\uuid.txt'
    if (-not (Test-Path -LiteralPath $path)) { return '' }
    return ([string](Get-Content -LiteralPath $path -Raw)).Trim()
}

function Set-PhenixIdentity($Data, $Uuid) {
    Assert-PhenixIgnitionStopped
    $directory = Join-Path $Data 'config\local\ignition\gateway-network'
    New-Item -ItemType Directory -Path $directory -Force | Out-Null
    [IO.File]::WriteAllText((Join-Path $directory 'uuid.txt'), $Uuid, (New-Object Text.UTF8Encoding($false)))
}

# Setup does not run again after a reboot, so this is all that keeps a changed UUID out.
function Repair-PhenixIdentity($Data, $Desired) {
    if (-not $Desired.uuid) { return }
    for ($attempt = 1; $attempt -le 5; $attempt++) {
        try {
            if ((Get-PhenixIdentity $Data) -eq $Desired.uuid) { break }
            Write-PhenixLog "restoring this gateway's own UUID"
            Stop-PhenixIgnition ([DateTime]::UtcNow.AddMinutes(5))
            Set-PhenixIdentity $Data $Desired.uuid
        } catch {
            Write-PhenixLog ('UUID check failed: ' + $_.Exception.Message)
            Start-Sleep -Seconds 5
        }
    }
    try { Start-Service -Name Ignition }
    catch { Write-PhenixLog ('gateway start failed: ' + $_.Exception.Message) }
}

# A stopped gateway that has run before can be configured without starting it first.
function Test-PhenixConfigurable($Data) {
    try {
        if ((Get-Service -Name Ignition).Status -ne 'Stopped') { return $false }
        if (@(Get-ChildItem -LiteralPath $Data -Filter '__restore_*.gwbk').Count -gt 0) { return $false }
        if (-not (Test-Path -LiteralPath (Join-Path $Data 'redundancy.xml'))) { return $false }
        Get-PhenixGatewayNetwork $Data | Out-Null
        return $true
    } catch { return $false }
}

function Set-PhenixPeerFirewall($Desired) {
    foreach ($direction in @('Inbound', 'Outbound')) {
        $name = 'Phenix-Ignition-Redundancy-' + $direction
        $group = 'Phenix Ignition Redundancy'
        $existing = @(Get-NetFirewallRule | Where-Object { $_.Name -eq $name })
        if (@($existing | Where-Object { $_.Group -ne $group }).Count -gt 0) {
            throw (New-PhenixPermanentError 'Firewall rule name conflicts with an unmanaged rule')
        }
        $parameters = @{
            Name=$name; Direction=$direction; Enabled='True'; Action='Allow'; Profile='Any'
            Protocol='TCP'; LocalAddress=$Desired.local_ip; RemoteAddress=$Desired.peer_ip
            LocalPort='Any'; RemotePort='Any'
        }
        if ($direction -eq 'Inbound') { $parameters.LocalPort = $Desired.port }
        else { $parameters.RemotePort = $Desired.port }
        if ($existing.Count -eq 0) {
            New-NetFirewallRule @parameters -DisplayName $name -Group $group | Out-Null
        } else { Set-NetFirewallRule @parameters | Out-Null }
    }
}

function Get-PhenixPeerCertificate($Desired, $Deadline) {
    # TLS callbacks run on a .NET worker without a PowerShell runspace.
    if (-not ('Phenix.IgnitionCertificateObserver' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Net.Security;
using System.Security.Cryptography.X509Certificates;
namespace Phenix {
    public sealed class IgnitionCertificateObserver {
        public X509Certificate2 Certificate;
        public RemoteCertificateValidationCallback Callback {
            get { return Observe; }
        }
        private bool Observe(object sender, X509Certificate certificate,
                             X509Chain chain, SslPolicyErrors errors) {
            if (certificate != null) {
                Certificate = new X509Certificate2(certificate);
            }
            return false;
        }
    }
}
'@
    }
    $observer = New-Object Phenix.IgnitionCertificateObserver
    $local = [Net.IPEndPoint]::new([Net.IPAddress]::Parse($Desired.local_ip), 0)
    $client = [Net.Sockets.TcpClient]::new($local)
    $ssl = $null
    try {
        $timeout = 1000 * [Math]::Min($Desired.request_timeout, (Get-PhenixRemaining $Deadline))
        $connection = $client.BeginConnect($Desired.peer_ip, $Desired.port, $null, $null)
        try {
            if (-not $connection.AsyncWaitHandle.WaitOne($timeout)) { throw [TimeoutException]::new('Peer TCP connection timed out') }
            $client.EndConnect($connection)
        } finally { $connection.AsyncWaitHandle.Close() }
        $ssl = [Net.Security.SslStream]::new($client.GetStream(), $false, $observer.Callback)
        $handshake = $ssl.BeginAuthenticateAsClient($Desired.peer_ip, $null, $null)
        try {
            if (-not $handshake.AsyncWaitHandle.WaitOne($timeout)) { throw [TimeoutException]::new('Peer TLS certificate probe timed out') }
            try { $ssl.EndAuthenticateAsClient($handshake) }
            catch [Security.Authentication.AuthenticationException] {
                if (-not $observer.Certificate) { throw }
            }
        } finally { $handshake.AsyncWaitHandle.Close() }
        if ($ssl.IsAuthenticated) { throw 'Certificate probe unexpectedly accepted a TLS session' }
        if (-not $observer.Certificate) { throw 'Peer did not propose a TLS certificate' }
        $now = [DateTime]::UtcNow
        if ($observer.Certificate.NotBefore.ToUniversalTime() -gt $now -or $observer.Certificate.NotAfter.ToUniversalTime() -lt $now) {
            $observer.Certificate.Dispose()
            throw 'Peer certificate is expired or not yet valid; check gateway clocks'
        }
        return $observer.Certificate
    } finally {
        if ($ssl) { $ssl.Dispose() }
        $client.Close()
    }
}

function Get-PhenixPendingCertificates($Data, $Thumbprint) {
    $candidates = @()
    foreach ($side in @('client', 'server')) {
        $root = Join-Path $Data ("config\local\ignition\gateway-network\{0}\security\pki" -f $side)
        $rejected = Join-Path $root 'rejected'
        if (-not (Test-Path -LiteralPath $rejected)) { continue }
        foreach ($file in Get-ChildItem -LiteralPath $rejected -File) {
            # Ignition may still be writing the file; a later pass reads it.
            try { $certificate = [Security.Cryptography.X509Certificates.X509Certificate2]::new($file.FullName) }
            catch { continue }
            try {
                if ($certificate.Thumbprint -eq $Thumbprint) {
                    $candidates += [pscustomobject]@{path=$file.FullName; root=$root}
                }
            } finally { $certificate.Dispose() }
        }
    }
    return $candidates
}

function Add-PhenixTrustedCertificate($Root, $Certificate) {
    Assert-PhenixIgnitionStopped
    $trusted = Join-Path $Root 'trusted\certs'
    New-Item -ItemType Directory -Path $trusted -Force | Out-Null
    $destination = Join-Path $trusted ($Certificate.Thumbprint + '.der')
    [IO.File]::WriteAllBytes($destination, $Certificate.Export([Security.Cryptography.X509Certificates.X509ContentType]::Cert))
}

function Approve-PhenixCertificates($Pending, $Certificate) {
    Assert-PhenixIgnitionStopped
    foreach ($item in $Pending) {
        $current = [Security.Cryptography.X509Certificates.X509Certificate2]::new($item.path)
        try {
            if ($current.Thumbprint -ne $Certificate.Thumbprint) { throw 'Pending peer certificate changed during approval' }
        } finally { $current.Dispose() }
        Add-PhenixTrustedCertificate $item.root $Certificate
        Remove-Item -LiteralPath $item.path
    }
}

# A gateway can reconnect under a second name, so one peer may own several entries.
function Find-PhenixIncoming($Data, $PeerUuid) {
    $root = Join-Path $Data 'config\resources\core\ignition\gateway-network-incoming'
    if (-not (Test-Path -LiteralPath $root)) { return }
    foreach ($directory in Get-ChildItem -LiteralPath $root -Directory) {
        $path = Join-Path $directory.FullName 'config.json'
        if (-not (Test-Path -LiteralPath $path)) { continue }
        $config = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
        if (([string]$config.connectionId).Split('|')[-1] -ne $PeerUuid) { continue }
        if ($config.securityStatus -notin @('PendingApproval', 'Approved')) {
            throw (New-PhenixPermanentError 'Incoming peer connection is denied or unsupported')
        }
        [pscustomobject]@{path=$path; config=$config}
    }
}

function Approve-PhenixIncoming($Incoming) {
    Assert-PhenixIgnitionStopped
    foreach ($item in $Incoming) {
        # Re-read after stopping, so a live resource update cannot be overwritten.
        $config = Get-Content -LiteralPath $item.path -Raw | ConvertFrom-Json
        if ($config.connectionId -ne $item.config.connectionId) { throw 'Incoming peer changed during approval' }
        if ($config.securityStatus -eq 'PendingApproval') {
            $config.securityStatus = 'Approved'
            Write-PhenixJson $item.path $config
        }
    }
}

function Test-PhenixMasterActive($Info) {
    return $Info.ContextStatus -eq 'RUNNING' -and $Info.RedundancyStatus -eq 'Master' -and $Info.RedundantNodeActiveStatus -eq 'Active'
}

# An OPC item path names one point of one RTU wherever its tag is stored.
function Get-PhenixMissingTags($Data, $Expected) {
    $found = New-Object 'Collections.Generic.HashSet[string]'
    $root = Join-Path $Data 'config\resources\core\ignition\tag-definition\default'
    if (Test-Path -LiteralPath $root) {
        foreach ($file in Get-ChildItem -LiteralPath $root -Filter '*.json' -File -Recurse) {
            foreach ($match in [regex]::Matches([IO.File]::ReadAllText($file.FullName), '"opcItemPath"\s*:\s*"((?:[^"\\]|\\.)*)"')) {
                # Ignition may write = as \u003d.
                $found.Add([regex]::Unescape($match.Groups[1].Value)) | Out-Null
            }
        }
    }
    return @($Expected | Where-Object { -not $found.Contains($_) })
}

function Test-PhenixPairReady($Desired, $Local, $Peer, $Incoming) {
    if ($Local.ContextStatus -ne 'RUNNING' -or $Peer.ContextStatus -ne 'RUNNING') { return $false }
    $otherRole = 'Master'
    if ($Desired.role -eq 'Master') { $otherRole = 'Backup' }
    if ($Local.RedundancyStatus -ne $Desired.role -or $Peer.RedundancyStatus -ne $otherRole) { return $false }
    if ($Local.RedundantState -ne 'Good' -or $Peer.RedundantState -ne 'Good') { return $false }
    $levels = @($Local.RedundantNodeActiveStatus, $Peer.RedundantNodeActiveStatus) | Sort-Object
    if (($levels -join ',') -ne 'Active,Cold') { return $false }
    if ($Desired.role -eq 'Master') {
        $approved = @($Incoming | Where-Object { $_ -and $_.config.securityStatus -eq 'Approved' })
        if ($approved.Count -eq 0 -or $approved.Count -ne @($Incoming).Count) { return $false }
    }
    return @(Get-NetTCPConnection -State Established | Where-Object {
        $_.RemoteAddress -eq $Desired.peer_ip -and ($_.RemotePort -eq $Desired.port -or $_.LocalPort -eq $Desired.port)
    }).Count -gt 0
}

function Invoke-PhenixRedundancy(
    $Desired,
    $Data = 'C:\Program Files\Inductive Automation\Ignition\data',
    $StateRoot = 'C:\phenix',
    $Staged = 'C:\restore.gwbk'
) {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    $deadline = [DateTime]::UtcNow.AddSeconds($Desired.timeout)
    $isBackup = $Desired.role -eq 'Backup'
    $step = 'restore-readiness'
    $waiting = 'the local gateway is not running'
    $result = @{run_id=$Desired.run_id; hostname=$Desired.hostname; role=$Desired.role; status='starting'; step=$step; waiting=$waiting; join_wait=0}
    $synchronized = $false
    try {
        $previous = Read-PhenixStatus
        if ($previous -and $previous.run_id -eq $Desired.run_id) {
            # A failed backup still in its role was not undone, so setup runs again instead.
            $undone = $previous.status -eq 'failed' -and -not ($isBackup -and (Get-PhenixRole $Data) -eq 'Backup')
            if ($previous.status -eq 'ready' -or $undone) {
                $outcome = $previous.status
                if ($previous.error) { $outcome = 'failed at {0}: {1}' -f $previous.step, $previous.error }
                Write-PhenixLog ('setup already ran for this experiment start: ' + $outcome)
                Repair-PhenixIdentity $Data $Desired
                return
            }
            $result.join_wait = $previous.join_wait
            if ($isBackup -and $result.join_wait) { Stop-PhenixIgnition $deadline }
        }
        Write-PhenixLog ('setting up as the {0} of {1}' -f $Desired.role, $Desired.peer)
        Write-PhenixStatus $result
        $tagList = Join-Path $StateRoot 'ignition-redundancy-tags.txt'
        $expected = @([IO.File]::ReadAllLines($tagList) | Where-Object { $_ })

        # A saved join wait means this was passed before a reboot; a half-configured
        # backup must not keep running while it waits here again.
        if (-not $result.join_wait) {
            if (Test-Path -LiteralPath $Staged) { throw 'The staged gwbk was not restored because the gateway did not stop' }
            while (-not (Test-PhenixConfigurable $Data)) {
                if ([DateTime]::UtcNow -ge $deadline) { throw [TimeoutException]::new('Setup deadline elapsed: ' + $waiting) }
                try {
                    Save-PhenixProgress $result $step $waiting
                    Start-Service -Name Ignition
                    $local = Get-PhenixGatewayInfo 'localhost' $Desired $deadline
                    if ($local.ContextStatus -eq 'RUNNING' -and @(Get-ChildItem -LiteralPath $Data -Filter '__restore_*.gwbk').Count -eq 0) { break }
                } catch [NotSupportedException] { throw }
                catch { $waiting = $_.Exception.Message }
                Start-Sleep -Seconds $Desired.poll_interval
            }
        }

        $prepared = $false
        $finalized = -not $isBackup
        $inactivePolls = 0
        while ($true) {
            if ([DateTime]::UtcNow -ge $deadline) { throw [TimeoutException]::new('Setup deadline elapsed: ' + $waiting) }
            try {
                Save-PhenixProgress $result $step $waiting
                if (-not $prepared) {
                    # Everything that can be refused is checked before the gateway stops.
                    $step = 'preflight'
                    Get-PhenixGatewayNetwork $Data | Out-Null
                    if (-not $result.join_wait) {
                        $original = Get-PhenixJoinWait $Data
                        # An unreadable status loses the original; do not keep the raised one.
                        if ($isBackup -and $original -ge 1000 * $Desired.timeout -and (Get-PhenixRole $Data) -eq 'Backup') { $original = 30000 }
                        $result.join_wait = $original
                        Write-PhenixStatus $result
                    }
                    $step = 'firewall'
                    Set-PhenixPeerFirewall $Desired

                    # Ignition copies a backup's tags over the master's when the backup is Active
                    # and the master is not. A backup without a peer goes Active after its join
                    # wait, so setup lengthens the wait and only runs the backup beside an Active
                    # master.
                    $joinWait = $result.join_wait
                    if ($isBackup) { $joinWait = [Math]::Max($joinWait, 1000 * $Desired.timeout) }
                    $step = 'service-stop'
                    Stop-PhenixIgnition $deadline
                    if ($Desired.uuid) {
                        $step = 'gateway-identity'
                        Set-PhenixIdentity $Data $Desired.uuid
                    }
                    $step = 'native-configuration'
                    Set-PhenixRedundancySettings $Data $Desired $joinWait
                    $prepared = $true
                }
                if ($isBackup) {
                    $step = 'master-active'
                    $inactive = 'the master is not active'
                    $peer = $null
                    try { $peer = Get-PhenixGatewayInfo $Desired.peer_ip $Desired $deadline }
                    catch [NotSupportedException] { throw }
                    catch { $inactive = 'the master is not reachable: ' + $_.Exception.Message }
                    if (-not $peer -or -not (Test-PhenixMasterActive $peer)) {
                        $waiting = $inactive
                        $inactivePolls++
                        if ($inactivePolls -ge 2) { Stop-PhenixIgnition $deadline }
                        Start-Sleep -Seconds $Desired.poll_interval
                        continue
                    }
                    $inactivePolls = 0
                }
                if ((Get-Service -Name Ignition).Status -eq 'Stopped') {
                    $step = 'gateway-start'
                    if ($isBackup) {
                        $certificate = Get-PhenixPeerCertificate $Desired $deadline
                        try { Add-PhenixTrustedCertificate (Join-Path $Data 'config\local\ignition\gateway-network\client\security\pki') $certificate }
                        finally { $certificate.Dispose() }
                    }
                    Start-Service -Name Ignition
                    Start-Sleep -Seconds $Desired.poll_interval
                    continue
                }
                $step = 'gateway-readiness'
                $local = Get-PhenixGatewayInfo 'localhost' $Desired $deadline
                if ($local.ContextStatus -ne 'RUNNING') {
                    $waiting = 'the local gateway is not running'
                    Start-Sleep -Seconds $Desired.poll_interval
                    continue
                }
                if ($Desired.uuid -and (Get-PhenixIdentity $Data) -ne $Desired.uuid) {
                    # The initial synchronization can restore the master's identity.
                    $step = 'gateway-identity'
                    Stop-PhenixIgnition $deadline
                    Set-PhenixIdentity $Data $Desired.uuid
                    Set-PhenixRedundancySettings $Data $Desired $joinWait
                    continue
                }
                if (-not $isBackup) {
                    $step = 'peer-readiness'
                    $peer = Get-PhenixGatewayInfo $Desired.peer_ip $Desired $deadline
                    if ($peer.ContextStatus -ne 'RUNNING') {
                        $waiting = 'the backup is not running'
                        Start-Sleep -Seconds $Desired.poll_interval
                        continue
                    }
                }
                $step = 'peer-certificate'
                $certificate = Get-PhenixPeerCertificate $Desired $deadline
                try {
                    $pending = @(Get-PhenixPendingCertificates $Data $certificate.Thumbprint)
                    $incoming = @()
                    if (-not $isBackup) {
                        $step = 'incoming-approval'
                        $incoming = @(Find-PhenixIncoming $Data $Desired.peer_uuid)
                    }
                    if ($pending.Count -gt 0 -or @($incoming | Where-Object { $_.config.securityStatus -eq 'PendingApproval' }).Count -gt 0) {
                        Stop-PhenixIgnition $deadline
                        Approve-PhenixCertificates $pending $certificate
                        Approve-PhenixIncoming $incoming
                        Write-PhenixLog ('approved peer certificate ' + $certificate.Thumbprint)
                        continue
                    }
                } finally { $certificate.Dispose() }
                $step = 'native-sync'
                if (-not (Test-PhenixPairReady $Desired $local $peer $incoming)) {
                    $waiting = 'the pair is not connected and synchronized'
                    Start-Sleep -Seconds $Desired.poll_interval
                    continue
                }
                $step = 'tag-sync'
                $missing = @(Get-PhenixMissingTags $Data $expected)
                if ($missing.Count -gt 0) {
                    $waiting = 'missing {0} of {1} RTU tags, such as {2}' -f $missing.Count, $expected.Count, $missing[0]
                    Start-Sleep -Seconds $Desired.poll_interval
                    continue
                }
                # Ignition also holds a backup back for the join wait whenever the connection to its
                # master resets, so failover only works once the raised wait is gone.
                if (-not $finalized) {
                    $step = 'finalize'
                    $joinWait = $result.join_wait
                    Stop-PhenixIgnition $deadline
                    Set-PhenixRedundancySettings $Data $Desired $joinWait
                    $finalized = $true
                    continue
                }
                if ($Desired.uuid -and (Get-PhenixIdentity $Data) -ne $Desired.uuid) { continue }
                # Any restart can lose tags, so only a check that no restart follows counts.
                $synchronized = $true
                break
            } catch [NotSupportedException] { throw }
            catch { $waiting = $_.Exception.Message }
            Start-Sleep -Seconds $Desired.poll_interval
        }
        $result.status = 'ready'
        $result.step = 'ready'
        $result.waiting = ''
        Write-PhenixStatus $result
        Write-PhenixLog 'ready'
    } catch {
        $result.status = 'starting'
        $result.step = $step
        $result.error = $_.Exception.Message
        $result.waiting = 'setup failed and is being undone: ' + $result.error
        Write-PhenixLog ('failed at {0}: {1}' -f $step, $result.error)
        # Only reported as failed once undone, so a reboot before then resumes setup.
        try { Write-PhenixStatus $result } catch { Write-PhenixLog $_.Exception.Message }
        # Left as a backup it would go Active and later overwrite the master's tags.
        $safe = $synchronized -or -not $isBackup
        for ($attempt = 1; -not $safe -and $attempt -le 3; $attempt++) {
            try {
                if ((Get-PhenixRole $Data) -eq 'Backup') {
                    Stop-PhenixIgnition ([DateTime]::UtcNow.AddMinutes(5))
                    Set-PhenixStandalone $Data $result.join_wait
                    Write-PhenixLog 'left as an independent gateway'
                }
                $safe = $true
            } catch {
                Write-PhenixLog ('rollback failed: ' + $_.Exception.Message)
                if ($attempt -eq 3) { $result.error += '; rollback failed: ' + $_.Exception.Message }
                Start-Sleep -Seconds 5
            }
        }
        if (-not $safe) {
            # Not reported as failed, so the next boot runs setup again.
            $result.waiting = 'the backup must stay stopped until a reboot retries setup: ' + $result.error
            Write-PhenixLog $result.waiting
            try { Stop-PhenixIgnition ([DateTime]::UtcNow.AddMinutes(5)) }
            catch { Write-PhenixLog ('gateway stop failed: ' + $_.Exception.Message) }
            Write-PhenixStatus $result
            return
        }
        try { Start-Service -Name Ignition }
        catch {
            Write-PhenixLog ('gateway recovery failed: ' + $_.Exception.Message)
            $result.error += '; gateway recovery failed: ' + $_.Exception.Message
        }
        $result.status = 'failed'
        $result.waiting = ''
        Write-PhenixStatus $result
    }
}
