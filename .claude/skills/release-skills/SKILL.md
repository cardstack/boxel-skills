---
name: release-skills
description: Release this repository's skills end to end — bump the Codex manifest version, run the Release workflow, publish the draft it makes, and move the boxel-skills pin in cardstack/boxel so Claude Code and Codex users get the release. No single workflow does all four; this skill walks each step, says which ones need a person, and checks that each one landed. Use when asked to release, cut, tag or ship the skills, to "run the release action", to get the latest skills into boxel or boxel-cli, or to bump or move the boxel-skills pin.
---

# Release the skills

A release reaches three audiences, and each one picks it up from a different place:

| Audience | Reads | Gets the release when |
|---|---|---|
| The in-app AI assistant | the production skills realm (`https://app.boxel.ai/skills/`) | the GitHub release is **published** (`sync-to-workspace.yml` runs on `release: published`) |
| Claude Code users (the `boxel-skills` plugin, a dependency of `boxel-cli`) | the tag pinned in cardstack/boxel `.claude-plugin/marketplace.json` | the **pin PR in cardstack/boxel merges** |
| Codex users | the tag pinned in cardstack/boxel `.agents/plugins/marketplace.json`, keyed on `.codex-plugin/plugin.json`'s `version` | the same pin PR merges |

The boxel-cli npm package does not carry the skills, so no npm publish is involved. Merges to `main` here reach only the staging realm.

The release is four steps across two repositories. The `Release` workflow is step 2 only.

1. Bump `version` in `.codex-plugin/plugin.json` on `main` (a PR here).
2. Run the `Release` workflow, which drafts `v<version>` from `main`.
3. Publish the draft. This deploys to the production skills realm.
4. Move the pin in cardstack/boxel (a PR there).

The order is fixed. The workflow drafts from whatever `main` holds, so the bump merges first. The pin comes last because it names a tag, and a draft has no tag: boxel's tests clone the pinned tag.

## 0. Decide the version and check there is something to ship

```sh
REPO=cardstack/boxel-skills
git fetch origin --tags
LAST=$(git tag --list 'v*' --sort=-v:refname | head -1)
CURRENT=$(git show origin/main:.codex-plugin/plugin.json | jq -r .version)
echo "last tag $LAST, manifest $CURRENT"
git log --oneline "$LAST..origin/main"
```

- No commits since `$LAST`: there is nothing to release. Stop and say so.
- Manifest already ahead of `$LAST` (a bump merged without a release): skip step 1 and run the workflow.
- Otherwise the next version is a patch bump of `$CURRENT` (`0.1.24` → `0.1.25`) unless the person asks for another one.

## 1. Bump the Codex manifest version

`main` changes only through a PR. Change exactly one line, the `version` in `.codex-plugin/plugin.json`. `.claude-plugin/plugin.json` carries no version on purpose (Claude Code keys the plugin on the pinned commit), so don't add one.

```sh
V=0.1.25   # the new version, without the v
git switch -c "release-v$V" origin/main
jq --arg v "$V" '.version = $v' .codex-plugin/plugin.json > /tmp/codex-plugin.json \
  && mv /tmp/codex-plugin.json .codex-plugin/plugin.json
git diff   # one line changed
git commit -am "Set the Codex manifest version to $V for the v$V release"
git push -u origin "release-v$V"
gh pr create -R "$REPO" --base main \
  --title "Set the Codex manifest version to $V for the v$V release" \
  --body "Bumps the version so the Release workflow can draft v$V from main."
```

If `jq` reformats other lines, make the edit by hand instead: the diff should be the version line only.

Then wait for the PR to merge before step 2. CI here is `Validate plugin`. Don't merge it yourself unless the person tells you to.

## 2. Run the Release workflow

```sh
gh workflow run release.yml -R "$REPO" --ref main
# The run takes a few seconds to appear; list again if this picks up the previous one.
RUN=$(gh run list -R "$REPO" --workflow release.yml -L 1 --json databaseId --jq '.[0].databaseId')
gh run watch -R "$REPO" "$RUN" --exit-status
```

When it succeeds, the run summary links the draft. Find it with `gh release view "v$V" -R "$REPO" --json isDraft,url`.

