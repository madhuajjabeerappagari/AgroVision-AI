import React, { useEffect, useState } from "react";
import { Volume2, VolumeX } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

export default function VoiceReader({ text, className = "" }) {
  const [speaking, setSpeaking] = useState(false);
  const { currentLangMeta, t } = useLanguage();
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;

  useEffect(() => {
    return () => {
      if (supported) {
        window.speechSynthesis.cancel();
      }
    };
  }, [supported]);

  if (!supported || !text) return null;

  const handleToggle = () => {
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = currentLangMeta.speechLang || "en-IN";
    utterance.rate = 0.96;
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  return (
    <button
      type="button"
      onClick={handleToggle}
      className={`inline-flex items-center gap-2 rounded-xl border border-forest-200 bg-forest-50 px-3.5 py-2 text-xs font-bold text-forest-900 hover:bg-forest-100 transition-colors ${className}`}
    >
      {speaking ? <VolumeX className="h-4 w-4 text-red-600" /> : <Volume2 className="h-4 w-4 text-forest-700" />}
      {speaking ? t("stopReading") : t("readAloud")}
    </button>
  );
}
