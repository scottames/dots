import { expect, test } from "bun:test";

import { createReleaseNotesSections } from "./renovate-release-notes-lib.mjs";
import {
  collectionResult,
  githubUpdate,
  renderedRelease,
} from "./renovate-release-notes-test-fixtures.js";

test("renders every release once in package and release order", () => {
  const results = [
    collectionResult(githubUpdate("one/repo", "1.3"), "range-found", [
      renderedRelease("one/repo", "1.3", "body-newest"),
      renderedRelease("one/repo", "1.2", "body-older"),
    ]),
    collectionResult(githubUpdate("two/repo", "2.0"), "target-only-found", [
      renderedRelease("two/repo", "2.0", "body-second"),
    ]),
  ];
  const rendered = createReleaseNotesSections(results, {
    maxSectionChars: 4000,
  }).join("\n");
  expect(rendered.match(/body-\w+/g)).toEqual([
    "body-newest",
    "body-older",
    "body-second",
  ]);
});

test("neutralizes mentions in imported titles and release notes", () => {
  const release = renderedRelease("cli/cli", "v2.95.0", "Thanks @octocat.");
  release.name = "Release for @everyone";
  const rendered = createReleaseNotesSections(
    [
      collectionResult(githubUpdate("cli/cli", "2.95.0"), "target-only-found", [
        release,
      ]),
    ],
    { maxSectionChars: 1000 },
  ).join("\n");

  expect(rendered).toContain("@&#8203;everyone");
  expect(rendered).toContain("@&#8203;octocat");
  expect(rendered).not.toMatch(/@everyone|@octocat/);
});

test("encodes compare URL versions before rendering markdown links", () => {
  const update = githubUpdate("cli/cli", "2.0.0)@octocat");
  update.fromVersion = "1.0.0)@octocat";
  const release = renderedRelease("cli/cli", "v2.0.0", "Notes");
  release.tagName = "v2.0.0)@octocat";
  const rendered = createReleaseNotesSections(
    [collectionResult(update, "target-only-found", [release])],
    { maxSectionChars: 1000 },
  ).join("\n");

  expect(rendered).toContain("compare/v1.0.0)%40octocat...v2.0.0)%40octocat");
});
