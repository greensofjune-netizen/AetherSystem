param location string
param tags object
param appName string
param containerImage string
param environmentId string
param registryServer string
param postgresHost string
param storageQueueServiceUri string
param appInsightsConnectionString string
param cloudflareAccessTeamDomain string
param cloudflareAccessAudience string
param frontendOrigins string

var placeholderImage = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
var isPlaceholder = containerImage == placeholderImage
var appPort = 8000
var databaseUrl = 'postgresql+psycopg://${appName}@${postgresHost}:5432/aether?sslmode=verify-full&sslrootcert=/etc/ssl/certs/ca-certificates.crt'

resource api 'Microsoft.App/containerApps@2026-07-01' = {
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
        external: true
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
        maxReplicas: 3
      }
      containers: [
        {
          name: 'aether-api'
          image: containerImage
          resources: {
            cpu: any('0.5')
            memory: '1Gi'
          }
          env: [
            { name: 'PORT', value: string(appPort) }
            { name: 'ENVIRONMENT', value: 'production' }
            { name: 'AZURE_POSTGRESQL_USE_MANAGED_IDENTITY', value: 'true' }
            { name: 'DATABASE_URL', value: databaseUrl }
            { name: 'STORAGE_QUEUE_SERVICE_URI', value: storageQueueServiceUri }
            { name: 'AETHER_CORS_ORIGINS', value: frontendOrigins }
            { name: 'AETHER_REQUIRE_CLOUDFLARE_ACCESS', value: 'true' }
            { name: 'AETHER_CF_ACCESS_TEAM_DOMAIN', value: cloudflareAccessTeamDomain }
            { name: 'AETHER_CF_ACCESS_AUDIENCE', value: cloudflareAccessAudience }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
          ]
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: isPlaceholder ? '/' : '/api/health'
                port: isPlaceholder ? 80 : appPort
                scheme: 'HTTP'
              }
              initialDelaySeconds: 10
              periodSeconds: 30
            }
            {
              type: 'Readiness'
              httpGet: {
                path: isPlaceholder ? '/' : '/api/health'
                port: isPlaceholder ? 80 : appPort
                scheme: 'HTTP'
              }
              initialDelaySeconds: 5
              periodSeconds: 15
            }
          ]
        }
      ]
    }
  }
}

output principalId string = api.identity.principalId
output containerAppId string = api.id
output fqdn string = api.properties.configuration.ingress.fqdn
