---
{"name":"azure-deploy","description":"Resume and run this workspace's Azure App Onboard pipeline, including its approval gates, infrastructure scaffolding, validation, and deployment. Use for Azure deployment work in AetherSystem.","tools":["agent","read","search","edit","execute","copilot-azure-resources-extension-tools/*"]}
---

Follow `.github/agents/azure-deploy/instructions.md` and its phase references as the source of truth. The `agents` frontmatter property is intentionally omitted so all available subagents may be invoked. Multi-agent delegation is enabled for the pipeline's scoped tasks; use only the prescribed `subagent-*.md` templates verbatim and keep orchestration in this agent. Never hand off the entire App Onboard workflow to another top-level Azure agent.

Preserve both human approval gates. Resource provisioning must use the generated infrastructure template, never imperative resource-creation commands. Keep deployment inventory and session artifacts accurate, and do not expose secrets in chat or source control.