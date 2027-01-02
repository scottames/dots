import { expect, test } from "bun:test";

import { runForPullRequest } from "./renovate-release-notes-comment.mjs";
import {
  rawGithubRelease,
  renovateMixedBody,
} from "./renovate-release-notes-test-fixtures.js";

test("skips non-Renovate PRs without fetching releases or writing comments", async () => {
  const calls = [];
  const api = {
    async get(path) {
      calls.push(path);
      return { user: { login: "octocat" }, body: renovateMixedBody };
    },
  };

  const result = await runForPullRequest(api, 123);
  expect(result.status).toBe("skipped");
  expect(calls).toEqual(["/pulls/123"]);
});

test("accounts for every package when the request budget runs out", async () => {
  const bodies = [];
  const api = {
    async get(path) {
      if (path === "/pulls/123") {
        return {
          user: { login: "renovate[bot]" },
          body: `${renovateMixedBody}| [missing](https://redirect.github.com/missing/release) | patch | \`1.0.0\` → \`1.0.1\` |
| [limited](https://redirect.github.com/limited/release) | patch | \`1.0.0\` → \`1.0.1\` |`,
        };
      }
      if (path.includes("/repos/cli/cli/")) {
        return rawGithubRelease({ tag_name: "2.95.0" });
      }
      throw Object.assign(new Error("not found"), { status: 404 });
    },
    async getAll() {
      return [];
    },
    async post(_path, { body }) {
      bodies.push(body);
    },
  };

  const { stats } = await runForPullRequest(api, 123, {
    maxReleaseRequests: 4,
  });
  expect(stats.outcomePackages).toEqual({
    "range-found": [],
    "target-only-found": ["aqua:cli/cli"],
    unavailable: ["missing"],
    "request-limited": ["limited"],
    "non-github": ["crate:serde", "no-link-package"],
  });
  const rendered = bodies.join("\n");
  for (const name of Object.values(stats.outcomePackages).flat()) {
    expect(rendered).toContain(name);
  }
});

test("preserves the release body across posted comments", async () => {
  const bodies = [];
  const release = rawGithubRelease({
    tag_name: "2.95.0",
    body: "αβγδεζηθικ".repeat(120),
  });
  const api = {
    async get(path) {
      return path === "/pulls/123"
        ? { user: { login: "renovate[bot]" }, body: renovateMixedBody }
        : release;
    },
    async getReleasePage() {
      return { releases: [release], link: null };
    },
    async getAll() {
      return [];
    },
    async post(_path, { body }) {
      bodies.push(body);
    },
  };

  await runForPullRequest(api, 123, { maxCommentChars: 500 });
  expect(bodies.every((body) => body.length <= 500)).toBe(true);
  expect(
    bodies
      .join("")
      .match(/\p{Script=Greek}+/gu)
      .join(""),
  ).toBe(release.body);
});
