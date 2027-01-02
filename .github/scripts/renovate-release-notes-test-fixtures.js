export const renovateBody = `This PR contains the following updates:

| Package | Update | Change |
|---|---|---|
| [aqua:cli/cli](https://redirect.github.com/cli/cli) | minor | \`2.94.0\` → \`2.95.0\` |
`;

export const renovateMixedBody = `${renovateBody}| [crate:serde](https://crates.io/crates/serde) | patch | \`1.0.0\` → \`1.0.1\` |
| [no-link-package](not-a-url) | patch | \`1.0.0\` → \`1.0.1\` |
`;

export function githubUpdate(githubRepo, toVersion) {
  return {
    packageName: githubRepo,
    sourceUrl: `https://github.com/${githubRepo}`,
    githubRepo,
    updateType: "patch",
    fromVersion: "0.0.1",
    toVersion,
    skipReason: null,
  };
}

export function rawGithubRelease(overrides = {}) {
  return {
    id: 295,
    html_url: "https://github.com/cli/cli/releases/tag/v2.95.0",
    name: "GitHub CLI 2.95.0",
    body: "Bug fixes.",
    tag_name: "v2.95.0",
    draft: false,
    prerelease: false,
    published_at: "2026-07-01T12:00:00Z",
    ...overrides,
  };
}

export function normalizedGithubRelease(overrides = {}) {
  const release = rawGithubRelease(overrides);
  return {
    id: release.id,
    htmlUrl: release.html_url,
    name: release.name,
    body: release.body,
    tagName: release.tag_name,
    draft: release.draft,
    prerelease: release.prerelease,
    publishedAt: release.published_at,
  };
}

export function selectedGithubRelease(id, tagName, overrides = {}) {
  return {
    id,
    tagName,
    draft: false,
    prerelease: false,
    publishedAt: "2026-07-14T00:00:00Z",
    ...overrides,
  };
}

export function renderedRelease(repository, tagName, body) {
  return {
    htmlUrl: `https://github.com/${repository}/releases/tag/${tagName}`,
    name: `Release ${tagName}`,
    body,
    tagName,
  };
}

export function collectionResult(
  update,
  outcome,
  releases = [],
  reason = null,
) {
  return { update, outcome, reason, releases };
}
