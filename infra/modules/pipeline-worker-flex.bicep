param location string
param tags object
param functionAppName string
param planName string
param storageAccountName string
param storageQueueServiceUri string
param deploymentContainerName string
param appInsightsConnectionString string
param apiOrigin string
param runnerOrigin string
param cloudflareAccessClientId string
@secure()
param cloudflareAccessClientSecret string
@secure()
param runnerHmacSecret string

resource storage 'Microsoft.Storage/storageAccounts@2026-09-01' existing = {
  name: storageAccountName
}

resource flexPlan 'Microsoft.Web/serverfarms@2025-03-01' = {
  name: planName
  location: location
  tags: tags
  kind: 'functionapp'
  sku: {
    tier: 'FlexConsumption'
    name: 'FC1'
  }
  properties: {
    reserved: true
  }
}

resource functionApp 'Microsoft.Web/sites@2025-03-01' = {
  name: functionAppName
  location: location
  tags: tags
  kind: 'functionapp,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: flexPlan.id
    httpsOnly: true
    siteConfig: {
      minTlsVersion: '1.2'
      ftpsState: 'Disabled'
      appSettings: [
        { name: 'AzureWebJobsStorage__accountName', value: storage.name }
        { name: 'AzureWebJobsStorage__credential', value: 'managedidentity' }
        { name: 'STORAGE_CONNECTION_STRING__queueServiceUri', value: storageQueueServiceUri }
        { name: 'STORAGE_CONNECTION_STRING__credential', value: 'managedidentity' }
        { name: 'AZURE_FUNCTIONS_ENVIRONMENT', value: 'Production' }
        { name: 'AETHER_API_INTERNAL_URL', value: apiOrigin }
        { name: 'AETHER_CF_ACCESS_CLIENT_ID', value: cloudflareAccessClientId }
        { name: 'AETHER_CF_ACCESS_CLIENT_SECRET', value: cloudflareAccessClientSecret }
        { name: 'AETHER_VALIDATION_RUNNER_URL', value: runnerOrigin }
        { name: 'AETHER_VALIDATION_RUNNER_SECRET', value: runnerHmacSecret }
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
      ]
    }
    functionAppConfig: {
      deployment: {
        storage: {
          type: 'blobContainer'
          value: '${storage.properties.primaryEndpoints.blob}${deploymentContainerName}'
          authentication: {
            type: 'SystemAssignedIdentity'
          }
        }
      }
      scaleAndConcurrency: {
        instanceMemoryMB: 2048
        maximumInstanceCount: 5
      }
      runtime: {
        name: 'python'
        version: '3.12'
      }
    }
  }
}

output functionAppId string = functionApp.id
output functionAppName string = functionApp.name
output principalId string = functionApp.identity.principalId
