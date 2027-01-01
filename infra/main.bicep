// A Grok app on Azure. The model is reachable only from the virtual network,
// and the app signs in with a managed identity, so there are no keys to store.
targetScope = 'resourceGroup'

@description('Short name used in every resource name.')
@minLength(3)
@maxLength(12)
param appName string = 'grokapp'

@description('Region. Check that Grok is available there before you deploy.')
param location string = resourceGroup().location

@description('Container image to run. Leave empty on the first deployment, which creates the registry.')
param containerImage string = ''

@description('Client ID of an Entra app registration. Leave empty to keep the app off the internet.')
param entraClientId string = ''

param modelName string = 'grok-4.7'
param modelVersion string = '1'

@description('Deployment type. Check the region tables for the types that your region offers.')
param modelSku string = 'GlobalStandard'

@description('Model capacity units. Your subscription needs at least this much quota.')
@minValue(1)
param modelCapacity int = 10

@minValue(0)
param minReplicas int = 0

@minValue(1)
@maxValue(10)
param maxReplicas int = 3

param tags object = {
  project: 'foundry-grok-starter'
}

var suffix = uniqueString(resourceGroup().id, appName)
var name = toLower('${appName}-${suffix}')

module network 'network.bicep' = {
  params: {
    name: name
    location: location
    tags: tags
  }
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-${name}'
  location: location
  tags: tags
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${name}'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    features: {
      disableLocalAuth: true
    }
  }
}

module foundry 'foundry.bicep' = {
  params: {
    name: name
    location: location
    tags: tags
    modelName: modelName
    modelVersion: modelVersion
    modelSku: modelSku
    modelCapacity: modelCapacity
    appPrincipalId: identity.properties.principalId
    endpointSubnetId: network.outputs.endpointSubnetId
    vnetId: network.outputs.vnetId
    logWorkspaceId: logs.id
  }
}

module app 'app.bicep' = {
  params: {
    name: name
    location: location
    tags: tags
    appSubnetId: network.outputs.appSubnetId
    identityId: identity.id
    identityClientId: identity.properties.clientId
    identityPrincipalId: identity.properties.principalId
    logWorkspaceId: logs.id
    foundryEndpoint: foundry.outputs.endpoint
    deploymentName: foundry.outputs.deploymentName
    containerImage: containerImage
    entraClientId: entraClientId
    minReplicas: minReplicas
    maxReplicas: maxReplicas
  }
}

output registryName string = app.outputs.registryName
output registryServer string = app.outputs.registryServer
output containerAppName string = app.outputs.containerAppName
output appUrl string = app.outputs.appUrl
output foundryEndpoint string = foundry.outputs.endpoint
