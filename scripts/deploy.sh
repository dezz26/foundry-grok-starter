#!/usr/bin/env bash
# Deploys everything into one resource group. Creates Azure resources that cost money.
# Usage: scripts/deploy.sh <resource-group> <region>
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: scripts/deploy.sh <resource-group> <region>" >&2
  exit 2
fi
group=$1
region=$2
cd "$(dirname "$0")/.."

az account show --query "{subscription:name, id:id}" -o table
read -r -p "Deploy to this subscription? It will create billable resources. [y/N] " reply
[[ $reply == [yY] ]] || exit 1

az group create --name "$group" --location "$region" --output none

# Keep the running image, so that a repeat run does not remove the app.
image=${CONTAINER_IMAGE:-}
if [[ -z $image ]]; then
  image=$(az containerapp list -g "$group" --query "[0].properties.template.containers[0].image" -o tsv 2>/dev/null || true)
fi

echo "Step 1 of 3: network, model and registry"
CONTAINER_IMAGE=$image az deployment group create -g "$group" -n starter \
  --parameters infra/main.bicepparam --output none
registry=$(az deployment group show -g "$group" -n starter --query properties.outputs.registryName.value -o tsv)
server=$(az deployment group show -g "$group" -n starter --query properties.outputs.registryServer.value -o tsv)

echo "Step 2 of 3: build the app image"
tag=$(date -u +%Y%m%d%H%M%S)
az acr build --registry "$registry" --image "app:$tag" . --output none

echo "Step 3 of 3: run the app"
CONTAINER_IMAGE="$server/app:$tag" az deployment group create -g "$group" -n starter \
  --parameters infra/main.bicepparam --output none
az deployment group show -g "$group" -n starter --query properties.outputs.appUrl.value -o tsv
