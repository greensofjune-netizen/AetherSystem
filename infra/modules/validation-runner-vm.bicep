param location string
param tags object
param vmName string
param diskName string
param networkInterfaceName string
param subnetId string
param acrName string
param acrLoginServer string
param runnerImage string
@secure()
param cloudflareTunnelToken string
@secure()
param runnerHmacSecret string
param sshPublicKey string
param adminUsername string = 'aetheradmin'

resource networkInterface 'Microsoft.Network/networkInterfaces@2026-05-01' = {
  name: networkInterfaceName
  location: location
  tags: tags
  properties: {
    ipConfigurations: [
      {
        name: 'runner-ipconfig'
        properties: {
          privateIPAllocationMethod: 'Dynamic'
          privateIPAddressVersion: 'IPv4'
          subnet: {
            id: subnetId
          }
        }
      }
    ]
  }
}

var bootstrapScriptTemplate = '''
#!/bin/bash
set -eu
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y ca-certificates curl docker.io
systemctl enable --now docker
curl -fsSL https://aka.ms/InstallAzureCLIDeb | bash
curl -fsSL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o /tmp/cloudflared.deb
dpkg -i /tmp/cloudflared.deb
cloudflared service install '__CLOUDFLARE_TUNNEL_TOKEN__'
install -d -m 0700 /var/lib/aether/sandboxes
printf '%s' '__RUNNER_HMAC_SECRET__' > /etc/aether-runner-secret
chmod 0600 /etc/aether-runner-secret
cat > /usr/local/sbin/start-aether-validation-runner <<'SCRIPT'
#!/bin/bash
set -eu
az login --identity --allow-no-subscriptions --output none
az acr login --name '__ACR_NAME__'
exec docker run --rm --pull always --name aether-validation-runner --network host --volume /var/run/docker.sock:/var/run/docker.sock --volume /var/lib/aether/sandboxes:/var/lib/aether/sandboxes --env AETHER_VALIDATION_RUNNER_ENVIRONMENT=cloudflare-tunnel --env AETHER_VALIDATION_RUNNER_ALLOW_HTTP=true --env "AETHER_VALIDATION_RUNNER_SECRET=$(cat /etc/aether-runner-secret)" --env AETHER_SANDBOX_ROOT=/var/lib/aether/sandboxes '__RUNNER_IMAGE__'
SCRIPT
chmod 0700 /usr/local/sbin/start-aether-validation-runner
cat > /etc/systemd/system/aether-validation-runner.service <<'UNIT'
[Unit]
After=docker.service
Requires=docker.service

[Service]
Type=simple
Restart=always
RestartSec=30
ExecStart=/usr/local/sbin/start-aether-validation-runner
ExecStop=/usr/bin/docker stop aether-validation-runner

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable aether-validation-runner.service
systemctl start aether-validation-runner.service || true
'''
var bootstrapScriptWithTunnel = replace(bootstrapScriptTemplate, '__CLOUDFLARE_TUNNEL_TOKEN__', cloudflareTunnelToken)
var bootstrapScriptWithSecret = replace(bootstrapScriptWithTunnel, '__RUNNER_HMAC_SECRET__', runnerHmacSecret)
var bootstrapScriptWithRegistry = replace(bootstrapScriptWithSecret, '__ACR_NAME__', acrName)
var bootstrapScript = replace(bootstrapScriptWithRegistry, '__RUNNER_IMAGE__', runnerImage)

resource runner 'Microsoft.Compute/virtualMachines@2026-04-01' = {
  name: vmName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    hardwareProfile: {
      vmSize: 'Standard_B2s'
    }
    storageProfile: {
      imageReference: {
        publisher: 'Canonical'
        offer: 'ubuntu-24_04-lts'
        sku: 'server'
        version: 'latest'
      }
      osDisk: {
        name: diskName
        createOption: 'FromImage'
        caching: 'ReadWrite'
        diskSizeGB: 32
        managedDisk: {
          storageAccountType: 'StandardSSD_LRS'
        }
      }
    }
    osProfile: {
      computerName: vmName
      adminUsername: adminUsername
      linuxConfiguration: {
        disablePasswordAuthentication: true
        ssh: {
          publicKeys: [
            {
              path: '/home/aetheradmin/.ssh/authorized_keys'
              keyData: sshPublicKey
            }
          ]
        }
      }
    }
    networkProfile: {
      networkInterfaces: [
        {
          id: networkInterface.id
          properties: {
            primary: true
          }
        }
      ]
    }
    diagnosticsProfile: {
      bootDiagnostics: {
        enabled: true
      }
    }
  }
}

resource runnerBootstrap 'Microsoft.Compute/virtualMachines/extensions@2026-04-01' = {
  parent: runner
  name: 'runner-bootstrap'
  location: location
  tags: tags
  properties: {
    publisher: 'Microsoft.Azure.Extensions'
    type: 'CustomScript'
    typeHandlerVersion: '2.1'
    autoUpgradeMinorVersion: true
    settings: {}
    protectedSettings: {
      script: base64(bootstrapScript)
    }
  }
}

output principalId string = runner.identity.principalId
output vmId string = runner.id
output privateIp string = networkInterface.properties.ipConfigurations[0].properties.privateIPAddress
output acrLoginServer string = acrLoginServer
output acrName string = acrName
