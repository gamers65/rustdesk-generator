# RDESK_ITDISTR 1.5.5 for Windows x64

Modified 2026-12-26 by ITDISTR.RU. Based on RustDesk, copyright Purslane Tech Pte. Ltd. and contributors. Distributed under [GNU AGPL v3](https://github.com/rustdesk/rustdesk/blob/c8fcee54fa301850cbe22190e0c2dc38ba4f67bf/LICENCE), without warranty.

* [RustDesk source tree and pinned submodules](https://github.com/rustdesk/rustdesk/tree/c8fcee54fa301850cbe22190e0c2dc38ba4f67bf). Clone with git clone --recursive --branch 1.5.5 https://github.com/rustdesk/rustdesk.git
* [Windows build and source changes](.github/workflows/windows-x86_64.yml), [branding and About screen code](.github/scripts/windows-branding.py), [Flutter bridge](.github/workflows/bridge.yml), [configuration loader](.github/scripts/fetch-custom-config.sh).
* Clone this generator at the revision in the address of this document. The Windows workflow specifies the toolchain, dependencies, source edits, build and packaging commands. Use your own RustDesk Console and signing key. Select Windows x86_64, app name RDESK_ITDISTR and either both directions or incoming only. For the latter, turn off installation and settings. Supply your server details and logo assets via Custom Clients. The distributed settings and images are in databk.txt and data/flutter_assets/assets in the unpacked distribution. No private signing keys are required to build your own version.

## SPP_RDESK
Select SPP_RDESK for the SPP edition. The Windows branding script selects the compact logo for incoming-only clients and the full logo for both bidirectional editions. The filename includes the profile. Artwork is under [.github/scripts/spp](.github/scripts/spp). No deployment credentials are required in this repository.
