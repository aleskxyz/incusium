# prep.ps1 — Windows VM preparation (guide step 11). Run as SYSTEM/admin, e.g.:
#   incus file push prep.ps1 <vm>/Windows/Temp/prep.ps1
#   incus exec <vm> -- powershell -NoProfile -ExecutionPolicy Bypass -File C:\Windows\Temp\prep.ps1 -RemoveWinRE -DisableHibernate -PageFileMB 4096 -EnableRDP
# Every part is optional. Read before running: -RemoveWinRE deletes the recovery partition.
param(
  [switch]$RemoveWinRE,          # disable WinRE, delete the recovery partition, extend C:, delete Winre.wim
  [switch]$DisableHibernate,     # hibernate and Fast Startup off (needed for a disk shared with Linux)
  [int]$PageFileMB = 0,          # >0: fixed page file of that size on C: only
  [switch]$EnableRDP             # Remote Desktop with NLA, firewall group enabled
)
$ErrorActionPreference = 'Stop'

if ($RemoveWinRE) {
  reagentc /disable | Out-Null
  $os = (Get-Partition -DriveLetter C).DiskNumber
  $rec = Get-Partition -DiskNumber $os | Where-Object Type -eq 'Recovery'
  if ($rec) { Remove-Partition -DiskNumber $os -PartitionNumber $rec.PartitionNumber -Confirm:$false }
  $max = (Get-PartitionSupportedSize -DriveLetter C).SizeMax
  if ($max -gt (Get-Partition -DriveLetter C).Size) { Resize-Partition -DriveLetter C -Size $max }
  $w = 'C:\Windows\System32\Recovery\Winre.wim'
  if (Test-Path $w) { attrib -h -s $w; Remove-Item $w -Force }
}

if ($DisableHibernate) {
  powercfg /h off
  Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' HiberbootEnabled 0 -Type DWord
}

if ($PageFileMB -gt 0) {
  $cs = Get-CimInstance Win32_ComputerSystem
  if ($cs.AutomaticManagedPagefile) { Set-CimInstance -InputObject $cs -Property @{AutomaticManagedPagefile=$false} }
  Get-CimInstance Win32_PageFileSetting | Where-Object Name -notlike 'C:*' | Remove-CimInstance
  $pf = Get-CimInstance Win32_PageFileSetting | Where-Object Name -like 'C:*'
  if (-not $pf) { $pf = New-CimInstance -ClassName Win32_PageFileSetting -Property @{Name='C:\pagefile.sys'} }
  Set-CimInstance -InputObject $pf -Property @{InitialSize=[uint32]$PageFileMB; MaximumSize=[uint32]$PageFileMB}
}

if ($EnableRDP) {
  Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' fDenyTSConnections 0
  Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' UserAuthentication 1
  Enable-NetFirewallRule -DisplayGroup 'Remote Desktop'
  Start-Service TermService
}

'--- result'
reagentc /info | Select-String 'status'
Get-Partition -DiskNumber (Get-Partition -DriveLetter C).DiskNumber | Format-Table PartitionNumber,Type,Size -AutoSize | Out-String
powercfg /a | Select-String -Pattern 'Hibernat|Fast Startup' -Context 0,1 | Out-String
'HiberbootEnabled: ' + (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power').HiberbootEnabled
'Auto page file: ' + (Get-CimInstance Win32_ComputerSystem).AutomaticManagedPagefile
Get-CimInstance Win32_PageFileSetting | Format-Table Name,InitialSize,MaximumSize -AutoSize | Out-String
'RDP deny: ' + (Get-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server').fDenyTSConnections
