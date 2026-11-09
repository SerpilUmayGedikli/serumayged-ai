[CmdletBinding()]param()
[pscustomobject]@{mode='audit';os=(Get-CimInstance Win32_OperatingSystem).Caption;cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1 -Expand Name);memory_bytes=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;docker_context=(& docker context show 2>$null)} | ConvertTo-Json
