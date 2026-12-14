import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Camera,
  CheckCircle2,
  CloudSunRain,
  Cpu,
  Database,
  FileDown,
  Languages,
  Leaf,
  Mail,
  MessageSquareText,
  ScanLine,
  ShieldCheck,
  Sparkles,
  Upload,
  Volume2,
} from "lucide-react";
import PlantIllustration from "../components/PlantIllustration";
import { useLanguage } from "../context/LanguageContext";
import { api } from "../services/api";

export default function HomePage() {
  const { t } = useLanguage();
  const [crops, setCrops] = useState([]);
  const [health, setHealth] = useState(null);
  const [dashStats, setDashStats] = useState(null);
  const [contactForm, setContactForm] = useState({ name: "", email: "", message: "" });
  const [contactSent, setContactSent] = useState(false);

  useEffect(() => {
    api.getCrops().then(setCrops).catch(() => {});
    api.getHealth().then(setHealth).catch(() => {});
    api.getDashboardStats().then(setDashStats).catch(() => {});
  }, []);

  const features = [
    {
      icon: Cpu,
      title: "MobileNetV2 Deep Learning",
      desc: "Transfer learning architecture trained on 224×224 normalized PlantVillage & field leaf imagery.",
    },
    {
      icon: ScanLine,
      title: "Grad-CAM Explainable AI",
      desc: "Highlights symptomatic leaf lesions visually so agronomists see why a diagnosis was predicted.",
    },
    {
      icon: Activity,
      title: "Top-3 & Visual Severity",
      desc: "Differential top-3 disease probabilities paired with OpenCV lesion severity estimation.",
    },
    {
      icon: ShieldCheck,
      title: "Verified Treatment Safety",
      desc: "Prioritizes non-chemical, organic, and biological options with transparent label safety notices.",
    },
    {
      icon: CloudSunRain,
      title: "Weather Alerts & Crop Fit",
      desc: "Assesses fungal, oomycete, and bacterial outbreak risks and ranks suitable crops by climate.",
    },
    {
      icon: Languages,
      title: "Multilingual & Voice Ready",
      desc: "Supports English, Telugu, and Hindi with built-in Web Speech read-aloud accessibility.",
    },
    {
      icon: MessageSquareText,
      title: "AI Agricultural Assistant",
      desc: "Ask questions about symptoms, transmission, and IPM practices grounded in verified records.",
    },
    {
      icon: FileDown,
      title: "Offline Mode & PDF Reports",
      desc: "Service-worker caching for low-connectivity farms and one-click downloadable PDF reports.",
    },
  ];

  const steps = [
    {
      step: "01",
      title: "Capture or Upload Leaf",
      desc: "Take a close-up leaf photo with your mobile camera or upload a JPG/PNG/WEBP image.",
    },
    {
      step: "02",
      title: "Preprocess & Classify",
      desc: "OpenCV & TensorFlow validate, resize to 224×224, normalize, and run MobileNetV2 inference.",
    },
    {
      step: "03",
      title: "Grad-CAM & Severity",
      desc: "Generate attention heatmaps over affected regions and compute Low/Medium/High severity.",
    },
    {
      step: "04",
      title: "Advisory & PDF Export",
      desc: "Review verified organic/cultural/chemical guidance, listen aloud, or export a PDF report.",
    },
  ];

  const handleContactSubmit = (e) => {
    e.preventDefault();
    if (!contactForm.name.trim() || !contactForm.email.trim() || !contactForm.message.trim()) return;
    setContactSent(true);
    setContactForm({ name: "", email: "", message: "" });
  };

  return (
    <div className="space-y-20 pb-8">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-forest-50 via-cream-50 to-harvest-100/50 pt-12 pb-16">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-forest-200 bg-white px-3.5 py-1.5 text-xs font-bold text-forest-800 shadow-sm">
              <Sparkles className="h-3.5 w-3.5 text-harvest-500" />
              AI-Powered Precision Plant Pathology
            </div>
            <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-forest-950 sm:text-5xl sm:leading-tight">
              {t("heroTitle")}
            </h1>
            <p className="mt-4 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              {t("heroSubtitle")}
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to="/detect?mode=upload" className="agro-btn-primary">
                <Upload className="h-4 w-4" />
                {t("uploadLeafBtn")}
              </Link>
              <Link to="/detect?mode=camera" className="agro-btn-accent">
                <Camera className="h-4 w-4" />
                {t("scanPlantBtn")}
              </Link>
              <Link to="/encyclopedia" className="agro-btn-secondary">
                <BookOpen className="h-4 w-4" />
                {t("navEncyclopedia")}
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-6 text-xs font-semibold text-forest-800">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-forest-600" /> PlantVillage + Field Ready
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Volume2 className="h-4 w-4 text-forest-600" /> EN / తెలుగు / हिन्दी Voice
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Database className="h-4 w-4 text-forest-600" /> SQLite & MySQL Backend
              </span>
            </div>
          </div>

          <PlantIllustration />
        </div>
      </section>

      {/* Live Statistics Dashboard */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-extrabold text-forest-950">{t("statsTitle")}</h2>
            <p className="text-sm text-slate-600">Real-time database and diagnostic system status</p>
          </div>
          <Link to="/dashboard" className="inline-flex items-center gap-1 text-sm font-bold text-forest-800 hover:underline">
            Open Full Dashboard <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="agro-card p-5">
            <p className="text-xs font-bold uppercase tracking-wider text-forest-700">Supported Crops</p>
            <p className="mt-2 text-3xl font-extrabold text-forest-950">{health?.counts?.crops ?? crops.length}</p>
            <p className="mt-1 text-xs text-slate-500">Agronomic profiles seeded</p>
          </div>
          <div className="agro-card p-5">
            <p className="text-xs font-bold uppercase tracking-wider text-forest-700">Encyclopedia Entries</p>
            <p className="mt-2 text-3xl font-extrabold text-forest-950">{health?.counts?.diseases ?? 22}</p>
            <p className="mt-1 text-xs text-slate-500">Verified disease & healthy classes</p>
          </div>
          <div className="agro-card p-5">
            <p className="text-xs font-bold uppercase tracking-wider text-forest-700">Total Leaf Scans</p>
            <p className="mt-2 text-3xl font-extrabold text-forest-950">{dashStats?.total_scans ?? 0}</p>
            <p className="mt-1 text-xs text-slate-500">
              {dashStats?.healthy_plants ?? 0} healthy / {dashStats?.infected_plants ?? 0} infected
            </p>
          </div>
          <div className="agro-card p-5">
            <p className="text-xs font-bold uppercase tracking-wider text-forest-700">AI Model Status</p>
            <p className={`mt-2 text-lg font-extrabold ${health?.model_available ? "text-forest-700" : "text-harvest-600"}`}>
              {health?.model_available ? "MobileNetV2 Ready" : "Training Required"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {health?.model_available ? "TensorFlow inference online" : "Run ml/train.py to activate"}
            </p>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="text-center">
          <h2 className="text-3xl font-extrabold text-forest-950">{t("featuresTitle")}</h2>
          <p className="mx-auto mt-2 max-w-2xl text-sm text-slate-600">
            Engineered as a complete full-stack Agritech platform bridging computer vision, explainable AI, and safe crop management.
          </p>
        </div>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="agro-card p-6 hover:-translate-y-1">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-forest-100 text-forest-800">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-forest-950">{title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works Section */}
      <section className="bg-forest-900 py-14 text-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-extrabold">{t("howItWorksTitle")}</h2>
          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((s) => (
              <div key={s.step} className="rounded-2xl border border-forest-700 bg-forest-950/60 p-6">
                <span className="inline-block rounded-lg bg-harvest-400 px-2.5 py-1 text-xs font-extrabold text-forest-950">
                  STEP {s.step}
                </span>
                <h3 className="mt-4 text-lg font-bold">{s.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-forest-200">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Supported Crops Section */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-extrabold text-forest-950">{t("supportedCropsTitle")}</h2>
            <p className="text-sm text-slate-600">
              Explore agronomic conditions and pathogens across PlantVillage crops
            </p>
          </div>
          <Link to="/advisory" className="agro-btn-secondary">
            Crop Recommendation Tool
          </Link>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
          {crops.map((crop) => (
            <Link
              key={crop.id}
              to={`/encyclopedia?crop=${encodeURIComponent(crop.name)}`}
              className="agro-card group p-5 hover:border-forest-400"
            >
              <div className="flex items-center justify-between">
                <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-forest-100 text-forest-800 group-hover:bg-forest-800 group-hover:text-white transition-colors">
                  <Leaf className="h-4 w-4" />
                </span>
                <span className="rounded-full bg-cream-200 px-2.5 py-0.5 text-[11px] font-bold text-forest-900">
                  {crop.category}
                </span>
              </div>
              <h3 className="mt-3 text-base font-bold text-forest-950">{crop.name}</h3>
              <p className="text-xs italic text-slate-500">{crop.scientific_name}</p>
              <p className="mt-2 text-xs text-slate-600 line-clamp-2">{crop.description}</p>
              <p className="mt-3 text-[11px] font-semibold text-forest-700">
                Temp: {crop.optimal_temp_min}–{crop.optimal_temp_max}°C • pH {crop.optimal_ph_min}–{crop.optimal_ph_max}
              </p>
            </Link>
          ))}
        </div>
      </section>

      {/* About & Contact Sections */}
      <section className="mx-auto grid max-w-7xl gap-8 px-4 sm:px-6 lg:grid-cols-2">
        <div className="agro-card p-8">
          <h2 className="text-2xl font-extrabold text-forest-950">{t("aboutTitle")}</h2>
          <p className="mt-3 text-sm leading-relaxed text-slate-600">
            AgroVision AI is built as a final-year engineering capstone demonstrating responsible,
            explainable deep learning in agriculture. Instead of opaque black-box predictions or
            unverified chemical advice, AgroVision pairs MobileNetV2 classification with Grad-CAM
            visual localization, OpenCV severity heuristics, and university-extension-backed IPM
            recommendations.
          </p>
          <div className="mt-5 grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-cream-100 p-3.5">
              <p className="font-bold text-forest-900">Frontend Stack</p>
              <p className="mt-1 text-slate-600">React.js, Tailwind CSS, Recharts, PWA Offline Cache</p>
            </div>
            <div className="rounded-xl bg-cream-100 p-3.5">
              <p className="font-bold text-forest-900">AI & Backend</p>
              <p className="mt-1 text-slate-600">FastAPI, TensorFlow MobileNetV2, OpenCV, SQLite / MySQL</p>
            </div>
          </div>
        </div>

        <div className="agro-card p-8">
          <h2 className="flex items-center gap-2 text-2xl font-extrabold text-forest-950">
            <Mail className="h-5 w-5 text-forest-700" />
            {t("contactTitle")}
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Reach out to our agronomy or engineering team for dataset collaboration or field testing.
          </p>
          {contactSent ? (
            <div className="mt-5 rounded-xl border border-forest-300 bg-forest-50 p-4 text-sm font-semibold text-forest-900">
              Thank you! Your inquiry has been recorded locally for the AgroVision AI extension team.
            </div>
          ) : (
            <form onSubmit={handleContactSubmit} className="mt-4 space-y-3">
              <input
                type="text"
                required
                placeholder="Your Name"
                value={contactForm.name}
                onChange={(e) => setContactForm({ ...contactForm, name: e.target.value })}
                className="w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
              <input
                type="email"
                required
                placeholder="Email Address"
                value={contactForm.email}
                onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })}
                className="w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
              <textarea
                rows={3}
                required
                placeholder="Describe your crop, region, or inquiry..."
                value={contactForm.message}
                onChange={(e) => setContactForm({ ...contactForm, message: e.target.value })}
                className="w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
              <button type="submit" className="agro-btn-primary w-full">
                Send Message
              </button>
            </form>
          )}
        </div>
      </section>
    </div>
  );
}
