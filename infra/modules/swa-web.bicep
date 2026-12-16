param location string
param tags object
param staticWebAppName string

resource staticWebApp 'Microsoft.Web/staticSites@2025-03-01' = {
  name: staticWebAppName
  location: location
  tags: tags
  sku: {
    name: 'Standard'
    tier: 'Standard'
  }
  properties: {}
}

output defaultHostname string = staticWebApp.properties.defaultHostname
output apiBaseUrl string = 'https://api.aetherengineapi.com.co/api'
