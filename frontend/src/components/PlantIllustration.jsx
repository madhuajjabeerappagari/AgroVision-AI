import React from "react";

export default function PlantIllustration() {
  return (
    <div className="relative mx-auto w-full max-w-md animate-float-slow">
      <div className="absolute -inset-4 rounded-3xl bg-gradient-to-tr from-forest-200/60 via-harvest-100/50 to-forest-100/60 blur-2xl" />
      <div className="relative overflow-hidden rounded-3xl border border-forest-200 bg-white/95 p-6 shadow-card">
        <svg viewBox="0 0 360 280" className="h-auto w-full" role="img" aria-label="AI Leaf Scan Illustration">
          <defs>
            <linearGradient id="leafGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#166534" />
              <stop offset="100%" stopColor="#4ade80" />
            </linearGradient>
            <linearGradient id="scanLine" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#facc15" stopOpacity="0" />
              <stop offset="50%" stopColor="#eab308" stopOpacity="0.9" />
              <stop offset="100%" stopColor="#facc15" stopOpacity="0" />
            </linearGradient>
          </defs>

          <rect x="16" y="16" width="328" height="248" rx="20" fill="#f7f9f2" stroke="#bbf7d0" strokeWidth="2" />

          {/* Corner viewfinder brackets */}
          <path d="M40 60 V40 H60" fill="none" stroke="#14532d" strokeWidth="3.5" strokeLinecap="round" />
          <path d="M300 40 H320 V60" fill="none" stroke="#14532d" strokeWidth="3.5" strokeLinecap="round" />
          <path d="M40 220 V240 H60" fill="none" stroke="#14532d" strokeWidth="3.5" strokeLinecap="round" />
          <path d="M300 240 H320 V220" fill="none" stroke="#14532d" strokeWidth="3.5" strokeLinecap="round" />

          {/* Leaf silhouette */}
          <path
            d="M180 56 C125 82 98 145 118 195 C135 224 162 232 180 232 C198 232 225 224 242 195 C262 145 235 82 180 56 Z"
            fill="url(#leafGrad)"
          />
          <path d="M180 68 V244" stroke="#dcfce7" strokeWidth="3" strokeLinecap="round" />
          <path d="M180 115 L142 96 M180 148 L132 126 M180 182 L140 162" stroke="#dcfce7" strokeWidth="2.2" strokeLinecap="round" />
          <path d="M180 115 L218 96 M180 148 L228 126 M180 182 L220 162" stroke="#dcfce7" strokeWidth="2.2" strokeLinecap="round" />

          {/* Grad-CAM Attention hotspot indicator */}
          <circle cx="206" cy="144" r="22" fill="#facc15" fillOpacity="0.35" stroke="#eab308" strokeWidth="2" strokeDasharray="4 3" />
          <circle cx="206" cy="144" r="9" fill="#ef4444" fillOpacity="0.55" />

          {/* Neural nodes */}
          <circle cx="72" cy="100" r="6" fill="#166534" />
          <circle cx="72" cy="145" r="6" fill="#eab308" />
          <circle cx="72" cy="190" r="6" fill="#22c55e" />
          <line x1="78" y1="100" x2="128" y2="124" stroke="#86efac" strokeWidth="1.5" strokeDasharray="3 3" />
          <line x1="78" y1="145" x2="116" y2="145" stroke="#fde047" strokeWidth="1.5" strokeDasharray="3 3" />
          <line x1="78" y1="190" x2="126" y2="174" stroke="#86efac" strokeWidth="1.5" strokeDasharray="3 3" />

          {/* Scan beam */}
          <rect x="44" y="138" width="272" height="5" rx="2.5" fill="url(#scanLine)" />
        </svg>

        <div className="mt-4 grid grid-cols-3 gap-2 text-center">
          <div className="rounded-xl bg-forest-50 p-2.5">
            <p className="text-[11px] font-medium text-forest-700">Backbone</p>
            <p className="text-xs font-extrabold text-forest-950">MobileNetV2</p>
          </div>
          <div className="rounded-xl bg-harvest-100 p-2.5">
            <p className="text-[11px] font-medium text-harvest-600">Explainability</p>
            <p className="text-xs font-extrabold text-forest-950">Grad-CAM</p>
          </div>
          <div className="rounded-xl bg-forest-50 p-2.5">
            <p className="text-[11px] font-medium text-forest-700">Input</p>
            <p className="text-xs font-extrabold text-forest-950">224×224 RGB</p>
          </div>
        </div>
      </div>
    </div>
  );
}
