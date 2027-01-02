import { describe, expect, test } from "bun:test";

import { buildCommentBodies } from "./renovate-release-notes-comments.mjs";
import { createReleaseNotesSections } from "./renovate-release-notes-lib.mjs";
import { collectionResult } from "./renovate-release-notes-test-fixtures.js";

describe("buildCommentBodies", () => {
  test("splits long output into marked comments", () => {
    const comments = buildCommentBodies(["a".repeat(80), "b".repeat(80)], {
      maxCommentChars: 180,
    });

    expect(comments).toHaveLength(2);
    expect(comments[0]).toStartWith(
      "<!-- renovate-release-notes-comment:v1 part=1 total=2 -->",
    );
    expect(comments[1]).toStartWith(
      "<!-- renovate-release-notes-comment:v1 part=2 total=2 -->",
    );
    expect(comments.every((comment) => comment.length <= 180)).toBe(true);
  });

  test("preserves large skipped package lists across chunks", () => {
    const results = Array.from({ length: 20 }, (_, index) =>
      collectionResult(
        {
          packageName: `crate:package-${index}`,
          sourceUrl: `https://crates.io/crates/package-${index}`,
        },
        "non-github",
      ),
    );
    const comments = buildCommentBodies(
      createReleaseNotesSections(results, { maxSectionChars: 1000 }),
      { maxCommentChars: 300 },
    );
    expect(comments.every((comment) => comment.length <= 300)).toBe(true);
    expect(comments.join("\n").match(/crate:package-\d+/g)).toEqual(
      results.map(({ update }) => update.packageName),
    );
  });

  test("rejects an oversized section instead of truncating output", () => {
    expect(() =>
      buildCommentBodies(["x".repeat(200)], { maxCommentChars: 150 }),
    ).toThrow("section exceeds GitHub comment size limit");
  });
});