When it fails:

- `v<version> already exists. Bump version on main first.` The bump from step 1 hasn't merged, or the version was already released. Check `main`'s manifest.
- `A release named v<version> already exists, maybe as a draft.` An earlier run left a draft. Publish that one (step 3) if it was drafted from the commit you want, or delete it with `gh release delete "v$V" -R "$REPO"` and run again.

Commits merged to `main` after step 1 are included too: the draft targets `main`'s HEAD when the workflow runs.

## 3. Publish the draft

**Publishing deploys the skills to production. Confirm with the person before you publish, even if they asked for the release as a whole.** Show them the draft URL and the commits going out (`git log --oneline "$LAST..v$V"` after fetching tags, or the draft's generated notes).

The workflow doesn't publish the draft itself: a release published with the workflow's `github.token` starts no other workflow, so the production sync would never run. A person publishes it from the release page, or you publish it with the person's own `gh` credentials, which do trigger workflows:

```sh
gh release edit "v$V" -R "$REPO" --draft=false --latest
```

Then check that both `release: published` workflows ran on the tag and passed:

```sh
gh run list -R "$REPO" --event release -L 4 \
  --json workflowName,headBranch,status,conclusion,url \
  --jq '.[] | "\(.workflowName) \(.headBranch) \(.status) \(.conclusion) \(.url)"'
```

- **Sync to Workspace** pushes `skills/` to the production realm. If it failed, the in-app assistant is still on the previous release. Read the logs (`gh run view <id> -R "$REPO" --log-failed`) and re-run it once the cause is fixed (`gh run rerun <id> -R "$REPO"`).
- **Check plugin version** fails if the tag doesn't match the manifest version. That can only happen with a release made by hand. Boxel refuses to pin such a release, so bump the version again and cut a new release rather than pinning this one.

## 4. Move the pin in cardstack/boxel

Until this merges, Claude Code and Codex users keep the old release. Work in a cardstack/boxel checkout, on a fresh branch from its `main`. **Read that repo's `AGENTS.md` and its PR skills before opening the PR** (`pr-privacy`, `evergreen-comments`, `pr-comment-attribution`, `pr-monitor`, plus `published-package-pr-title`). This skill doesn't repeat them.

Edit the `ref` of the `boxel-skills` entry in both files, and change nothing else:

- `.claude-plugin/marketplace.json` (Claude Code)
- `.agents/plugins/marketplace.json` (Codex)

```sh
git switch -c "bump-boxel-skills-v$V" origin/main
sed -i "s/\"ref\": \"$LAST\"/\"ref\": \"v$V\"/" \
  .claude-plugin/marketplace.json .agents/plugins/marketplace.json
git diff   # exactly two lines, one per file
```

The `sed` assumes the `boxel-skills` entry is the only one in each file that pins `$LAST`. Read the diff to confirm it changed those two lines and nothing else.

Run the gate locally before you push. It fetches the pinned tag and checks that both refs agree and that the tag's Codex manifest version equals the tag:

```sh
cd packages/boxel-cli
pnpm fetch:skills
pnpm vitest run tests/scripts/boxel-skills.test.ts
```

Nothing under `packages/boxel-cli/` changes, so the PR takes a plain title with no conventional-commit prefix, and no `plugin.json` version bump:

```sh
gh pr create -R cardstack/boxel --base main \
  --title "Pin boxel-skills to v$V" \
  --body "Claude Code and Codex users get the skills from the v$V release only once this pin moves. The release is published, and production's skills realm already syncs from it.

Release: https://github.com/cardstack/boxel-skills/releases/tag/v$V"
```

Add the attribution footer the session's instructions call for. Boxel CI re-runs the suites that read the pinned skills (the Software Factory and the skill suites) against the new tag. A failure there is a real incompatibility between the release and boxel `main`: fix it in a new boxel-skills release, or in boxel, rather than skipping the test.

## Done when

- `gh release view "v$V" -R cardstack/boxel-skills` shows a published release, and its Sync to Workspace and Check plugin version runs passed.
- The boxel pin PR is open with green CI and monitored, or merged. Report its link to the person.
