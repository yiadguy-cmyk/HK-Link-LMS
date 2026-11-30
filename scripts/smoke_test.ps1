# Smoke test for the running application (system-level acceptance check).
# Usage: start the server, then:  .\scripts\smoke_test.ps1
param([string]$Base = "http://127.0.0.1:5000")

$ErrorActionPreference = "Stop"
$script:failures = 0

function New-Json($obj) { $obj | ConvertTo-Json -Depth 5 -Compress }

function Report($name, $ok, $detail) {
    if ($ok) { Write-Host ("PASS  {0}" -f $name) -ForegroundColor Green }
    else { Write-Host ("FAIL  {0}  -> {1}" -f $name, $detail) -ForegroundColor Red; $script:failures++ }
}

function Status-Of($err) {
    try { return [int]$err.Exception.Response.StatusCode } catch { return 0 }
}

# --- sessions -------------------------------------------------------------
$admin = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$driver = New-Object Microsoft.PowerShell.Commands.WebRequestSession

$login = Invoke-RestMethod -Uri "$Base/api/auth/login" -Method Post `
    -Body (New-Json @{ username = "admin"; password = "admin123" }) `
    -ContentType "application/json" -WebSession $admin
Report "admin login" ($login.user.role -eq "admin") $login

# --- FR-01 create a 90 kg shipment ---------------------------------------
$payload = New-Json @{
    senderName = "Smoke Test Ltd"; originDistrict = "Sha Tin"
    receiverName = "QA Receiver"; receiverPhone = "+852 9000 0000"
    destAddress = "1 Test Road, Kowloon"; weightKg = 90
    priority = "Standard"; packageDesc = "smoke"; driverId = ""
}
$created = Invoke-RestMethod -Uri "$Base/api/shipments" -Method Post -Body $payload `
    -ContentType "application/json" -WebSession $admin
$shipmentId = $created.shipment.id
Report "create shipment ($shipmentId)" ($shipmentId -like "LMS-2026-*") $created

# --- FR-02 overloaded assignment must be rejected ------------------------
$rejected = $false
try {
    Invoke-RestMethod -Uri "$Base/api/shipments/$shipmentId/assign" -Method Patch `
        -Body (New-Json @{ driverId = "DRV-402" }) -ContentType "application/json" -WebSession $admin | Out-Null
} catch { $rejected = ((Status-Of $_) -eq 400) }
Report "overloaded assignment rejected (FR-02)" $rejected "expected HTTP 400"

# --- FR-02 valid assignment ----------------------------------------------
$assigned = Invoke-RestMethod -Uri "$Base/api/shipments/$shipmentId/assign" -Method Patch `
    -Body (New-Json @{ driverId = "DRV-308" }) -ContentType "application/json" -WebSession $admin
Report "valid assignment (FR-02)" ($assigned.shipment.driverId -eq "DRV-308") $assigned.shipment.driverId

# --- FR-05 / FR-10 driver advances own shipment ---------------------------
$dlogin = Invoke-RestMethod -Uri "$Base/api/auth/login" -Method Post `
    -Body (New-Json @{ username = "driver_hui"; password = "driver123" }) `
    -ContentType "application/json" -WebSession $driver
$advanced = Invoke-RestMethod -Uri "$Base/api/shipments/$shipmentId/advance" -Method Post `
    -WebSession $driver
Report "driver advances own shipment (FR-05)" ($advanced.shipment.status -eq "Picked Up") $advanced.shipment.status

# --- FR-10 driver cannot advance someone else's shipment -----------------
$forbidden = $false
try {
    Invoke-RestMethod -Uri "$Base/api/shipments/LMS-2026-003/advance" -Method Post -WebSession $driver | Out-Null
} catch { $forbidden = ((Status-Of $_) -eq 403) }
Report "driver blocked from other shipment (FR-10)" $forbidden "expected HTTP 403"

# --- FR-06 ePOD lock -----------------------------------------------------
$locked = $false
try {
    Invoke-RestMethod -Uri "$Base/api/shipments/LMS-2026-002" -Method Put -Body $payload `
        -ContentType "application/json" -WebSession $admin | Out-Null
} catch { $locked = ((Status-Of $_) -eq 409) }
Report "delivered shipment is locked (FR-06)" $locked "expected HTTP 409"

# --- FR-07 / NFR-04 public tracking with masked phone -------------------
$tracked = Invoke-RestMethod -Uri "$Base/api/public/track/LMS-2026-002" -Method Get
$masked = ($tracked.shipment.receiverPhone -like "*\*") -or ($tracked.shipment.receiverPhone -like "*****")
Report "public track returns timeline (FR-07)" ($tracked.shipment.history.Count -ge 1) $tracked.shipment.history.Count
Report "public contact details masked (NFR-04)" $masked $tracked.shipment.receiverPhone

# --- FR-08 unknown identifier -------------------------------------------
$notFound = $false
try {
    Invoke-RestMethod -Uri "$Base/api/public/track/LMS-9999-404" -Method Get | Out-Null
} catch { $notFound = ((Status-Of $_) -eq 404) }
Report "unknown tracking id returns 404 (FR-08)" $notFound "expected HTTP 404"

# --- cleanup -------------------------------------------------------------
try { Invoke-RestMethod -Uri "$Base/api/shipments/$shipmentId" -Method Delete -WebSession $admin | Out-Null } catch {}

Write-Host ""
if ($script:failures -eq 0) {
    Write-Host "ALL CHECKS PASSED" -ForegroundColor Green
} else {
    Write-Host ("{0} CHECK(S) FAILED" -f $script:failures) -ForegroundColor Red
}
