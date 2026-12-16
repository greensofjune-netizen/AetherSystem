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

## Generated agent bundle

The local `.github/agents/` bundle includes Microsoft-authored files identifying
an MIT license, but its complete upstream source and accompanying license notice
have not been verified. It is excluded from commits and source distributions
until its provenance and redistribution terms are reviewed. This exclusion does
not remove the local files.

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
