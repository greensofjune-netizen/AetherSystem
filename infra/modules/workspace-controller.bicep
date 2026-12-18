param location string
param tags object
param appName string
param containerImage string
param environmentId string
param registryServer string
param appInsightsConnectionString string

var placeholderImage = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
var isPlaceholder = containerImage == placeholderImage
var appPort = 8000

resource controller 'Microsoft.App/containerApps@2026-07-01' = {
  name: appName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: environmentId
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: isPlaceholder ? 80 : appPort
        transport: 'auto'
        allowInsecure: false
      }
      registries: isPlaceholder ? [] : [
        {
          server: registryServer
          identity: 'system'
        }
      ]
      secrets: []
    }
    template: {
      scale: {
        minReplicas: 0
        maxReplicas: 2
      }
      containers: [
        {
          name: 'workspace-controller'
          image: containerImage
          resources: {
            cpu: any('0.25')
            memory: '0.5Gi'
          }
          env: [
            { name: 'PORT', value: string(appPort) }
            { name: 'ENVIRONMENT', value: 'production' }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
          ]
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: isPlaceholder ? '/' : '/health'
                port: isPlaceholder ? 80 : appPort
                scheme: 'HTTP'
              }
              initialDelaySeconds: 10
              periodSeconds: 30
            }
          ]
        }
      ]
    }
  }
}

output principalId string = controller.identity.principalId
output containerAppId string = controller.id
