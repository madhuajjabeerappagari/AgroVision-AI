export const DEFAULT_LOW_CONFIDENCE_THRESHOLD = 50;

export const LOW_CONFIDENCE_MESSAGE =
  "Low Confidence Prediction – The AI is not sufficiently confident about this result. Please upload a clearer leaf image or verify the result with an expert.";

export const NORMAL_CONFIDENCE_MESSAGE =
  "Prediction generated – Please verify the result.";

/**
 * Safely parse a numeric percentage in [0, 100]. Returns null if missing or invalid.
 */
export function parseSafePercentage(value) {
  if (value === null || value === undefined || typeof value === "boolean") {
    return null;
  }
  if (typeof value === "string" && value.trim() === "") {
    return null;
  }
  const num = Number(value);
  if (!Number.isFinite(num) || num < 0 || num > 100) {
    return null;
  }
  return num;
}

/**
 * Format a percentage safely without throwing on null, NaN, or non-numeric values.
 */
export function formatPercent(value, decimals = 2) {
  const parsed = parseSafePercentage(value);
  if (parsed === null) {
    return "Unavailable";
  }
  return `${parsed.toFixed(decimals)}%`;
}

/**
 * Resolve configurable threshold from backend record, Vite env, or default (50%).
 */
export function resolveConfidenceThreshold(overrideThreshold) {
  const envRaw =
    typeof import.meta !== "undefined" && import.meta.env
      ? import.meta.env.VITE_LOW_CONFIDENCE_THRESHOLD
      : undefined;

  const candidate =
    overrideThreshold !== undefined && overrideThreshold !== null
      ? overrideThreshold
      : envRaw !== undefined && envRaw !== ""
      ? envRaw
      : DEFAULT_LOW_CONFIDENCE_THRESHOLD;

  const parsed = parseSafePercentage(candidate);
  return parsed === null ? DEFAULT_LOW_CONFIDENCE_THRESHOLD : parsed;
}

/**
 * Evaluate prediction confidence against the configurable threshold.
 */
export function assessPredictionConfidence(rawConfidence, overrideThreshold) {
  const threshold = resolveConfidenceThreshold(overrideThreshold);
  const confidence = parseSafePercentage(rawConfidence);
  const isValid = confidence !== null;
  const isLowConfidence = !isValid || confidence < threshold;

  return {
    isValid,
    confidence,
    threshold,
    isLowConfidence,
    message: isLowConfidence ? LOW_CONFIDENCE_MESSAGE : NORMAL_CONFIDENCE_MESSAGE,
  };
}
