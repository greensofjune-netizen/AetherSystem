targetScope = 'subscription'

@minLength(1)
@maxLength(64)
param environmentName string

@minLength(1)
param resourceGroupName string

@minLength(1)
param location string

param sessionId string
param deployedBy string
param createdAt string
param entraAdminObjectId string
param entraAdminName string

@secure()
param runnerHmacSecret string

@secure()
param cloudflareTunnelToken string

@secure()
param cloudflareAccessClientSecret string

param cloudflareAccessClientId string
param cloudflareAccessTeamDomain string
param cloudflareAccessAudience string
param sshPublicKey string

param containerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
param controllerContainerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

var tags = {
  'app-onboard-skill': 'true'
  'app-onboard-session-id': sessionId
  'created-at': createdAt
  environment: environmentName
  'deployed-by': deployedBy
}

var apiOrigin = 'https://api.aetherengineapi.com.co'
var runnerOrigin = 'https://runner.aetherengineapi.com.co'
var frontendOrigins = [
  'https://app.aetherengineapi.com.co'
  'https://web.aetherengineapi.com.co'
]

resource rg 'Microsoft.Resources/resourceGroups@2025-04-01' = {
  name: resourceGroupName
  location: location
  tags: tags
}

module sharedRuntime './modules/shared-runtime.bicep' = {
  name: 'shared-runtime'
  scope: rg
  params: {
    location: location
    tags: tags
    logAnalyticsName: 'log-aether-dev-9edb'
    appInsightsName: 'appi-aether-dev-9edb'
    containerEnvironmentName: 'cae-aether-dev-9edb'
  }
}

module registry './modules/acr.bicep' = {
  name: 'container-registry'
  scope: rg
  params: {
    location: location
    tags: tags
    registryName: 'craetherdev9edb'
  }
}

module database './modules/postgresql.bicep' = {
  name: 'postgresql'
  scope: rg
  params: {
    location: location
    tags: tags
    serverName: 'psql-aether-dev-9edb'
    databaseName: 'aether'
    entraAdminObjectId: entraAdminObjectId
    entraAdminName: entraAdminName
  }
}

module storage './modules/storage.bicep' = {
  name: 'storage'
  scope: rg
  params: {
    location: location
    tags: tags
    storageAccountName: 'staetherdev9edb'
    deploymentContainerName: 'app-package'
  }
}

module network './modules/network.bicep' = {
  name: 'runner-network'
  scope: rg
  params: {
    location: location
    tags: tags
    vnetName: 'vnet-aether-dev-9edb'
    natGatewayName: 'nat-aether-dev-9edb'
    publicIpName: 'pip-aether-egress-dev-9edb'
    networkSecurityGroupName: 'nsg-aether-runner-dev-9edb'
  }
}

module api './modules/aether-api.bicep' = {
  name: 'aether-api'
  scope: rg
  params: {
    location: location
    tags: tags
    appName: 'ca-aether-api-dev-9edb'
    containerImage: containerImage
    environmentId: sharedRuntime.outputs.containerEnvironmentId
    registryServer: registry.outputs.loginServer
    postgresHost: database.outputs.serverFqdn
    storageQueueServiceUri: storage.outputs.queueServiceUri
    appInsightsConnectionString: sharedRuntime.outputs.appInsightsConnectionString
    cloudflareAccessTeamDomain: cloudflareAccessTeamDomain
    cloudflareAccessAudience: cloudflareAccessAudience
    frontendOrigins: join(frontendOrigins, ',')
  }
}

module controller './modules/workspace-controller.bicep' = {
  name: 'workspace-controller'
  scope: rg
  params: {
    location: location
    tags: tags
    appName: 'ca-aether-controller-dev-9edb'
    containerImage: controllerContainerImage
    environmentId: sharedRuntime.outputs.containerEnvironmentId
    registryServer: registry.outputs.loginServer
    appInsightsConnectionString: sharedRuntime.outputs.appInsightsConnectionString
  }
}

module functions './modules/pipeline-worker-flex.bicep' = {
  name: 'pipeline-worker'
  scope: rg
  params: {
    location: location
    tags: tags
    functionAppName: 'func-aether-worker-dev-9edb'
    planName: 'func-aether-worker-dev-9edb'
    storageAccountName: storage.outputs.storageAccountName
    storageQueueServiceUri: storage.outputs.queueServiceUri
    deploymentContainerName: 'app-package'
    appInsightsConnectionString: sharedRuntime.outputs.appInsightsConnectionString
    apiOrigin: apiOrigin
    runnerOrigin: runnerOrigin
    cloudflareAccessClientId: cloudflareAccessClientId
    cloudflareAccessClientSecret: cloudflareAccessClientSecret
    runnerHmacSecret: runnerHmacSecret
  }
}

module runner './modules/validation-runner-vm.bicep' = {
  name: 'validation-runner'
  scope: rg
  params: {
    location: location
    tags: tags
    vmName: 'vm-aether-runner-dev-9edb'
    diskName: 'disk-aether-runner-dev-9edb'
    networkInterfaceName: 'vm-aether-runner-dev-9edb'
    subnetId: network.outputs.runnerSubnetId
    acrName: 'craetherdev9edb'
    acrLoginServer: registry.outputs.loginServer
    runnerImage: '${registry.outputs.loginServer}/aether-validation-runner:latest'
    cloudflareTunnelToken: cloudflareTunnelToken
    runnerHmacSecret: runnerHmacSecret
    sshPublicKey: sshPublicKey
  }
}

module aetherWeb './modules/swa-aether-web.bicep' = {
  name: 'swa-aether-web'
  scope: rg
  params: {
    location: location
    tags: tags
    staticWebAppName: 'swa-aether-app-dev-9edb'
  }
}

module web './modules/swa-web.bicep' = {
  name: 'swa-web'
  scope: rg
  params: {
    location: location
    tags: tags
    staticWebAppName: 'swa-aether-web-dev-9edb'
  }
}

module quantumLab './modules/swa-quantum-light-lab.bicep' = {
  name: 'swa-quantum-light-lab'
  scope: rg
  params: {
    location: location
    tags: tags
    staticWebAppName: 'swa-quantum-lab-dev-9edb'
  }
}

module roleAssignments './modules/role-assignments.bicep' = {
  name: 'role-assignments'
  scope: rg
  params: {
    registryName: 'craetherdev9edb'
    storageAccountName: storage.outputs.storageAccountName
    apiPrincipalId: api.outputs.principalId
    controllerPrincipalId: controller.outputs.principalId
    functionPrincipalId: functions.outputs.principalId
    runnerPrincipalId: runner.outputs.principalId
  }
}

output resourceGroupName string = rg.name
output apiOrigin string = apiOrigin
output apiBaseUrl string = '${apiOrigin}/api'
output frontendAetherWebApiBase string = '${apiOrigin}/api'
output frontendWebApiBase string = '${apiOrigin}/api'
output apiCorsOrigins array = frontendOrigins
output validationRunnerUrl string = runnerOrigin
output aetherWebStaticHostname string = aetherWeb.outputs.defaultHostname
output webStaticHostname string = web.outputs.defaultHostname
output quantumLabStaticHostname string = quantumLab.outputs.defaultHostname
