# Implementation Contract

Date: 2026-09-09 | Agent: Cody | Status: Verified package; live assignments recorded separately

## Authorization And Scope

Jack authorized building this skill in ZedBiz44/z-files-folders-Skill, creating its SOP in the specified Skills database, and testing on Rocky, Terry, and Harry. Apply Get-er-Done within that scope. Test Rocky before deploying to the other two. Jack subsequently explicitly assigned Rocky to organize ZVIM-LightningWP, Terry to organize ZVIM-LightningSM, and Harry to organize ZVIM-LightningLI. Those existing project roots are the approved live-content boundaries. No wider fleet rollout, map edits, storage redesign, or authentication changes are part of this release.

## Design

On 2026-09-16 Jack authorized further skill revisions and fresh folder selection across existing shared drives for Rocky, Terry and Harry. Require four successful independent cleanups per agent. Use distinct populated folders, preserve access and originals, and avoid overlapping assignments. Ask the executing agent why each failed attempt failed, improve the reusable skill and test fresh work. Previously corrected projects do not count. The independent completion test replaces intermediate reviewer coaching with agent self-review followed by independent final review. Start the revision on Rocky before expanding. Track attempts and failures in issue #4; no claim of independent reliability until live results meet the target.

Risk level: Operational. This release first tested synthetic samples, then organized the three explicitly assigned venture folders through each agent's existing approved tools. It does not authorize sensitive-data migrations, permission changes, production configuration changes, or paid services. Sensitive items with uncertain access stop for review. Jack's original instruction explicitly approves all three named test targets after the first successful test.

The current upstream developer skill at commit 3e3629942bd29e0e1423856d933e4dd13a300301 was read. OpenClaw's live built-in Skill Creator was read at `/home/openclaw/.npm-global/lib/node_modules/openclaw/skills/skill-creator/SKILL.md`; its repository-owned source workflow and validator apply.

The skill owns business placement and naming decisions. Existing Drive tools own API execution, authentication, boundary enforcement, and private receipts. Existing knowledge-routing and publishing skills own knowledge-page placement and Notion writing. This avoids a second Drive implementation or static folder map.

Use the live folder map for destinations and the live guide for procedure. A companion's generic spaced filename example does not override the specifically assigned guide. Companion account/boundary requirements remain intact. Source retention overrides a generic direct-move/delete recipe during migration.

## Initial Source Review

Both requested pages were fetched in full on 2026-09-09. The map includes an inline Z-Knowledge-Key-Folders database. Its prose contains disagreements: ZEPP-Purchased-Products versus ZETP-Tools-Products; multiple ZZVA full names; and Z-Core Ventures versus Z-Core-Ventures. These are source ambiguities, not permission to rewrite the pages. Inspect relevant records and live destinations; hold unresolved items while clear work continues.

The repository was empty at initial inspection. Existing overlapping skills checked: z-drive-gog and z-knowledge-routing. The developer skill was read locally and its source repository fetched for currency.

## Validation And Rollback

- Run the Z AI Skill Developer structural validator against a staging directory named z-files-folders.
- Inspect all links, templates, permissions, and trust boundaries. The runtime package contains SKILL.md, two references, the batch log template, saved-plan and completion-manifest examples, and five standard-library Python helpers. Before any Drive write, the completion checker must validate the actual saved per-file plan with `--plan-only`. After organization, both checkers must pass against complete inventories and actual inspection/retention evidence. The checkers read private JSON only; they make no network calls or file changes and cannot establish that content judgments are correct. No credentials are packaged. Authoring scripts, tests and reports stay outside the runtime package.
- Confirm OpenClaw discovers the committed package, then test fresh sessions with positive, paraphrased, boundary, and negative requests.
- Start with synthetic tests; after the explicit project assignments, perform bounded live organization within those verified roots. Preserve sources and existing permissions. Read back actual content and IDs.
- Record source commit, hashes, agent sessions, live outcomes, and any failed check in a separate pilot report.
- Install only the committed runtime files. Before replacing an existing installation, preserve it outside the skill root. Roll back by restoring that directory; for a first installation, relocate the new directory outside the skill root. Confirm skill discovery again. Do not restart gateways unless fresh-session discovery requires it.
