param location string
param tags object
param vnetName string
param natGatewayName string
param publicIpName string
param networkSecurityGroupName string

resource runnerNsg 'Microsoft.Network/networkSecurityGroups@2026-05-01' = {
  name: networkSecurityGroupName
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'DenyInternetInbound'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Deny'
          protocol: '*'
          sourcePortRange: '*'
          destinationPortRange: '*'
          sourceAddressPrefix: 'Internet'
          destinationAddressPrefix: '*'
        }
      }
    ]
  }
}

resource natPublicIp 'Microsoft.Network/publicIPAddresses@2026-05-01' = {
  name: publicIpName
  location: location
  tags: tags
  sku: {
    name: 'Standard'
  }
  properties: {
    publicIPAllocationMethod: 'Static'
    publicIPAddressVersion: 'IPv4'
  }
}

resource natGateway 'Microsoft.Network/natGateways@2026-05-01' = {
  name: natGatewayName
  location: location
  tags: tags
  sku: {
    name: 'Standard'
  }
  properties: {
    idleTimeoutInMinutes: 10
    publicIpAddresses: [
      {
        id: natPublicIp.id
      }
    ]
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2026-05-01' = {
  name: vnetName
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [ '10.42.0.0/16' ]
    }
    subnets: [
      {
        name: 'snet-runner'
        properties: {
          addressPrefix: '10.42.1.0/24'
          networkSecurityGroup: {
            id: runnerNsg.id
          }
          natGateway: {
            id: natGateway.id
          }
        }
      }
    ]
  }
}

output runnerSubnetId string = vnet.properties.subnets[0].id
output vnetId string = vnet.id
