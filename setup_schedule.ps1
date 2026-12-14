$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$cfg = Get-Content -Raw -Encoding UTF8 (Join-Path $root 'config\reporting.json') | ConvertFrom-Json
$s = $cfg.schedule
if (-not $s) { throw 'Save schedule configuration in the app first.' }
$python = Join-Path $root 'venv\Scripts\python.exe'
$script = Join-Path $root 'run_reports.py'
if (-not (Test-Path $python) -or -not (Test-Path $script)) { throw 'Python environment or reporting script missing.' }
$at = [datetime]::ParseExact([string]$s.time,'HH:mm',[Globalization.CultureInfo]::InvariantCulture)
$action = New-ScheduledTaskAction -Execute $python -Argument ('"' + $script + '"') -WorkingDirectory $root
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
$name = 'Automated Business Reporting'
if ($s.trigger -eq 'daily') { $trigger = New-ScheduledTaskTrigger -Daily -At $at }
elseif ($s.trigger -eq 'weekly') { $trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $s.weekday -At $at }
elseif ($s.trigger -eq 'monthly') {
    # Monthly triggers are not exposed by New-ScheduledTaskTrigger. Use task XML.
    $trigger = New-ScheduledTaskTrigger -Daily -At $at
} else { throw 'Invalid trigger' }
$task = New-ScheduledTask -Action $action -Trigger $trigger -Settings $settings -Principal (New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited)
if ($s.trigger -eq 'monthly') {
    # Build monthly trigger using the Task Scheduler COM API, preserving other task settings.
    $service = New-Object -ComObject 'Schedule.Service'; $service.Connect()
    $def = $service.NewTask(0)
    $def.Principal.UserId = $user; $def.Principal.LogonType = 3
    $def.Settings.StartWhenAvailable = $true; $def.Settings.MultipleInstances = 2; $def.Settings.ExecutionTimeLimit = 'PT30M'
    $def.Settings.DisallowStartIfOnBatteries = $false; $def.Settings.StopIfGoingOnBatteries = $false
    $tr = $def.Triggers.Create(4); $tr.StartBoundary = (Get-Date -Hour $at.Hour -Minute $at.Minute -Second 0).ToString('yyyy-MM-ddTHH:mm:ss'); $tr.DaysOfMonth = [int](1 -shl ([int]$s.monthday - 1)); $tr.MonthsOfYear = 4095; $tr.Enabled = $true
    $a = $def.Actions.Create(0); $a.Path = $python; $a.Arguments = '"' + $script + '"'; $a.WorkingDirectory = $root
    $null = $service.GetFolder('\').RegisterTaskDefinition($name,$def,6,$user,$null,3,$null)
} else { Register-ScheduledTask -TaskName $name -InputObject $task -Force | Out-Null }
Get-ScheduledTask -TaskName $name | Select-Object TaskName,State
Get-ScheduledTaskInfo -TaskName $name | Select-Object NextRunTime,LastRunTime,LastTaskResult
