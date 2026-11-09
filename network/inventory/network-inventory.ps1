[CmdletBinding()] param([switch]$Json,[switch]$Probe)
$ErrorActionPreference='Stop'
try {
  $interfaces=Get-NetIPConfiguration | Select-Object InterfaceAlias,IPv4Address,IPv6Address,DNSServer
  $routes=Get-NetRoute | Select-Object DestinationPrefix,NextHop,InterfaceAlias,RouteMetric
  $ports=Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess
  $gateway=($routes | Where-Object DestinationPrefix -eq '0.0.0.0/0' | Select-Object -First 1).NextHop
  $dnsResult='skipped'; $gatewayResult='skipped'
  if($Probe){ $dnsResult=if(Resolve-DnsName example.com -ErrorAction SilentlyContinue){'reachable'}else{'failed'}; $gatewayResult=if($gateway -and (Test-Connection $gateway -Count 1 -Quiet -ErrorAction SilentlyContinue)){'reachable'}else{'failed'} }
  $report=[ordered]@{mode='read-only';probe_enabled=[bool]$Probe;interfaces=$interfaces;routes=$routes;listening_ports=$ports;gateway=$gateway;dns_probe=$dnsResult;gateway_probe=$gatewayResult}
  if($Json){$report|ConvertTo-Json -Depth 4}else{$report|Format-List|Out-String}
} catch { Write-Error "Network inventory failed: $($_.Exception.Message)"; exit 2 }
