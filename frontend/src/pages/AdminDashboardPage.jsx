import React, { useEffect, useState } from "react";
import { Check, Edit3, Flag, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useLanguage } from "../context/LanguageContext";
import { api, apiUrl } from "../services/api";

export default function AdminDashboardPage() {
  const { t } = useLanguage();
  const [tab, setTab] = useState("overview");
  const [stats, setStats] = useState(null);
  const [crops, setCrops] = useState([]);
  const [diseases, setDiseases] = useState([]);
  const [treatments, setTreatments] = useState([]);
  const [users, setUsers] = useState([]);
  const [detections, setDetections] = useState([]);
  const [msg, setMsg] = useState("");

  // Crops state
  const [newCrop, setNewCrop] = useState({
    name: "",
    scientific_name: "",
    category: "Vegetable",
    optimal_temp_min: 18,
    optimal_temp_max: 30,
    optimal_humidity_min: 50,
    optimal_humidity_max: 75,
    optimal_ph_min: 6.0,
    optimal_ph_max: 7.0,
    soil_types: "Well-drained loamy soil",
    growing_season: "Warm season",
    description: "",
  });
  const [editingCrop, setEditingCrop] = useState(null);

  // Diseases state
  const [editingDisease, setEditingDisease] = useState(null);
  const [newDisease, setNewDisease] = useState({
    crop_id: "",
    plantvillage_label: "",
    name: "",
    pathogen_scientific_name: "",
    pathogen_type: "Fungal",
    is_healthy: false,
    description: "",
    visual_symptoms: "",
    early_symptoms: "Early foliar spots.",
    advanced_symptoms: "Lesions expand and coalesce.",
    causes_and_transmission: "Airborne spores and rain splash.",
    favorable_conditions: "Warm humid weather.",
    affected_parts: "Leaves and stems",
    severity_levels_guide: "Low <20%, Medium 20-50%, High >50%.",
    organic_management: "Sanitation and approved organic bio-agents.",
    cultural_management: "Crop rotation and drip irrigation.",
    biological_control: "Bacillus subtilis / Trichoderma spp.",
    chemical_control_info: "Verify registered active ingredients with extension officer.",
    prevention_tips: "Use disease-free seed and prune for airflow.",
    source_reference: "Agricultural Extension Reference",
  });

  // Treatments state
  const [editingTreatment, setEditingTreatment] = useState(null);

  // Users state
  const [newUser, setNewUser] = useState({
    name: "",
    email: "",
    role: "farmer",
    preferred_language: "en",
    location: "",
  });

  // Detection review notes
  const [reviewNotes, setReviewNotes] = useState({});

  const loadAll = () => {
    api.getAdminStats().then(setStats).catch(() => {});
    api.getCrops().then((c) => {
      setCrops(c);
      if (c.length > 0 && !newDisease.crop_id) {
        setNewDisease((prev) => ({ ...prev, crop_id: c[0].id }));
      }
    }).catch(() => {});
    api.getDiseases().then(setDiseases).catch(() => {});
    api.getTreatments().then(setTreatments).catch(() => {});
    api.getUsers().then(setUsers).catch(() => {});
    api.getAdminDetections().then(setDetections).catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const notify = (text) => {
    setMsg(text);
    setTimeout(() => setMsg(""), 3500);
  };

  const handleAddCrop = async (e) => {
    e.preventDefault();
    try {
      await api.createCrop(newCrop);
      setNewCrop({ ...newCrop, name: "", scientific_name: "", description: "" });
      notify("Crop added to database.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleSaveCropEdit = async (e) => {
    e.preventDefault();
    if (!editingCrop) return;
    try {
      await api.updateCrop(editingCrop.id, {
        name: editingCrop.name,
        scientific_name: editingCrop.scientific_name,
        category: editingCrop.category,
        description: editingCrop.description,
      });
      setEditingCrop(null);
      notify("Crop updated.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleDeleteCrop = async (id) => {
    try {
      await api.deleteCrop(id);
      notify("Crop deleted.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleAddDisease = async (e) => {
    e.preventDefault();
    try {
      await api.createDisease({ ...newDisease, crop_id: Number(newDisease.crop_id) });
      setNewDisease({
        ...newDisease,
        plantvillage_label: "",
        name: "",
        pathogen_scientific_name: "",
        description: "",
        visual_symptoms: "",
      });
      notify("Disease added to encyclopedia.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleSaveDiseaseEdit = async (e) => {
    e.preventDefault();
    if (!editingDisease) return;
    try {
      await api.updateDisease(editingDisease.id, {
        name: editingDisease.name,
        description: editingDisease.description,
        prevention_tips: editingDisease.prevention_tips,
        cultural_management: editingDisease.cultural_management,
      });
      setEditingDisease(null);
      notify("Disease entry updated.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleSaveTreatmentEdit = async (e) => {
    e.preventDefault();
    if (!editingTreatment) return;
    try {
      await api.updateTreatment(editingTreatment.id, {
        non_chemical_management: editingTreatment.non_chemical_management,
        organic_options: editingTreatment.organic_options,
        biological_control: editingTreatment.biological_control,
        active_ingredients: editingTreatment.active_ingredients,
        phi_interval: editingTreatment.phi_interval,
        rei_interval: editingTreatment.rei_interval,
      });
      setEditingTreatment(null);
      notify("Treatment guideline updated.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleAddUser = async (e) => {
    e.preventDefault();
    try {
      await api.createUser(newUser);
      setNewUser({ name: "", email: "", role: "farmer", preferred_language: "en", location: "" });
      notify("User created.");
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleToggleUserRole = async (user) => {
    const nextRole =
      user.role === "farmer" ? "agronomist" : user.role === "agronomist" ? "admin" : "farmer";
    try {
      await api.updateUser(user.id, { role: nextRole });
      notify(`Updated ${user.name} role to ${nextRole}.`);
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const handleReview = async (id, review_status) => {
    try {
      await api.reviewDetection(id, {
        review_status,
        notes: reviewNotes[id] ?? "",
      });
      notify(`Detection #${id} marked ${review_status}.`);
      loadAll();
    } catch (err) {
      notify(err.message);
    }
  };

  const overviewChartData = [
    { name: "Crops", count: stats?.total_crops ?? 0 },
    { name: "Diseases", count: stats?.total_diseases ?? 0 },
    { name: "Treatments", count: stats?.total_treatments ?? 0 },
    { name: "Users", count: stats?.total_users ?? 0 },
    { name: "Scans", count: stats?.total_detections ?? 0 },
  ];

  const tabs = [
    { id: "overview", label: t("tabOverview") },
    { id: "crops", label: `${t("tabCrops")} (${crops.length})` },
    { id: "diseases", label: `${t("tabDiseases")} (${diseases.length})` },
    { id: "treatments", label: `${t("tabTreatments")} (${treatments.length})` },
    { id: "users", label: `${t("tabUsers")} (${users.length})` },
    { id: "detections", label: `${t("tabDetections")} (${detections.length})` },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2.5 text-3xl font-extrabold text-forest-950">
            <ShieldCheck className="h-7 w-7 text-forest-700" />
            {t("adminTitle")}
          </h1>
          <p className="mt-1 text-sm text-slate-600">{t("adminSubtitle")}</p>
        </div>
        {msg && (
          <div className="rounded-xl bg-forest-800 px-4 py-2 text-xs font-bold text-white shadow">
            {msg}
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id)}
            className={`rounded-xl px-4 py-2 text-xs font-bold transition-colors ${
              tab === item.id
                ? "bg-forest-800 text-white"
                : "border border-forest-100 bg-white text-forest-900 hover:bg-forest-50"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="agro-card p-5">
              <p className="text-xs font-bold text-forest-700">{t("tabCrops")}</p>
              <p className="mt-2 text-3xl font-extrabold text-forest-950">{stats?.total_crops ?? 0}</p>
            </div>
            <div className="agro-card p-5">
              <p className="text-xs font-bold text-forest-700">{t("tabDiseases")}</p>
              <p className="mt-2 text-3xl font-extrabold text-forest-950">{stats?.total_diseases ?? 0}</p>
            </div>
            <div className="agro-card p-5">
              <p className="text-xs font-bold text-forest-700">{t("tabUsers")}</p>
              <p className="mt-2 text-3xl font-extrabold text-forest-950">{stats?.total_users ?? 0}</p>
            </div>
            <div className="agro-card p-5">
              <p className="text-xs font-bold text-harvest-600">Pending / Verified / Flagged</p>
              <p className="mt-2 text-2xl font-extrabold text-forest-950">
                {stats?.pending_reviews ?? 0} / {stats?.verified_reviews ?? 0} / {stats?.flagged_reviews ?? 0}
              </p>
            </div>
          </div>

          <div className="agro-card p-6">
            <h2 className="text-base font-extrabold text-forest-950">Platform Database Summary</h2>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overviewChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#166534" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {tab === "crops" && (
        <div className="grid gap-6 lg:grid-cols-3">
          <form onSubmit={handleAddCrop} className="agro-card space-y-3 p-5">
            <h2 className="text-base font-extrabold text-forest-950">{t("addCrop")}</h2>
            <input
              type="text"
              required
              placeholder="Crop Name (e.g., Rice)"
              value={newCrop.name}
              onChange={(e) => setNewCrop({ ...newCrop, name: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              placeholder="Scientific Name (e.g., Oryza sativa)"
              value={newCrop.scientific_name}
              onChange={(e) => setNewCrop({ ...newCrop, scientific_name: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              placeholder="Category (e.g., Cereal)"
              value={newCrop.category}
              onChange={(e) => setNewCrop({ ...newCrop, category: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <textarea
              rows={3}
              required
              placeholder="Agronomic description..."
              value={newCrop.description}
              onChange={(e) => setNewCrop({ ...newCrop, description: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <button type="submit" className="agro-btn-primary w-full py-2 text-xs">
              <Plus className="h-4 w-4" /> {t("addCrop")}
            </button>
          </form>

          <div className="space-y-4 lg:col-span-2">
            {editingCrop && (
              <form onSubmit={handleSaveCropEdit} className="agro-card space-y-2.5 border-forest-400 p-4">
                <h3 className="text-xs font-extrabold text-forest-950">Edit Crop: {editingCrop.name}</h3>
                <div className="grid gap-2 sm:grid-cols-3">
                  <input
                    type="text"
                    value={editingCrop.name}
                    onChange={(e) => setEditingCrop({ ...editingCrop, name: e.target.value })}
                    className="rounded-xl border border-forest-200 px-3 py-2 text-xs"
                  />
                  <input
                    type="text"
                    value={editingCrop.scientific_name}
                    onChange={(e) => setEditingCrop({ ...editingCrop, scientific_name: e.target.value })}
                    className="rounded-xl border border-forest-200 px-3 py-2 text-xs"
                  />
                  <input
                    type="text"
                    value={editingCrop.category}
                    onChange={(e) => setEditingCrop({ ...editingCrop, category: e.target.value })}
                    className="rounded-xl border border-forest-200 px-3 py-2 text-xs"
                  />
                </div>
                <textarea
                  rows={2}
                  value={editingCrop.description}
                  onChange={(e) => setEditingCrop({ ...editingCrop, description: e.target.value })}
                  className="w-full rounded-xl border border-forest-200 p-2 text-xs"
                />
                <div className="flex gap-2">
                  <button type="submit" className="agro-btn-primary py-1.5 text-xs">{t("saveChanges")}</button>
                  <button type="button" onClick={() => setEditingCrop(null)} className="agro-btn-secondary py-1.5 text-xs">{t("cancel")}</button>
                </div>
              </form>
            )}

            <div className="agro-card overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-cream-100">
                  <tr>
                    <th className="px-4 py-3 font-bold">Crop</th>
                    <th className="px-4 py-3 font-bold">Scientific Name</th>
                    <th className="px-4 py-3 font-bold">Category</th>
                    <th className="px-4 py-3 font-bold">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-forest-100">
                  {crops.map((c) => (
                    <tr key={c.id}>
                      <td className="px-4 py-3 font-bold">{c.name}</td>
                      <td className="px-4 py-3 italic text-slate-600">{c.scientific_name}</td>
                      <td className="px-4 py-3">{c.category}</td>
                      <td className="flex items-center gap-3 px-4 py-3">
                        <button
                          type="button"
                          onClick={() => setEditingCrop(c)}
                          className="text-forest-800 hover:underline"
                          title="Edit"
                        >
                          <Edit3 className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteCrop(c.id)}
                          className="text-red-600 hover:underline"
                          title="Delete"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "diseases" && (
        <div className="grid gap-6 lg:grid-cols-3">
          <form onSubmit={handleAddDisease} className="agro-card space-y-2.5 p-5">
            <h2 className="text-base font-extrabold text-forest-950">{t("addDisease")}</h2>
            <select
              value={newDisease.crop_id}
              onChange={(e) => setNewDisease({ ...newDisease, crop_id: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            >
              {crops.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
            <input
              type="text"
              required
              placeholder="Disease Name"
              value={newDisease.name}
              onChange={(e) => setNewDisease({ ...newDisease, name: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              placeholder="Label (e.g., Rice___Blast)"
              value={newDisease.plantvillage_label}
              onChange={(e) => setNewDisease({ ...newDisease, plantvillage_label: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              placeholder="Pathogen Scientific Name"
              value={newDisease.pathogen_scientific_name}
              onChange={(e) => setNewDisease({ ...newDisease, pathogen_scientific_name: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <textarea
              rows={2}
              required
              placeholder="Description..."
              value={newDisease.description}
              onChange={(e) => setNewDisease({ ...newDisease, description: e.target.value })}
              className="w-full rounded-xl border border-forest-200 p-2 text-xs"
            />
            <textarea
              rows={2}
              required
              placeholder="Visual symptoms..."
              value={newDisease.visual_symptoms}
              onChange={(e) => setNewDisease({ ...newDisease, visual_symptoms: e.target.value })}
              className="w-full rounded-xl border border-forest-200 p-2 text-xs"
            />
            <button type="submit" className="agro-btn-primary w-full py-2 text-xs">
              <Plus className="h-4 w-4" /> {t("addDisease")}
            </button>
          </form>

          <div className="space-y-4 lg:col-span-2">
            {editingDisease && (
              <form onSubmit={handleSaveDiseaseEdit} className="agro-card space-y-3 border-forest-400 p-5">
                <h3 className="text-sm font-extrabold text-forest-950">
                  Editing: {editingDisease.name}
                </h3>
                <textarea
                  rows={2}
                  value={editingDisease.description}
                  onChange={(e) =>
                    setEditingDisease({ ...editingDisease, description: e.target.value })
                  }
                  className="w-full rounded-xl border border-forest-200 p-2.5 text-xs"
                />
                <textarea
                  rows={2}
                  value={editingDisease.cultural_management}
                  onChange={(e) =>
                    setEditingDisease({ ...editingDisease, cultural_management: e.target.value })
                  }
                  className="w-full rounded-xl border border-forest-200 p-2.5 text-xs"
                />
                <div className="flex gap-2">
                  <button type="submit" className="agro-btn-primary py-2 text-xs">
                    {t("saveChanges")}
                  </button>
                  <button
                    type="button"
                    onClick={() => setEditingDisease(null)}
                    className="agro-btn-secondary py-2 text-xs"
                  >
                    {t("cancel")}
                  </button>
                </div>
              </form>
            )}

            <div className="agro-card overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-cream-100">
                  <tr>
                    <th className="px-4 py-3 font-bold">Crop</th>
                    <th className="px-4 py-3 font-bold">Disease</th>
                    <th className="px-4 py-3 font-bold">Pathogen</th>
                    <th className="px-4 py-3 font-bold">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-forest-100">
                  {diseases.map((d) => (
                    <tr key={d.id}>
                      <td className="px-4 py-3 font-semibold">{d.crop_name}</td>
                      <td className="px-4 py-3 font-bold">{d.name}</td>
                      <td className="px-4 py-3 italic text-slate-600">{d.pathogen_scientific_name}</td>
                      <td className="flex items-center gap-3 px-4 py-3">
                        <button
                          type="button"
                          onClick={() => setEditingDisease(d)}
                          className="font-bold text-forest-800 hover:underline"
                        >
                          <Edit3 className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => api.deleteDisease(d.id).then(loadAll)}
                          className="text-red-600"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "treatments" && (
        <div className="space-y-4">
          {editingTreatment && (
            <form onSubmit={handleSaveTreatmentEdit} className="agro-card space-y-3 border-forest-400 p-5">
              <h3 className="text-sm font-extrabold text-forest-950">
                Editing Treatment: {editingTreatment.crop_name} — {editingTreatment.disease_name}
              </h3>
              <div className="grid gap-3 sm:grid-cols-2">
                <textarea
                  rows={2}
                  value={editingTreatment.non_chemical_management}
                  onChange={(e) =>
                    setEditingTreatment({ ...editingTreatment, non_chemical_management: e.target.value })
                  }
                  className="rounded-xl border border-forest-200 p-2 text-xs"
                />
                <textarea
                  rows={2}
                  value={editingTreatment.organic_options}
                  onChange={(e) =>
                    setEditingTreatment({ ...editingTreatment, organic_options: e.target.value })
                  }
                  className="rounded-xl border border-forest-200 p-2 text-xs"
                />
                <input
                  type="text"
                  value={editingTreatment.active_ingredients}
                  onChange={(e) =>
                    setEditingTreatment({ ...editingTreatment, active_ingredients: e.target.value })
                  }
                  className="rounded-xl border border-forest-200 px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  value={editingTreatment.phi_interval}
                  onChange={(e) =>
                    setEditingTreatment({ ...editingTreatment, phi_interval: e.target.value })
                  }
                  className="rounded-xl border border-forest-200 px-3 py-2 text-xs"
                />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="agro-btn-primary py-1.5 text-xs">{t("saveChanges")}</button>
                <button type="button" onClick={() => setEditingTreatment(null)} className="agro-btn-secondary py-1.5 text-xs">{t("cancel")}</button>
              </div>
            </form>
          )}

          <div className="agro-card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-cream-100">
                <tr>
                  <th className="px-4 py-3 font-bold">Crop</th>
                  <th className="px-4 py-3 font-bold">Disease</th>
                  <th className="px-4 py-3 font-bold">Active Ingredients (Ref)</th>
                  <th className="px-4 py-3 font-bold">Source</th>
                  <th className="px-4 py-3 font-bold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-forest-100">
                {treatments.map((tr) => (
                  <tr key={tr.id}>
                    <td className="px-4 py-3 font-semibold">{tr.crop_name}</td>
                    <td className="px-4 py-3 font-bold">{tr.disease_name}</td>
                    <td className="px-4 py-3 text-slate-700">{tr.active_ingredients}</td>
                    <td className="px-4 py-3 text-forest-700">{tr.source_name}</td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => setEditingTreatment(tr)}
                        className="text-forest-800 hover:underline"
                      >
                        <Edit3 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "users" && (
        <div className="grid gap-6 lg:grid-cols-3">
          <form onSubmit={handleAddUser} className="agro-card space-y-3 p-5">
            <h2 className="text-base font-extrabold text-forest-950">{t("addUser")}</h2>
            <input
              type="text"
              required
              placeholder="Full Name"
              value={newUser.name}
              onChange={(e) => setNewUser({ ...newUser, name: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <input
              type="email"
              required
              placeholder="Email"
              value={newUser.email}
              onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <select
              value={newUser.role}
              onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            >
              <option value="farmer">Farmer</option>
              <option value="agronomist">Agronomist</option>
              <option value="admin">Admin</option>
            </select>
            <input
              type="text"
              placeholder="Location"
              value={newUser.location}
              onChange={(e) => setNewUser({ ...newUser, location: e.target.value })}
              className="w-full rounded-xl border border-forest-200 px-3 py-2 text-xs"
            />
            <button type="submit" className="agro-btn-primary w-full py-2 text-xs">
              {t("addUser")}
            </button>
          </form>

          <div className="agro-card overflow-x-auto lg:col-span-2">
            <table className="w-full text-left text-xs">
              <thead className="bg-cream-100">
                <tr>
                  <th className="px-4 py-3 font-bold">Name</th>
                  <th className="px-4 py-3 font-bold">Email</th>
                  <th className="px-4 py-3 font-bold">Role</th>
                  <th className="px-4 py-3 font-bold">Location</th>
                  <th className="px-4 py-3 font-bold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-forest-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3 font-bold">{u.name}</td>
                    <td className="px-4 py-3">{u.email}</td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => handleToggleUserRole(u)}
                        className="rounded-full bg-forest-100 px-2.5 py-0.5 font-bold capitalize text-forest-900 hover:bg-forest-200"
                        title="Click to cycle role"
                      >
                        {u.role}
                      </button>
                    </td>
                    <td className="px-4 py-3">{u.location}</td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => api.deleteUser(u.id).then(loadAll)}
                        className="text-red-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "detections" && (
        <div className="agro-card overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-cream-100">
              <tr>
                <th className="px-4 py-3 font-bold">Scan</th>
                <th className="px-4 py-3 font-bold">Predicted</th>
                <th className="px-4 py-3 font-bold">Confidence / Severity</th>
                <th className="px-4 py-3 font-bold">Agronomist Notes</th>
                <th className="px-4 py-3 font-bold">Review Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-forest-100">
              {detections.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                    No scans submitted for review yet.
                  </td>
                </tr>
              ) : (
                detections.map((d) => (
                  <tr key={d.id}>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <img
                          src={apiUrl(d.image_url)}
                          alt={d.predicted_disease}
                          className="h-10 w-10 rounded-lg object-cover"
                        />
                        <span className="font-bold">#{d.id}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 font-bold">
                      {d.predicted_crop} — {d.predicted_disease}
                      <span className="block text-[11px] font-normal capitalize text-slate-500">
                        Status: {d.review_status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {d.confidence.toFixed(1)}% • {d.severity_level} ({d.severity_score.toFixed(1)}%)
                    </td>
                    <td className="px-4 py-3">
                      <input
                        type="text"
                        placeholder="Add review note..."
                        value={reviewNotes[d.id] ?? d.notes ?? ""}
                        onChange={(e) =>
                          setReviewNotes({ ...reviewNotes, [d.id]: e.target.value })
                        }
                        className="w-44 rounded-lg border border-forest-200 px-2 py-1 text-xs"
                      />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleReview(d.id, "verified")}
                          className="inline-flex items-center gap-1 rounded-lg bg-forest-100 px-2.5 py-1 font-bold text-forest-800"
                        >
                          <Check className="h-3.5 w-3.5" /> {t("verifyScan")}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleReview(d.id, "flagged")}
                          className="inline-flex items-center gap-1 rounded-lg bg-red-100 px-2.5 py-1 font-bold text-red-700"
                        >
                          <Flag className="h-3.5 w-3.5" /> {t("flagScan")}
                        </button>
                        <button
                          type="button"
                          onClick={() => api.deleteHistory(d.id).then(loadAll)}
                          className="rounded-lg p-1 text-slate-400 hover:text-red-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
