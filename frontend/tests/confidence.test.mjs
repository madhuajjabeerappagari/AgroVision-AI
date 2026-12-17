import test from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_LOW_CONFIDENCE_THRESHOLD,
  LOW_CONFIDENCE_MESSAGE,
  NORMAL_CONFIDENCE_MESSAGE,
  assessPredictionConfidence,
  formatPercent,
  parseSafePercentage,
  resolveConfidenceThreshold,
} from "../src/utils/confidence.js";

test("default threshold is 50%", () => {
  assert.equal(DEFAULT_LOW_CONFIDENCE_THRESHOLD, 50);
  assert.equal(resolveConfidenceThreshold(), 50);
});

test("flags confidence below 50% with exact warning message", () => {
  const low = assessPredictionConfidence(49.99);
  assert.equal(low.isValid, true);
  assert.equal(low.confidence, 49.99);
  assert.equal(low.threshold, 50);
  assert.equal(low.isLowConfidence, true);
  assert.equal(low.message, LOW_CONFIDENCE_MESSAGE);

  const zero = assessPredictionConfidence(0);
  assert.equal(zero.isValid, true);
  assert.equal(zero.isLowConfidence, true);
  assert.equal(zero.message, LOW_CONFIDENCE_MESSAGE);
});

test("treats 50% and above as normal verification status", () => {
  const boundary = assessPredictionConfidence(50);
  assert.equal(boundary.isValid, true);
  assert.equal(boundary.confidence, 50);
  assert.equal(boundary.isLowConfidence, false);
  assert.equal(boundary.message, NORMAL_CONFIDENCE_MESSAGE);

  const high = assessPredictionConfidence(88.4);
  assert.equal(high.isValid, true);
  assert.equal(high.isLowConfidence, false);
  assert.equal(high.message, NORMAL_CONFIDENCE_MESSAGE);
});

test("supports configurable override threshold", () => {
  const belowCustom = assessPredictionConfidence(64, 65);
  assert.equal(belowCustom.threshold, 65);
  assert.equal(belowCustom.isLowConfidence, true);
  assert.equal(belowCustom.message, LOW_CONFIDENCE_MESSAGE);

  const aboveCustom = assessPredictionConfidence(65, 65);
  assert.equal(aboveCustom.threshold, 65);
  assert.equal(aboveCustom.isLowConfidence, false);
  assert.equal(aboveCustom.message, NORMAL_CONFIDENCE_MESSAGE);
});

test("handles missing and invalid confidence values safely", () => {
  const invalidValues = [null, undefined, NaN, Infinity, -Infinity, "", "   ", "abc", -1, 101, true, false];
  for (const val of invalidValues) {
    assert.equal(parseSafePercentage(val), null);
    const res = assessPredictionConfidence(val);
    assert.equal(res.isValid, false);
    assert.equal(res.confidence, null);
    assert.equal(res.isLowConfidence, true);
    assert.equal(res.message, LOW_CONFIDENCE_MESSAGE);
    assert.equal(formatPercent(val), "Unavailable");
  }
});

test("formats valid percentages safely", () => {
  assert.equal(formatPercent(87.654, 2), "87.65%");
  assert.equal(formatPercent("42.1", 1), "42.1%");
});
