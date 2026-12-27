# Z Files Folders

ZedBiz's operating skill for placing, naming, organizing, and verifying business files against the live Notion folder map and Files & Folders Guide.

## Maintained Notion SOP

- [z-files-folders — Files and Folders SOP](https://app.notion.com/p/3d6a3e33d581811193fcff5acbae5253)

Notion maintains the operating SOP; this repository maintains the skill files and supporting resources. Read the complete current skill folder, including the references required by the task. GitHub publication does not prove installation or a live runtime test.


## Use And Install

Read the authoritative [SKILL.md](SKILL.md). When to use: ZedBiz file placement, naming, organization, and migration. Do not use for server maintenance or unrelated content work.

Validate with the current Z AI Skill Developer validator using `--repository`, then run `python scripts/build_package.py` and validate `dist/z-files-folders/`. Install only that package in the executing agent's verified workspace skill root. Do not deploy this repository's `docs/` or tests as runtime instructions. Never store secrets in the package. Existing assignment approval covers routine scoped actions; out-of-scope actions need approval.

This skill supplies procedure, not credentials, Google Drive connectivity, a filesystem service, or continuous synchronization. OpenClaw file operations use the existing `z-drive-gog` skill and approved private account/root configuration. It does not change that configuration.

## Sources And Ownership

- Publisher: ZedBiz. Original organization-specific work; no third-party runtime code or dependencies.
- [Folder map](https://www.notion.so/386a3e33d58180ea96fbc50b60102fe2)
- [Files & Folders Guide](https://www.notion.so/3a9a3e33d58180548f4af69e804dcdfc)
- [Implementation and validation contract](docs/implementation.md)
- [Behavior test prompts](tests/prompts.md)

The live Notion sources own the map and policy. This repository owns the executable skill. No new license or third-party publication rights are implied.

## Verification

Use [behavior test prompts](tests/prompts.md) and retain actual named-agent results. A local copy test does not establish Google Drive access.

- [Operational SOP in Notion](https://www.notion.so/3d6a3e33d581811193fcff5acbae5253)
- [Three-agent build and verification issue](https://github.com/ZedBiz44/z-files-folders-Skill/issues/1)

The runtime package is one SKILL.md, two references (worked cases and script usage), five dependency-free, read-only Python helpers and their examples. The inventory checker finds active exact duplicates, missing binary checksums and excessive full paths. The cross-inventory duplicate check compares several assignments and shared-assets folders by checksum, so identical files under different names are caught. The storage policy answers the five save questions and maps each file's role, such as inspection file, voice test, approved web version or graphic used in a video, to its folder. The batch log builder turns the saved plan plus the before and after inventories into the batch log, a report with errors, outstanding decisions and duplicate groups, and a draft completion manifest. The completion gate checks per-file inspection records, every original's retention, active-content mappings, verified ancestry and a plan saved before writes. Evidence must come from real tool results; neither checker proves classification or replaces independent review. Run `python -m unittest discover -s tests` for the regression tests.

The [four-successes-per-agent test](https://github.com/ZedBiz44/z-files-folders-Skill/issues/4) tracks the current reliability work. Earlier results corrected by a reviewer are not independent passes. Consult that issue for the current score and release evidence.

- [Independent quality repair and final verification](docs/2026-09-09-quality-repair.md)
