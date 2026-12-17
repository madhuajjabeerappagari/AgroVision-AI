import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  Download,
  Eye,
  FileDown,
  History as HistoryIcon,
  Search,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import VoiceReader from "../components/VoiceReader";
import { useLanguage } from "../context/LanguageContext";
import { api, apiUrl } from "../services/api";
import { assessPredictionConfidence, formatPercent } from "../utils/confidence";

export default function HistoryPage() {
  const { t } = useLanguage();
  const [crops, setCrops] = useState([]);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);

  const [query, setQuery] = useState("");
  const [cropFilter, setCropFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");

  const loadHistory = () => {
    setLoading(true);
    api
      .getHistory({
        q: query,
        crop: cropFilter,
        status: statusFilter,
        severity: severityFilter,
      })
      .then(setRecords)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    api.getCrops().then(setCrops).catch(() => {});
  }, []);

  useEffect(() => {
    loadHistory();
  }, [query, cropFilter, statusFilter, severityFilter]);

  const handleDelete = async (id) => {
    try {
      await api.deleteHistory(id);
      loadHistory();
    } catch {
      // ignore
    }
  };

  const severityColor = (sev) =>
    sev === "High"
      ? "bg-red-100 text-red-700"
      : sev === "Medium"
      ? "bg-harvest-100 text-harvest-600"
      : "bg-forest-100 text-forest-800";

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2.5 text-3xl font-extrabold text-forest-950">
            <HistoryIcon className="h-7 w-7 text-forest-700" />
            {t("historyTitle")}
          </h1>
          <p className="mt-1 text-sm text-slate-600">{t("historySubtitle")}</p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <a
            href={apiUrl("/api/history/export/csv")}
            target="_blank"
            rel="noreferrer"
            className="agro-btn-secondary py-2.5 text-xs"
          >
            <Download className="h-4 w-4" />
            {t("exportCsv")}
          </a>
          <Link to="/detect" className="agro-btn-primary py-2.5 text-xs">
            {t("newScanBtn")}
          </Link>
        </div>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-2xl border border-forest-100 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("searchHistory")}
            className="w-full rounded-xl border border-forest-200 py-2 pl-9 pr-3 text-sm focus:border-forest-600 focus:outline-none"
          />
        </div>

        <select
          value={cropFilter}
          onChange={(e) => setCropFilter(e.target.value)}
          className="rounded-xl border border-forest-200 px-3 py-2 text-sm font-medium focus:border-forest-600 focus:outline-none"
        >
          <option value="All">{t("allCrops")}</option>
          {crops.map((c) => (
            <option key={c.id} value={c.name}>
              {c.name}
            </option>
          ))}
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-forest-200 px-3 py-2 text-sm font-medium focus:border-forest-600 focus:outline-none"
        >
          <option value="All">{t("allStatuses")}</option>
          <option value="healthy">{t("healthyOnly")}</option>
          <option value="infected">{t("infectedOnly")}</option>
        </select>

        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="rounded-xl border border-forest-200 px-3 py-2 text-sm font-medium focus:border-forest-600 focus:outline-none"
        >
          <option value="All">{t("allSeverities")}</option>
          <option value="Low">{t("severityLow")}</option>
          <option value="Medium">{t("severityMedium")}</option>
          <option value="High">{t("severityHigh")}</option>
        </select>
      </div>

      {/* History Cards Grid */}
      {loading ? (
        <div className="agro-card p-8 text-center text-sm text-forest-800">Loading...</div>
      ) : records.length === 0 ? (
        <div className="agro-card p-10 text-center">
          <p className="text-sm font-semibold text-slate-600">{t("noHistory")}</p>
          <Link to="/detect" className="agro-btn-primary mt-4">
            {t("newScanBtn")}
          </Link>
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {records.map((item) => {
            const itemConf = assessPredictionConfidence(item.confidence, item.confidence_threshold);
            return (
            <div key={item.id} className="agro-card flex flex-col justify-between overflow-hidden">
              <div className="grid grid-cols-2 gap-1 bg-cream-100 p-2">
                <img
                  src={apiUrl(item.image_url)}
                  alt={item.predicted_disease}
                  className="h-36 w-full rounded-xl object-cover"
                />
                <img
                  src={apiUrl(item.gradcam_url || item.image_url)}
                  alt="Grad-CAM"
                  className="h-36 w-full rounded-xl object-cover"
                />
              </div>

              <div className="space-y-3 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                      item.is_healthy
                        ? "bg-forest-100 text-forest-800"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {item.is_healthy ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <ShieldAlert className="h-3.5 w-3.5" />
                    )}
                    {item.is_healthy ? t("healthyPlant") : t("infectedPlant")}
                  </span>

                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${severityColor(
                      item.severity_level
                    )}`}
                  >
                    {t("severityLabel")}: {item.severity_level} ({formatPercent(item.severity_score, 1)})
                  </span>
                </div>

                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-forest-700">
                      {item.predicted_crop} • {formatPercent(item.confidence, 1)}
                    </p>
                    {itemConf.isLowConfidence && (
                      <span className="rounded-full border border-harvest-400 bg-harvest-100 px-2 py-0.5 text-[10px] font-bold text-forest-950">
                        {t("lowConfidenceTag")}
                      </span>
                    )}
                  </div>
                  <h3 className="text-base font-extrabold text-forest-950">
                    {item.predicted_disease}
                  </h3>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {new Date(item.created_at).toLocaleString()} • Review: {item.review_status}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <Link
                    to={`/result/${item.id}`}
                    className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl bg-forest-100 px-3 py-2 text-xs font-bold text-forest-900 hover:bg-forest-200"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    {t("viewResult")}
                  </Link>
                  <a
                    href={apiUrl(`/api/history/${item.id}/pdf`)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-xl bg-forest-800 px-3 py-2 text-xs font-bold text-white hover:bg-forest-900"
                  >
                    <FileDown className="h-3.5 w-3.5" /> PDF
                  </a>
                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    className="rounded-xl border border-forest-100 p-2 text-slate-400 hover:border-red-200 hover:text-red-600"
                    title="Delete"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <VoiceReader
                  className="w-full justify-center"
                  text={`${item.predicted_crop}. ${item.predicted_disease}. Confidence ${formatPercent(item.confidence, 1)}. Severity ${item.severity_level}.`}
                />
              </div>
            </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
