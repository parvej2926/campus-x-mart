import test from "node:test";
import assert from "node:assert/strict";
import { suggestCategory, suggestCategoryByKeywords } from "./categorySuggestion.js";

test("predicts a category on-device with TensorFlow.js", async () => {
  const suggestion = await suggestCategory("Used CSE textbook with lecture notes");
  assert.equal(suggestion.category, "Books");
  assert.equal(suggestion.source, "tensorflow-js");
  assert.ok(suggestion.confidence >= 0.55);
});

test("learns a category from trained vocabulary beyond exact rule keywords", async () => {
  const suggestion = await suggestCategory("portable computer");
  assert.equal(suggestion.category, "Electronics");
  assert.equal(suggestion.source, "tensorflow-js");
});

test("uses whole-word keyword matching as a fallback", () => {
  const suggestion = suggestCategoryByKeywords("Used CSE textbook with lecture notes");
  assert.equal(suggestion.category, "Books");
  assert.deepEqual(suggestion.matchedKeywords, ["textbook", "notes"]);
  assert.equal(suggestion.source, "keyword-fallback");
});

test("does not match keyword fragments inside unrelated words", async () => {
  assert.equal(await suggestCategory("phonecase for campus"), null);
  assert.equal(suggestCategoryByKeywords("phonecase for campus"), null);
});

test("returns no suggestion when there are no known category terms", async () => {
  assert.equal(await suggestCategory("A lovely campus-market keepsake"), null);
});

test("resolves keyword fallback ties in a stable order", () => {
  assert.equal(suggestCategoryByKeywords("Book chair").category, "Books");
});
