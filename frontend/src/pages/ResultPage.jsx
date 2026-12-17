import React, { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  FileDown,
  ShieldAlert,
  Sprout,
  Stethoscope,
} from "lucide-react";
import VoiceReader from "../components/VoiceReader";
import { useApp } from "../context/AppContext";
import { useLanguage } from "../context/LanguageContext";
import { api, apiUrl } from "../services/api";
import { assessPredictionConfidence, formatPercent, parseSafePercentage } from "../utils/confidence";

export default function ResultPage() {
  const { id } = useParams();
  const location = useLocation();
  const { latestResult } = useApp();
  const { t } = useLanguage();

  const [data, setData] = useState(location.state?.result || (id ? null : latestResult));
  const [loading, setLoading] = useState(Boolean(id && !location.state?.result));
  const [viewMode, setViewMode] = useState("gradcam"); // original | gradcam | mask
  const [error, setError] = useState("");

  useEffect(() => {
    if (id && !location.state?.result) {
      setLoading(true);
      api
        .getHistoryDetail(id)
        .then(setData)
        .catch((e) => setError(e.message || "Could not load detection result."))
        .finally(() => setLoading(false));
    }
  }, [id, location.state]);

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 text-center text-sm font-semibold text-forest-800">
        Loading diagnostic report...
      </div>
    );
  }

  if (error || !data?.record) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <p className="text-base font-bold text-slate-700">{error || "No detection result selected yet."}</p>
        <Link to="/detect" className="agro-btn-primary mt-5">
          {t("navDetect")}
        </Link>
      </div>
    );
  }

  const { record, severity_breakdown: sev, disease_info: disease, treatment_info: treatment } = data;
  const confAssessment = assessPredictionConfidence(record.confidence, record.confidence_threshold);
  const safeSeverityScore = parseSafePercentage(record.severity_score);

  const localizedSeverity =
    record.severity_level === "High"
      ? t("severityHigh")
      : record.severity_level === "Medium"
      ? t("severityMedium")
      : t("severityLow");

  const severityBadgeColor =
    record.severity_level === "High"
      ? "bg-red-100 text-red-800 border-red-300"
      : record.severity_level === "Medium"
      ? "bg-harvest-100 text-harvest-600 border-harvest-300"
      : "bg-forest-100 text-forest-800 border-forest-300";

  const activeImageSrc = apiUrl(
    viewMode === "mask" && record.severity_mask_url
      ? record.severity_mask_url
      : viewMode === "gradcam" && record.gradcam_url
      ? record.gradcam_url
      : record.image_url
  );

  const healthyPct =
    parseSafePercentage(sev?.healthy_tissue_percent) ??
    (record.is_healthy ? 100 : safeSeverityScore !== null ? Math.max(0, 100 - safeSeverityScore) : 0);
  const chlorosisPct = parseSafePercentage(sev?.chlorosis_percent) ?? 0;
  const necrosisPct = parseSafePercentage(sev?.necrosis_percent) ?? (record.is_healthy ? 0 : safeSeverityScore ?? 0);
  const gradcamFocusPct = parseSafePercentage(sev?.gradcam_focus_percent) ?? 0;
  const urgencyWindow = sev?.urgency_window || (record.is_healthy ? "Routine Monitoring" : "Inspect & Confirm Locally");

  const speechText = [
    confAssessment.message,
    `Crop: ${record.predicted_crop}.`,
    `Top candidate: ${record.predicted_disease}.`,
    `Status: ${record.is_healthy ? t("healthyPlant") : t("infectedPlant")}.`,
    `AI Confidence: ${formatPercent(record.confidence)}.`,
    `${t("severityLabel")}: ${localizedSeverity} (${formatPercent(record.severity_score, 1)}).`,
    disease ? `Symptoms: ${disease.visual_symptoms}.` : "",
    treatment ? `Non-chemical management: ${treatment.non_chemical_management}.` : "",
    treatment ? `Organic options: ${treatment.organic_options}.` : "",
    t("disclaimerBody"),
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/detect" className="inline-flex items-center gap-1.5 text-sm font-bold text-forest-800 hover:underline">
          <ArrowLeft className="h-4 w-4" /> {t("scanAnother")}
        </Link>
        <div className="flex flex-wrap items-center gap-2.5">
          <VoiceReader text={speechText} />
          <a
            href={apiUrl(`/api/history/${record.id}/pdf`)}
            target="_blank"
            rel="noreferrer"
            className="agro-btn-primary py-2 text-xs"
          >
            <FileDown className="h-4 w-4" /> {t("downloadPdf")}
          </a>
        </div>
      </div>

      {/* Confidence Warning / Status Banner */}
      <div
        role="status"
        className={`rounded-2xl border p-4 sm:p-5 ${
          confAssessment.isLowConfidence
            ? "border-harvest-400 bg-harvest-100 text-forest-950 shadow-sm"
            : "border-forest-200 bg-forest-50 text-forest-900"
        }`}
      >
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            {confAssessment.isLowConfidence ? (
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-harvest-600" />
            ) : (
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-forest-700" />
            )}
            <div>
              <p className="text-sm font-extrabold">{confAssessment.message}</p>
              <p className="mt-0.5 text-xs text-slate-700">
                {t("aiModelConfidence")}: <strong>{formatPercent(record.confidence)}</strong>{" "}
                (threshold: {confAssessment.threshold}%) • {t("visualLeafSeverity")}:{" "}
                <strong>
                  {localizedSeverity} ({formatPercent(record.severity_score, 1)})
                </strong>
              </p>
            </div>
          </div>

          {confAssessment.isLowConfidence && (
            <div className="flex flex-wrap gap-2">
              <Link to="/detect" className="agro-btn-accent py-2 px-3 text-xs">
                {t("uploadClearerImage")}
              </Link>
              <Link to="/treatments" className="agro-btn-secondary py-2 px-3 text-xs">
                {t("verifyWithExpert")}
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Summary & Visual Explainability */}
      <div className="agro-card grid gap-6 p-6 lg:grid-cols-5">
        <div className="space-y-3 lg:col-span-2">
          <div className="overflow-hidden rounded-2xl border border-forest-200 bg-cream-100">
            <img
              src={activeImageSrc}
              alt={record.predicted_disease}
              className="h-72 w-full object-contain"
            />
          </div>
          <div className="grid grid-cols-3 gap-1.5">
            <button
              type="button"
              onClick={() => setViewMode("original")}
              className={`rounded-xl px-2 py-2 text-[11px] font-bold transition-colors ${
                viewMode === "original"
                  ? "bg-forest-800 text-white"
                  : "bg-forest-50 text-forest-900 hover:bg-forest-100"
              }`}
            >
              {t("viewOriginal")}
            </button>
            {record.gradcam_url && (
              <button
                type="button"
                onClick={() => setViewMode("gradcam")}
                className={`rounded-xl px-2 py-2 text-[11px] font-bold transition-colors ${
                  viewMode === "gradcam"
                    ? "bg-forest-800 text-white"
                    : "bg-forest-50 text-forest-900 hover:bg-forest-100"
                }`}
              >
                {t("viewGradcam")}
              </button>
            )}
            {record.severity_mask_url && (
              <button
                type="button"
                onClick={() => setViewMode("mask")}
                className={`rounded-xl px-2 py-2 text-[11px] font-bold transition-colors ${
                  viewMode === "mask"
                    ? "bg-forest-800 text-white"
                    : "bg-forest-50 text-forest-900 hover:bg-forest-100"
                }`}
              >
                {t("viewLesionMask")}
              </button>
            )}
          </div>
        </div>

        <div className="space-y-5 lg:col-span-3">
          <div className="flex flex-wrap items-center gap-2.5">
            {confAssessment.isLowConfidence ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-harvest-400 bg-harvest-100 px-3 py-1 text-xs font-extrabold text-forest-950">
                <AlertTriangle className="h-4 w-4 text-harvest-600" />
                {t("unconfirmedCandidate")}
              </span>
            ) : (
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-extrabold ${
                  record.is_healthy ? "bg-forest-100 text-forest-800" : "bg-red-100 text-red-800"
                }`}
              >
                {record.is_healthy ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : (
                  <AlertTriangle className="h-4 w-4" />
                )}
                {record.is_healthy ? t("healthyPlant") : t("infectedPlant")}
              </span>
            )}
            <span className={`rounded-full border px-3 py-1 text-xs font-extrabold ${severityBadgeColor}`}>
              {t("severityLabel")}: {localizedSeverity} ({formatPercent(record.severity_score, 1)})
            </span>
          </div>

          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-forest-700">
              {record.predicted_crop}
              {confAssessment.isLowConfidence ? ` • ${t("lowConfidenceTag")}` : ""}
            </p>
            <h1 className="text-2xl font-extrabold text-forest-950 sm:text-3xl">
              {record.predicted_disease}
            </h1>
          </div>

          {/* Distinct Confidence vs Severity Comparison */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div
              className={`rounded-xl border p-3.5 ${
                confAssessment.isLowConfidence
                  ? "border-harvest-400 bg-harvest-100/60"
                  : "border-forest-200 bg-forest-50/70"
              }`}
            >
              <p className="text-[11px] font-bold uppercase tracking-wider text-forest-800">
                {t("aiModelConfidence")}
              </p>
              <p className="mt-1 text-xl font-extrabold text-forest-950">
                {formatPercent(record.confidence)}
              </p>
              <p className="mt-1 text-[11px] leading-snug text-slate-600">
                {t("aiConfidenceHint")}
              </p>
            </div>

            <div className="rounded-xl border border-forest-100 bg-cream-100 p-3.5">
              <p className="text-[11px] font-bold uppercase tracking-wider text-slate-700">
                {t("visualLeafSeverity")}
              </p>
              <p className="mt-1 text-xl font-extrabold text-forest-950">
                {localizedSeverity} ({formatPercent(record.severity_score, 1)})
              </p>
              <p className="mt-1 text-[11px] leading-snug text-slate-600">
                {t("visualSeverityHint")}
              </p>
            </div>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {t("topPredictions")}
            </h3>
            <div className="mt-2 space-y-2">
              {record.top_predictions?.map((p, idx) => {
                const pConf = parseSafePercentage(p.confidence);
                return (
                  <div key={p.plantvillage_label + idx} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span>
                        {idx + 1}. {p.crop_name} — {p.disease_name}
                      </span>
                      <span className="text-forest-800">{formatPercent(p.confidence)}</span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-forest-100">
                      <div
                        className={`h-full rounded-full ${
                          confAssessment.isLowConfidence && idx === 0 ? "bg-harvest-500" : "bg-forest-700"
                        }`}
                        style={{ width: `${pConf !== null ? Math.min(100, pConf) : 0}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Dedicated Disease Severity Analysis Section */}
      <div className="agro-card space-y-4 p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-forest-100 pb-3">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-forest-950">
            <Activity className="h-5 w-5 text-forest-700" />
            {t("severityTitle")}
          </h2>
          <span className="rounded-xl bg-cream-100 px-3 py-1 text-xs font-bold text-forest-900">
            {t("urgencyWindow")}: {urgencyWindow}
          </span>
        </div>

        {/* Stacked Visual Tissue Breakdown Bar */}
        <div>
          <div className="flex h-4 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="bg-forest-600 transition-all"
              style={{ width: `${Math.min(100, healthyPct)}%` }}
              title={`${t("healthyTissue")}: ${healthyPct.toFixed(1)}%`}
            />
            <div
              className="bg-harvest-400 transition-all"
              style={{ width: `${Math.min(100, chlorosisPct)}%` }}
              title={`${t("chlorosisLabel")}: ${chlorosisPct.toFixed(1)}%`}
            />
            <div
              className="bg-red-600 transition-all"
              style={{ width: `${Math.min(100, necrosisPct)}%` }}
              title={`${t("necrosisLabel")}: ${necrosisPct.toFixed(1)}%`}
            />
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            <div className="rounded-xl bg-forest-50 p-3">
              <p className="font-bold text-forest-800">{t("healthyTissue")}</p>
              <p className="mt-1 text-lg font-extrabold text-forest-950">{healthyPct.toFixed(1)}%</p>
            </div>
            <div className="rounded-xl bg-harvest-100/70 p-3">
              <p className="font-bold text-harvest-600">{t("chlorosisLabel")}</p>
              <p className="mt-1 text-lg font-extrabold text-forest-950">{chlorosisPct.toFixed(1)}%</p>
            </div>
            <div className="rounded-xl bg-red-50 p-3">
              <p className="font-bold text-red-700">{t("necrosisLabel")}</p>
              <p className="mt-1 text-lg font-extrabold text-red-900">{necrosisPct.toFixed(1)}%</p>
            </div>
            <div className="rounded-xl bg-cream-100 p-3">
              <p className="font-bold text-slate-700">{t("gradcamFocus")}</p>
              <p className="mt-1 text-lg font-extrabold text-forest-950">{gradcamFocusPct.toFixed(1)}%</p>
            </div>
          </div>
        </div>

        <div className="rounded-xl bg-cream-100 p-3.5 text-xs text-slate-700">
          <span className="font-bold text-forest-950">{t("severityNoteLabel")}: </span>
          {record.severity_explanation}
        </div>
      </div>

      {/* Pathology & Treatment Recommendations */}
      {disease && (
        <div className="grid gap-6 md:grid-cols-2">
          <div className="agro-card space-y-3 p-6">
            <h2 className="text-lg font-extrabold text-forest-950">{t("pathologyTitle")}</h2>
            <p className="text-xs text-slate-500">
              <strong>Pathogen:</strong> <em>{disease.pathogen_scientific_name}</em> ({disease.pathogen_type})
            </p>
            <p className="text-sm text-slate-700">{disease.description}</p>
            <div className="space-y-2 text-xs text-slate-700">
              <p><strong>Affected Plant Parts:</strong> {disease.affected_parts}</p>
              <p><strong>Visual Symptoms:</strong> {disease.visual_symptoms}</p>
              <p><strong>Early Symptoms:</strong> {disease.early_symptoms}</p>
              <p><strong>Advanced Symptoms:</strong> {disease.advanced_symptoms}</p>
              <p><strong>Causes & Transmission:</strong> {disease.causes_and_transmission}</p>
              <p><strong>Development Conditions:</strong> {disease.favorable_conditions}</p>
            </div>
          </div>

          <div className="agro-card space-y-3 p-6">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-lg font-extrabold text-forest-950">
                <Sprout className="h-5 w-5 text-forest-700" />
                {t("treatmentsTitle")}
              </h2>
              <Link
                to={`/treatments?crop=${encodeURIComponent(record.predicted_crop)}&disease=${encodeURIComponent(record.plantvillage_label)}`}
                className="inline-flex items-center gap-1 text-xs font-bold text-forest-800 hover:underline"
              >
                <Stethoscope className="h-4 w-4" /> {t("navTreatments")}
              </Link>
            </div>
            {treatment ? (
              <div className="space-y-2.5 text-xs leading-relaxed text-slate-700">
                <div className="rounded-xl bg-forest-50 p-3">
                  <p className="font-bold text-forest-950">{t("nonChemical")}</p>
                  <p className="mt-1">{treatment.non_chemical_management}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3">
                  <p className="font-bold text-forest-950">{t("organicOptions")}</p>
                  <p className="mt-1">{treatment.organic_options}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3">
                  <p className="font-bold text-forest-950">{t("biologicalControl")}</p>
                  <p className="mt-1">{treatment.biological_control}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3">
                  <p className="font-bold text-forest-950">{t("activeIngredients")}</p>
                  <p className="mt-1">{treatment.active_ingredients}</p>
                </div>
                <div className="rounded-xl bg-harvest-100/70 p-3">
                  <p className="font-bold text-forest-950">{t("verifiedProducts")}</p>
                  <p className="mt-1">{treatment.verified_product_examples}</p>
                  <p className="mt-1"><strong>PHI:</strong> {treatment.phi_interval} • <strong>REI:</strong> {treatment.rei_interval}</p>
                </div>
              </div>
            ) : (
              <div className="space-y-2 text-xs text-slate-700">
                <p><strong>Cultural Management:</strong> {disease.cultural_management}</p>
                <p><strong>Organic Management:</strong> {disease.organic_management}</p>
                <p><strong>Biological Control:</strong> {disease.biological_control}</p>
                <p><strong>Prevention Tips:</strong> {disease.prevention_tips}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Mandatory Disclaimer */}
      <div className="rounded-2xl border border-harvest-400 bg-harvest-100 p-5 text-xs text-forest-950">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-harvest-600" />
          <div>
            <p className="font-extrabold">{t("disclaimerTitle")}</p>
            <p className="mt-1 leading-relaxed">{t("disclaimerBody")}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
