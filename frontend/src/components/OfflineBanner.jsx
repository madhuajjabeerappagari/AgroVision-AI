import React from "react";
import { WifiOff } from "lucide-react";
import { useApp } from "../context/AppContext";
import { useLanguage } from "../context/LanguageContext";

export default function OfflineBanner() {
  const { isOnline } = useApp();
  const { t } = useLanguage();

  if (isOnline) return null;

  return (
    <div className="border-b border-harvest-300 bg-harvest-100 px-4 py-2 text-center text-xs font-semibold text-forest-950">
      <span className="inline-flex items-center gap-2">
        <WifiOff className="h-4 w-4 text-harvest-600" />
        {t("offlineNotice")}
      </span>
    </div>
  );
}
