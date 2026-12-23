# Local build + push to ACR, then roll the Container App. Never uses `az acr build`.
$ErrorActionPreference = "Stop"

$Registry = "acrlabpraneeth24.azurecr.io"
$Image    = "agent-lab-api"
$App      = "agent-lab-api"
$RG       = "aca-lab-rg"   # eastasia
$Tag      = "v" + (Get-Date -Format "yyyyMMdd-HHmm")
$Ref      = "$Registry/${Image}:$Tag"

az acr login --name ($Registry.Split(".")[0])
if ($LASTEXITCODE -ne 0) { throw "ACR login failed" }

docker build -t $Ref .
if ($LASTEXITCODE -ne 0) { throw "docker build failed" }

docker push $Ref
if ($LASTEXITCODE -ne 0) { throw "docker push failed" }

az containerapp update --name $App --resource-group $RG --image $Ref
if ($LASTEXITCODE -ne 0) { throw "containerapp update failed" }

Write-Host "Deployed $Ref"
