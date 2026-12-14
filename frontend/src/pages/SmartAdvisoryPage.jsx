import React, { useEffect, useState } from "react";
import { CloudSunRain, Compass, MessageSquareText, Send, Sparkles, Sprout } from "lucide-react";
import VoiceReader from "../components/VoiceReader";
import { useLanguage } from "../context/LanguageContext";
import { api } from "../services/api";

export default function SmartAdvisoryPage() {
  const { lang } = useLanguage();
  const [crops, setCrops] = useState([]);

  // AI Assistant state
  const [question, setQuestion] = useState("");
  const [contextDisease, setContextDisease] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Ask me about symptoms, organic or cultural management, weather spread, or verified active ingredients for any supported crop disease.",
    },
  ]);
  const [chatLoading, setChatLoading] = useState(false);

  // Weather alerts state
  const [weatherInput, setWeatherInput] = useState({
    crop_name: "All",
    temperature_c: 24,
    humidity_percent: 84,
    rainfall_mm: 12,
    leaf_wetness_hours: 8,
  });
  const [weatherResult, setWeatherResult] = useState(null);
  const [geoLoading, setGeoLoading] = useState(false);

  // Crop recommendation state
  const [cropInput, setCropInput] = useState({
    temperature_c: 24,
    humidity_percent: 65,
    soil_ph: 6.4,
    soil_type: "loamy",
    season: "Warm",
  });
  const [cropRecs, setCropRecs] = useState([]);

  useEffect(() => {
    api.getCrops().then(setCrops).catch(() => {});
    api.getWeatherAlerts(weatherInput).then(setWeatherResult).catch(() => {});
    api.recommendCrops(cropInput).then((res) => setCropRecs(res.recommendations || [])).catch(() => {});
  }, []);

  const handleChatSend = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    const userText = question.trim();
    setMessages((prev) => [...prev, { role: "user", text: userText }]);
    setQuestion("");
    setChatLoading(true);
    try {
      const res = await api.chatAssistant({
        question: userText,
        language: lang,
        disease_context: contextDisease || undefined,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          disclaimer: res.disclaimer,
          sources: res.sources,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: err.message || "Assistant temporarily unavailable." },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  const handleFetchLocalWeather = () => {
    if (!navigator.geolocation) return;
    setGeoLoading(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const { latitude, longitude } = pos.coords;
          const res = await fetch(
            `https://api.open-meteo.com/v1/forecast?latitude=${latitude}&longitude=${longitude}&current=temperature_2m,relative_humidity_2m,precipitation`
          );
          const data = await res.json();
          if (data?.current) {
            const updated = {
              ...weatherInput,
              temperature_c: Math.round(data.current.temperature_2m ?? 24),
              humidity_percent: Math.round(data.current.relative_humidity_2m ?? 70),
              rainfall_mm: Number(data.current.precipitation ?? 0),
            };
            setWeatherInput(updated);
            const alerts = await api.getWeatherAlerts(updated);
            setWeatherResult(alerts);
          }
        } catch {
          // keep manual values
        } finally {
          setGeoLoading(false);
        }
      },
      () => setGeoLoading(false)
    );
  };

  const handleWeatherSubmit = async (e) => {
    e.preventDefault();
    const res = await api.getWeatherAlerts(weatherInput);
    setWeatherResult(res);
  };

  const handleCropRecommend = async (e) => {
    e.preventDefault();
    const res = await api.recommendCrops(cropInput);
    setCropRecs(res.recommendations || []);
  };

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6">
      <div>
        <h1 className="flex items-center gap-2.5 text-3xl font-extrabold text-forest-950">
          <Sparkles className="h-7 w-7 text-harvest-500" />
          Smart Agricultural AI Advisory
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          AI Agricultural Assistant, Weather-Based Disease Alerts, and Environmental Crop Recommendation.
        </p>
      </div>

      {/* 1. AI Agricultural Assistant */}
      <section className="agro-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-forest-100 pb-4">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-forest-950">
            <MessageSquareText className="h-5 w-5 text-forest-700" />
            AI Agricultural Assistant ({lang.toUpperCase()})
          </h2>
          <input
            type="text"
            value={contextDisease}
            onChange={(e) => setContextDisease(e.target.value)}
            placeholder="Optional context (e.g., Tomato Late Blight)"
            className="rounded-xl border border-forest-200 px-3 py-1.5 text-xs"
          />
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {[
            "How do I manage Tomato Early Blight organically?",
            "What causes Potato Late Blight and how do I prevent it?",
            "How to control Apple Scab without chemical sprays?",
            "Symptoms of Tomato Yellow Leaf Curl Virus?",
          ].map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => setQuestion(prompt)}
              className="rounded-full bg-forest-50 px-3 py-1 text-xs font-semibold text-forest-800 hover:bg-forest-100"
            >
              {prompt}
            </button>
          ))}
        </div>

        <div className="mt-4 max-h-80 space-y-3 overflow-y-auto rounded-2xl bg-cream-100 p-4">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`rounded-2xl p-3.5 text-xs leading-relaxed ${
                m.role === "user"
                  ? "ml-auto max-w-xl bg-forest-800 text-white"
                  : "mr-auto max-w-3xl border border-forest-100 bg-white text-slate-800"
              }`}
            >
              <div className="whitespace-pre-line">{m.text}</div>
              {m.disclaimer && (
                <p className="mt-2 border-t border-forest-100 pt-2 text-[11px] font-semibold text-harvest-600">
                  {m.disclaimer}
                </p>
              )}
              {m.role === "assistant" && (
                <div className="mt-2">
                  <VoiceReader text={m.text} />
                </div>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleChatSend} className="mt-4 flex gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about plant symptoms, organic control, prevention..."
            className="flex-1 rounded-xl border border-forest-200 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
          />
          <button type="submit" disabled={chatLoading} className="agro-btn-primary">
            <Send className="h-4 w-4" />
            {chatLoading ? "Thinking..." : "Ask"}
          </button>
        </form>
      </section>

      {/* 2. Weather-Based Disease Alerts & 3. Crop Recommendation */}
      <div className="grid gap-8 lg:grid-cols-2">
        <section className="agro-card space-y-4 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-forest-950">
              <CloudSunRain className="h-5 w-5 text-forest-700" />
              Weather-Based Disease Alerts
            </h2>
            <button
              type="button"
              onClick={handleFetchLocalWeather}
              className="agro-btn-secondary py-1.5 px-3 text-xs"
            >
              <Compass className="h-3.5 w-3.5" />
              {geoLoading ? "Locating..." : "Use Local Weather"}
            </button>
          </div>

          <form onSubmit={handleWeatherSubmit} className="grid grid-cols-2 gap-3 text-xs">
            <div className="col-span-2">
              <label className="font-bold text-forest-900">Crop Filter</label>
              <select
                value={weatherInput.crop_name}
                onChange={(e) => setWeatherInput({ ...weatherInput, crop_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              >
                <option value="All">All Supported Crops</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.name}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="font-bold text-forest-900">Temp (°C)</label>
              <input
                type="number"
                value={weatherInput.temperature_c}
                onChange={(e) =>
                  setWeatherInput({ ...weatherInput, temperature_c: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold text-forest-900">Humidity (%)</label>
              <input
                type="number"
                value={weatherInput.humidity_percent}
                onChange={(e) =>
                  setWeatherInput({ ...weatherInput, humidity_percent: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold text-forest-900">Rainfall (mm)</label>
              <input
                type="number"
                value={weatherInput.rainfall_mm}
                onChange={(e) =>
                  setWeatherInput({ ...weatherInput, rainfall_mm: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold text-forest-900">Leaf Wetness (hrs)</label>
              <input
                type="number"
                value={weatherInput.leaf_wetness_hours}
                onChange={(e) =>
                  setWeatherInput({ ...weatherInput, leaf_wetness_hours: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <button type="submit" className="agro-btn-primary col-span-2 py-2.5">
              Evaluate Disease Risk
            </button>
          </form>

          {weatherResult && (
            <div className="space-y-2.5 pt-2">
              <div className="flex items-center justify-between rounded-xl bg-cream-100 px-3.5 py-2 text-xs font-bold">
                <span>Overall Outbreak Risk:</span>
                <span
                  className={`rounded-full px-2.5 py-0.5 ${
                    weatherResult.overall_risk === "Critical" || weatherResult.overall_risk === "High"
                      ? "bg-red-100 text-red-700"
                      : "bg-harvest-100 text-harvest-600"
                  }`}
                >
                  {weatherResult.overall_risk}
                </span>
              </div>
              <div className="max-h-72 space-y-2 overflow-y-auto">
                {weatherResult.alerts?.map((a) => (
                  <div key={a.disease_id} className="rounded-xl border border-forest-100 bg-white p-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-extrabold text-forest-950">
                        {a.crop_name} — {a.disease_name}
                      </span>
                      <span className="font-bold text-harvest-600">
                        {a.risk_level} ({a.risk_score}%)
                      </span>
                    </div>
                    <p className="mt-1 text-slate-600">{a.reasons.join(" • ")}</p>
                    <p className="mt-1 font-medium text-forest-800">Action: {a.preventive_action}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        {/* 3. Crop Recommendation */}
        <section className="agro-card space-y-4 p-6">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-forest-950">
            <Sprout className="h-5 w-5 text-forest-700" />
            Smart Crop Recommendation
          </h2>

          <form onSubmit={handleCropRecommend} className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="font-bold text-forest-900">Avg Temp (°C)</label>
              <input
                type="number"
                value={cropInput.temperature_c}
                onChange={(e) =>
                  setCropInput({ ...cropInput, temperature_c: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold text-forest-900">Humidity (%)</label>
              <input
                type="number"
                value={cropInput.humidity_percent}
                onChange={(e) =>
                  setCropInput({ ...cropInput, humidity_percent: Number(e.target.value) })
                }
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold text-forest-900">Soil pH</label>
              <input
                type="number"
                step="0.1"
                value={cropInput.soil_ph}
                onChange={(e) => setCropInput({ ...cropInput, soil_ph: Number(e.target.value) })}
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold text-forest-900">Soil Type</label>
              <select
                value={cropInput.soil_type}
                onChange={(e) => setCropInput({ ...cropInput, soil_type: e.target.value })}
                className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2"
              >
                <option value="loamy">Loamy</option>
                <option value="sandy">Sandy Loam</option>
                <option value="clay">Clay Loam</option>
                <option value="silt">Silt Loam</option>
              </select>
            </div>
            <button type="submit" className="agro-btn-primary col-span-2 py-2.5">
              Recommend Suitable Crops
            </button>
          </form>

          <div className="max-h-80 space-y-2.5 overflow-y-auto pt-1">
            {cropRecs.slice(0, 6).map((c) => (
              <div key={c.crop_id} className="rounded-xl border border-forest-100 bg-cream-100 p-3.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-extrabold text-forest-950">
                    {c.crop_name} <span className="text-xs font-normal italic text-slate-500">({c.scientific_name})</span>
                  </span>
                  <span className="rounded-full bg-forest-800 px-2.5 py-0.5 font-bold text-white">
                    {c.suitability_score}% Fit
                  </span>
                </div>
                <p className="mt-1 text-slate-700">{c.fit_reasons.join(" • ") || c.soil_types}</p>
                {c.key_diseases_to_watch?.length > 0 && (
                  <p className="mt-1 text-[11px] font-semibold text-harvest-600">
                    Watch-outs: {c.key_diseases_to_watch.join(", ")}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
