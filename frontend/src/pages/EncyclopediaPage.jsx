import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { BookOpen, Search, Stethoscope } from "lucide-react";
import VoiceReader from "../components/VoiceReader";
import { api } from "../services/api";

export default function EncyclopediaPage() {
  const [searchParams] = useSearchParams();
  const [diseases, setDiseases] = useState([]);
  const [crops, setCrops] = useState([]);
  const [query, setQuery] = useState("");
  const [cropFilter, setCropFilter] = useState(searchParams.get("crop") || "All");
  const [pathogenFilter, setPathogenFilter] = useState("All");
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.getCrops().then(setCrops).catch(() => {});
  }, []);

  useEffect(() => {
    api
      .getDiseases({ q: query, crop: cropFilter, pathogen_type: pathogenFilter })
      .then((list) => {
        setDiseases(list);
        if (list.length > 0 && (!selected || !list.some((d) => d.id === selected.id))) {
          setSelected(list[0]);
        }
      })
      .catch(() => {});
  }, [query, cropFilter, pathogenFilter]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2.5 text-3xl font-extrabold text-forest-950">
            <BookOpen className="h-7 w-7 text-forest-700" />
            Plant Disease Encyclopedia
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Search verified pathogens, early & advanced visual symptoms, conditions, and integrated management.
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="mt-6 grid gap-3 rounded-2xl border border-forest-100 bg-white p-4 shadow-sm sm:grid-cols-3">
        <div className="relative">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search disease, pathogen, symptoms..."
            className="w-full rounded-xl border border-forest-200 py-2 pl-9 pr-3 text-sm focus:border-forest-600 focus:outline-none"
          />
        </div>
        <select
          value={cropFilter}
          onChange={(e) => setCropFilter(e.target.value)}
          className="rounded-xl border border-forest-200 px-3 py-2 text-sm font-medium focus:border-forest-600 focus:outline-none"
        >
          <option value="All">All Crops</option>
          {crops.map((c) => (
            <option key={c.id} value={c.name}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          value={pathogenFilter}
          onChange={(e) => setPathogenFilter(e.target.value)}
          className="rounded-xl border border-forest-200 px-3 py-2 text-sm font-medium focus:border-forest-600 focus:outline-none"
        >
          <option value="All">All Pathogen Types</option>
          <option value="Fungal">Fungal</option>
          <option value="Oomycete">Oomycete</option>
          <option value="Bacterial">Bacterial</option>
          <option value="Viral">Viral</option>
          <option value="Pest/Mite">Pest/Mite</option>
          <option value="Healthy">Healthy Baseline</option>
        </select>
      </div>

      {/* Split Master-Detail View */}
      <div className="mt-6 grid gap-6 lg:grid-cols-12">
        <div className="space-y-2.5 lg:col-span-5 max-h-[720px] overflow-y-auto pr-1">
          {diseases.length === 0 ? (
            <div className="agro-card p-6 text-center text-sm text-slate-500">
              No matching diseases found.
            </div>
          ) : (
            diseases.map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => setSelected(d)}
                className={`w-full rounded-2xl border p-4 text-left transition-all ${
                  selected?.id === d.id
                    ? "border-forest-700 bg-forest-50 shadow-sm"
                    : "border-forest-100 bg-white hover:border-forest-300"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-full bg-forest-100 px-2.5 py-0.5 text-[11px] font-bold text-forest-800">
                    {d.crop_name}
                  </span>
                  <span className="rounded-full bg-cream-200 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                    {d.pathogen_type}
                  </span>
                </div>
                <h3 className="mt-2 text-base font-bold text-forest-950">{d.name}</h3>
                <p className="text-xs italic text-slate-500">{d.pathogen_scientific_name}</p>
              </button>
            ))
          )}
        </div>

        <div className="lg:col-span-7">
          {selected && (
            <div className="agro-card space-y-5 p-6">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-forest-100 pb-4">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-forest-700">
                    {selected.crop_name} • {selected.pathogen_type}
                  </span>
                  <h2 className="mt-1 text-2xl font-extrabold text-forest-950">{selected.name}</h2>
                  <p className="text-xs italic text-slate-500">
                    Pathogen: {selected.pathogen_scientific_name}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <VoiceReader
                    text={`${selected.name}. Crop: ${selected.crop_name}. ${selected.description}. Symptoms: ${selected.visual_symptoms}. Prevention: ${selected.prevention_tips}`}
                  />
                  <Link
                    to={`/treatments?crop=${encodeURIComponent(selected.crop_name || "")}&disease=${encodeURIComponent(selected.plantvillage_label)}`}
                    className="agro-btn-primary py-2 text-xs"
                  >
                    <Stethoscope className="h-4 w-4" /> Treatments
                  </Link>
                </div>
              </div>

              <div className="grid gap-3 text-xs leading-relaxed text-slate-700 sm:grid-cols-2">
                <div className="rounded-xl bg-cream-100 p-3.5 sm:col-span-2">
                  <p className="font-bold text-forest-950">Disease Description</p>
                  <p className="mt-1">{selected.description}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">Visual Symptoms</p>
                  <p className="mt-1">{selected.visual_symptoms}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">Affected Plant Parts</p>
                  <p className="mt-1">{selected.affected_parts}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">Early Symptoms</p>
                  <p className="mt-1">{selected.early_symptoms}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">Advanced Symptoms</p>
                  <p className="mt-1">{selected.advanced_symptoms}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">Causes & Transmission</p>
                  <p className="mt-1">{selected.causes_and_transmission}</p>
                </div>
                <div className="rounded-xl bg-cream-100 p-3.5">
                  <p className="font-bold text-forest-950">Favorable Conditions</p>
                  <p className="mt-1">{selected.favorable_conditions}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3.5 sm:col-span-2">
                  <p className="font-bold text-forest-950">Severity Levels Guide</p>
                  <p className="mt-1">{selected.severity_levels_guide}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3.5">
                  <p className="font-bold text-forest-950">Organic Management</p>
                  <p className="mt-1">{selected.organic_management}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3.5">
                  <p className="font-bold text-forest-950">Cultural Management</p>
                  <p className="mt-1">{selected.cultural_management}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3.5">
                  <p className="font-bold text-forest-950">Biological Control</p>
                  <p className="mt-1">{selected.biological_control}</p>
                </div>
                <div className="rounded-xl bg-harvest-100/70 p-3.5">
                  <p className="font-bold text-forest-950">Chemical Control Information</p>
                  <p className="mt-1">{selected.chemical_control_info}</p>
                </div>
                <div className="rounded-xl bg-forest-50 p-3.5 sm:col-span-2">
                  <p className="font-bold text-forest-950">Prevention Tips</p>
                  <p className="mt-1">{selected.prevention_tips}</p>
                </div>
              </div>

              <p className="text-[11px] font-medium text-slate-500">
                Reference Source: {selected.source_reference}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
