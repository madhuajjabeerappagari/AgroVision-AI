import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Download,
  Eye,
  FileDown,
  LayoutDashboard,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useLanguage } from "../context/LanguageContext";
import { api, apiUrl } from "../services/api";
import { assessPredictionConfidence, formatPercent } from "../utils/confidence";

export default function UserDashboardPage() {
  const { t } = useLanguage();
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState([]);
  const [metrics, setMetrics] = useState(null);

  const loadData = () => {
    api.getDashboardStats().then(setStats).catch(() => {});
    api.getHistory().then(setHistory).catch(() => {});
    api.getModelMetrics().then(setMetrics).catch(() => {});
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleDelete = async (id) => {
    try {
      await api.deleteHistory(id);
      loadData();
    } catch {
      // ignore
    }
  };

  const pieData = [
    { name: t("healthyPlant"), value: stats?.healthy_plants ?? 0, color: "#16a34a" },
    { name: t("infectedPlant"), value: stats?.infected_plants ?? 0, color: "#eab308" },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2.5 text-3xl font-extrabold text-forest-950">
            <LayoutDashboard className="h-7 w-7 text-forest-700" />
            {t("dashboardTitle")}
          </h1>
          <p className="mt-1 text-sm text-slate-600">{t("dashboardSubtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/history" className="agro-btn-secondary">
            {t("navHistory")}
          </Link>
          <a
            href={apiUrl("/api/history/export/csv")}
            target="_blank"
            rel="noreferrer"
            className="agro-btn-secondary"
          >
            <Download className="h-4 w-4" />
            {t("exportCsv")}
          </a>
          <Link to="/detect" className="agro-btn-primary">
            {t("newScanBtn")}
          </Link>
        </div>
      </div>

      {/* KPI Summary */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="agro-card p-6">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-forest-700">
              {t("totalScans")}
            </span>
            <Activity className="h-5 w-5 text-forest-700" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-forest-950">{stats?.total_scans ?? 0}</p>
        </div>
        <div className="agro-card p-6">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-forest-700">
              {t("healthyPlantsCount")}
            </span>
            <CheckCircle2 className="h-5 w-5 text-forest-600" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-forest-700">{stats?.healthy_plants ?? 0}</p>
        </div>
        <div className="agro-card p-6">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-harvest-600">
              {t("infectedPlantsCount")}
            </span>
            <ShieldAlert className="h-5 w-5 text-harvest-600" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-harvest-600">{stats?.infected_plants ?? 0}</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="agro-card p-6">
          <h2 className="flex items-center gap-2 text-base font-extrabold text-forest-950">
            <BarChart3 className="h-4 w-4 text-forest-700" /> Crop-Wise Disease Statistics
          </h2>
          {stats?.crop_wise_stats?.length > 0 ? (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.crop_wise_stats}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="healthy" name={t("healthyPlant")} fill="#16a34a" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="infected" name={t("infectedPlant")} fill="#eab308" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="mt-8 text-center text-xs text-slate-500">
              No leaf scans recorded yet. Run a scan on the Detect page to populate crop charts.
            </p>
          )}
        </div>

        <div className="agro-card p-6">
          <h2 className="text-base font-extrabold text-forest-950">
            {t("healthyPlantsCount")} vs {t("infectedPlantsCount")}
          </h2>
          {(stats?.total_scans ?? 0) > 0 ? (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={82} label>
                    {pieData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="mt-8 text-center text-xs text-slate-500">
              Scan history ratio will appear once leaf analyses are stored.
            </p>
          )}
        </div>
      </div>

      {/* Detection History Table */}
      <div className="agro-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-forest-100 px-6 py-4">
          <h2 className="text-base font-extrabold text-forest-950">{t("historyTitle")}</h2>
          <Link to="/history" className="text-xs font-bold text-forest-800 hover:underline">
            View Full Filterable History →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-cream-100 text-forest-900">
              <tr>
                <th className="px-4 py-3 font-bold">Date</th>
                <th className="px-4 py-3 font-bold">Crop</th>
                <th className="px-4 py-3 font-bold">Diagnosis</th>
                <th className="px-4 py-3 font-bold">Confidence</th>
                <th className="px-4 py-3 font-bold">{t("severityLabel")}</th>
                <th className="px-4 py-3 font-bold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-forest-100">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    {t("noHistory")}
                  </td>
                </tr>
              ) : (
                history.map((item) => {
                  const confidenceCheck = assessPredictionConfidence(item.confidence, item.confidence_threshold);
                  return (
                  <tr key={item.id} className="hover:bg-cream-50">
                    <td className="px-4 py-3 text-slate-600">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-semibold">{item.predicted_crop}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 font-bold ${
                          confidenceCheck.isLowConfidence
                            ? "bg-amber-100 text-amber-800"
                            : item.is_healthy
                              ? "bg-forest-100 text-forest-800"
                              : "bg-red-100 text-red-700"
                        }`}
                      >
                        {item.predicted_disease}
                      </span>
                      {confidenceCheck.isLowConfidence && (
                        <span className="ml-1.5 inline-flex items-center rounded-full bg-amber-50 border border-amber-300 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                          {t("lowConfidenceTag")}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 font-semibold">
                      {formatPercent(item.confidence, 1)}
                    </td>
                    <td className="px-4 py-3">{item.severity_level}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <Link
                          to={`/result/${item.id}`}
                          className="inline-flex items-center gap-1 rounded-lg bg-forest-100 px-2.5 py-1 font-bold text-forest-900 hover:bg-forest-200"
                        >
                          <Eye className="h-3.5 w-3.5" /> {t("viewResult")}
                        </Link>
                        <a
                          href={apiUrl(`/api/history/${item.id}/pdf`)}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg bg-forest-800 px-2.5 py-1 font-bold text-white hover:bg-forest-900"
                        >
                          <FileDown className="h-3.5 w-3.5" /> PDF
                        </a>
                        <button
                          type="button"
                          onClick={() => handleDelete(item.id)}
                          className="rounded-lg p-1 text-slate-400 hover:text-red-600"
                          title="Delete record"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Model Evaluation Metrics Section */}
      <div className="agro-card p-6">
        <h2 className="text-lg font-extrabold text-forest-950">MobileNetV2 Model Evaluation Metrics</h2>
        {metrics?.available ? (
          <div className="mt-4 space-y-5">
            <div className="grid gap-4 sm:grid-cols-4">
              <div className="rounded-xl bg-forest-50 p-4">
                <p className="text-xs font-bold text-forest-700">Accuracy</p>
                <p className="mt-1 text-2xl font-extrabold text-forest-950">
                  {(metrics.accuracy * 100).toFixed(2)}%
                </p>
              </div>
              <div className="rounded-xl bg-forest-50 p-4">
                <p className="text-xs font-bold text-forest-700">Precision (Macro)</p>
                <p className="mt-1 text-2xl font-extrabold text-forest-950">
                  {(metrics.precision_macro * 100).toFixed(2)}%
                </p>
              </div>
              <div className="rounded-xl bg-forest-50 p-4">
                <p className="text-xs font-bold text-forest-700">Recall (Macro)</p>
                <p className="mt-1 text-2xl font-extrabold text-forest-950">
                  {(metrics.recall_macro * 100).toFixed(2)}%
                </p>
              </div>
              <div className="rounded-xl bg-forest-50 p-4">
                <p className="text-xs font-bold text-forest-700">F1 Score (Macro)</p>
                <p className="mt-1 text-2xl font-extrabold text-forest-950">
                  {(metrics.f1_macro * 100).toFixed(2)}%
                </p>
              </div>
            </div>
            {metrics.confusion_matrix_url && (
              <div>
                <p className="mb-2 text-xs font-bold text-slate-600">
                  Confusion Matrix ({metrics.num_samples} evaluation samples across {metrics.num_classes} classes)
                </p>
                <img
                  src={apiUrl(metrics.confusion_matrix_url)}
                  alt="Model Confusion Matrix"
                  className="max-h-96 rounded-xl border border-forest-100"
                />
              </div>
            )}
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-600">
            {metrics?.message || "Run `python -m ml.train` and `python -m ml.evaluate` to populate real model accuracy, precision, recall, F1 score, and confusion matrix."}
          </p>
        )}
      </div>
    </div>
  );
}
