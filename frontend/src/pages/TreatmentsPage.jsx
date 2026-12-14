import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  ExternalLink,
  PhoneCall,
  ShieldAlert,
  ShieldCheck,
  Sprout,
  Stethoscope,
} from "lucide-react";
import VoiceReader from "../components/VoiceReader";
import { useLanguage } from "../context/LanguageContext";
import { api } from "../services/api";

export default function TreatmentsPage() {
  const { t } = useLanguage();
  const [searchParams] = useSearchParams();
  const [crops, setCrops] = useState([]);
  const [treatments, setTreatments] = useState([]);
  const [cropFilter, setCropFilter] = useState(searchParams.get("crop") || "All");
  const [diseaseLabel, setDiseaseLabel] = useState(searchParams.get("disease") || "");
  const [consultOpen, setConsultOpen] = useState(false);
  const [consultForm, setConsultForm] = useState({
    farmerName: "",
    district: "",
    crop: searchParams.get("crop") || "Tomato",
    notes: "",
  });
  const [consultSubmitted, setConsultSubmitted] = useState(false);

  useEffect(() => {
    api.getCrops().then(setCrops).catch(() => {});
  }, []);

  useEffect(() => {
    api
      .getTreatments({
        crop: cropFilter,
        disease_label: diseaseLabel || undefined,
      })
      .then(setTreatments)
      .catch(() => {});
  }, [cropFilter, diseaseLabel]);

  const handleConsultSubmit = (e) => {
    e.preventDefault();
    setConsultSubmitted(true);
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2.5 text-3xl font-extrabold text-forest-950">
            <Stethoscope className="h-7 w-7 text-forest-700" />
            {t("treatmentsTitle")}
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-600">{t("treatmentsSubtitle")}</p>
        </div>

        <button
          type="button"
          onClick={() => {
            setConsultSubmitted(false);
            setConsultOpen(true);
          }}
          className="agro-btn-accent"
        >
          <PhoneCall className="h-4 w-4" /> {t("consultExpert")}
        </button>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-forest-100 bg-white p-4 shadow-sm">
        <select
          value={cropFilter}
          onChange={(e) => {
            setCropFilter(e.target.value);
            setDiseaseLabel("");
          }}
          className="rounded-xl border border-forest-200 px-3.5 py-2 text-sm font-semibold focus:border-forest-600 focus:outline-none"
        >
          <option value="All">{t("allCrops")}</option>
          {crops.map((c) => (
            <option key={c.id} value={c.name}>
              {c.name}
            </option>
          ))}
        </select>

        {diseaseLabel && (
          <button
            type="button"
            onClick={() => setDiseaseLabel("")}
            className="rounded-xl bg-forest-100 px-3 py-2 text-xs font-bold text-forest-900 hover:bg-forest-200"
          >
            {diseaseLabel.replaceAll("___", " — ").replaceAll("_", " ")} ×
          </button>
        )}
      </div>

      {/* Mandatory Chemical Safety Banner */}
      <div className="rounded-2xl border border-harvest-400 bg-harvest-100 p-4 text-xs text-forest-950">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-harvest-600" />
          <p className="leading-relaxed">
            <strong>{t("disclaimerTitle")}:</strong> {t("disclaimerBody")}
          </p>
        </div>
      </div>

      {/* Treatment Cards */}
      <div className="space-y-5">
        {treatments.length === 0 ? (
          <div className="agro-card p-8 text-center text-sm text-slate-500">
            No treatment entries match the selected filter.
          </div>
        ) : (
          treatments.map((item) => (
            <div key={item.id} className="agro-card p-6">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-forest-100 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-forest-100 px-2.5 py-0.5 text-xs font-bold text-forest-900">
                      {item.crop_name}
                    </span>
                    <span className="rounded-full bg-cream-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                      {item.pathogen_type}
                    </span>
                    {item.is_verified && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-forest-50 px-2.5 py-0.5 text-[11px] font-bold text-forest-700">
                        <ShieldCheck className="h-3.5 w-3.5" /> Extension Referenced
                      </span>
                    )}
                  </div>
                  <h2 className="mt-2 text-xl font-extrabold text-forest-950">
                    {item.disease_name}
                  </h2>
                </div>

                <VoiceReader
                  text={`Treatment guide for ${item.disease_name} on ${item.crop_name}. Non chemical management: ${item.non_chemical_management}. Organic options: ${item.organic_options}. Biological control: ${item.biological_control}. Safety precautions: ${item.safety_precautions}`}
                />
              </div>

              <div className="mt-4 grid gap-3 text-xs leading-relaxed text-slate-700 md:grid-cols-2 lg:grid-cols-3">
                <div className="rounded-xl bg-forest-50 p-3.5">
                  <p className="flex items-center gap-1.5 font-bold text-forest-950">
                    <Sprout className="h-4 w-4 text-forest-700" /> {t("nonChemical")}
                  </p>
                  <p className="mt-1.5">{item.non_chemical_management}</p>
                </div>

                <div className="rounded-xl bg-forest-50 p-3.5">
                  <p className="font-bold text-forest-950">{t("organicOptions")}</p>
                  <p className="mt-1.5">{item.organic_options}</p>
                </div>

                <div className="rounded-xl bg-forest-50 p-3.5">
                  <p className="font-bold text-forest-950">{t("biologicalControl")}</p>
                  <p className="mt-1.5">{item.biological_control}</p>
                </div>

                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">{t("activeIngredients")}</p>
                  <p className="mt-1.5">{item.active_ingredients}</p>
                </div>

                <div className="rounded-xl bg-harvest-100/60 p-3.5">
                  <p className="flex items-center gap-1.5 font-bold text-forest-950">
                    <AlertTriangle className="h-4 w-4 text-harvest-600" /> {t("verifiedProducts")}
                  </p>
                  <p className="mt-1.5">{item.verified_product_examples}</p>
                  <p className="mt-1 text-[11px] text-slate-600">
                    {item.registration_and_label_notes}
                  </p>
                </div>

                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">{t("safetyAndPhi")}</p>
                  <p className="mt-1.5">
                    <strong>Restrictions:</strong> {item.application_restrictions}
                  </p>
                  <p className="mt-1">
                    <strong>Safety:</strong> {item.safety_precautions}
                  </p>
                  <p className="mt-1">
                    <strong>PHI:</strong> {item.phi_interval}
                  </p>
                  <p className="mt-1">
                    <strong>REI:</strong> {item.rei_interval}
                  </p>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <span>Source: {item.source_name}</span>
                {item.source_url && (
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-bold text-forest-800 hover:underline"
                  >
                    Official Extension Portal <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Expert Consultation Modal */}
      {consultOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-forest-100 pb-3">
              <h3 className="text-lg font-extrabold text-forest-950">{t("consultExpert")}</h3>
              <button
                type="button"
                onClick={() => setConsultOpen(false)}
                className="text-sm font-bold text-slate-500 hover:text-slate-800"
              >
                Close
              </button>
            </div>

            {consultSubmitted ? (
              <div className="mt-4 space-y-3 text-sm text-forest-900">
                <div className="rounded-xl bg-forest-50 p-4 font-semibold">
                  Consultation summary prepared! Share your exported PDF report along with these
                  extension channels:
                </div>
                <ul className="list-disc space-y-1.5 pl-5 text-xs text-slate-700">
                  <li>India Kisan Call Centre (Toll-Free): <strong>1800-180-1551</strong></li>
                  <li>Nearest Krishi Vigyan Kendra (KVK) / State Agricultural University Clinic</li>
                  <li>Local Cooperative Extension Plant Diagnostic Clinic</li>
                </ul>
              </div>
            ) : (
              <form onSubmit={handleConsultSubmit} className="mt-4 space-y-3">
                <p className="text-xs text-slate-600">
                  Prepare a field consultation note to take to your nearest KVK or extension
                  agronomist before applying chemical sprays.
                </p>
                <input
                  type="text"
                  required
                  placeholder="Farmer / Grower Name"
                  value={consultForm.farmerName}
                  onChange={(e) => setConsultForm({ ...consultForm, farmerName: e.target.value })}
                  className="w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="District / Region"
                  value={consultForm.district}
                  onChange={(e) => setConsultForm({ ...consultForm, district: e.target.value })}
                  className="w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="Crop Name"
                  value={consultForm.crop}
                  onChange={(e) => setConsultForm({ ...consultForm, crop: e.target.value })}
                  className="w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
                />
                <textarea
                  rows={3}
                  required
                  placeholder="Field observations (weather, symptom spread, prior sprays)..."
                  value={consultForm.notes}
                  onChange={(e) => setConsultForm({ ...consultForm, notes: e.target.value })}
                  className="w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
                />
                <button type="submit" className="agro-btn-primary w-full">
                  Prepare Consultation Summary
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
