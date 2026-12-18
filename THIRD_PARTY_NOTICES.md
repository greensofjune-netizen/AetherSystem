# Third-party materials

The root [MIT license](./LICENSE) applies to original Aether Engine material.
It does not replace the licenses of dependencies, downloaded model weights,
or third-party materials.

## ISO 639-3 language registry

`src/aether_engine/world_languages_full.json` is derived from the ISO 639-3
code table published by SIL at
`https://iso639-3.sil.org/code_tables/download_tables`. The generated manifest
records the source URL and byte-level SHA-256 digest. The registry is reference
data, not original Aether material; review the source site's current terms and
attribution requirements before redistributing a frozen desktop application.

## Modern Web Guidance

The developer guidance under `.agents/skills/modern-web-guidance/` originates
from [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance).
When installed locally, its source is recorded in `skills-lock.json`.
The upstream repository supplies
the [Apache License 2.0](https://github.com/GoogleChrome/modern-web-guidance/blob/main/LICENSE).
A copy is retained alongside the guidance. Preserve that license and any
upstream notices when redistributing the guidance; it is not relicensed as MIT.
The guidance and its installation lock file are local developer tools, excluded
from the source-and-CLI release commit and Python distributions. The retained
local license is not a bundled dependency of Aether.

## Microsoft Azure agent materials

The Azure agent files under `.github/agents/azure-debug-generate/`,
`.github/agents/azure-debug-plan/`, `.github/agents/azure-deploy/`,
`.github/agents/azure-project-integrate/`, `.github/agents/azure-project-plan/`,
`.github/agents/azure-project-scaffold/`, `.github/agents/shared-references/`,
and `.github/agents/azure-deploy.agent.md` are adapted from
[microsoft/vscode-azureresourcegroups](https://github.com/microsoft/vscode-azureresourcegroups/tree/8243a07a5728974b85abb959bba051c2bacbabe9/resources/agents)
at commit `8243a07a5728974b85abb959bba051c2bacbabe9`. The upstream repository's
MIT license and Microsoft copyright notice are retained in
`.github/agents/LICENSE.md`. Aether-specific edits remain subject to the
upstream license terms. The local `.github/agents/task.agent.md` and `.version`
are not represented as upstream files.

## Dependencies, tools, and models

Python and JavaScript dependencies retain their own licenses. A core Aether
wheel does not bundle installed Python dependencies or model weights.
Before distributing a frozen desktop app, review and retain the licenses and
notices of every bundled dependency.

The Aether Web lockfile records MIT licenses for its direct runtime
dependencies, including Fluent UI, Motion, React, and React Router. Its direct
development dependencies include TypeScript under Apache-2.0; the other direct
development dependencies are recorded as MIT. These lockfile entries are a
starting point, not a substitute for reviewing the licenses and notices of
the exact transitive dependencies included in a distribution.

The optional separately installed [Piper runtime](https://github.com/OHF-Voice/piper1-gpl)
is GPL-3.0, not MIT. The [en_US-joe-medium model card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/joe/medium/MODEL_CARD)
and [en_US-kathleen-medium model card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/kathleen/medium/MODEL_CARD)
identify their training datasets as CC0. Check the exact runtime, model, and
transitive dependency terms before bundling or redistributing them.

Downloaded model weights have their own terms; verify the license of the exact
model and revision before redistributing it. The local `swiftly.pkg` installer
is an external Swift tool, not Aether software, and is excluded from Python
distributions. Do not treat the Aether MIT license as permission to redistribute
third-party installers, weights, or reference content.
