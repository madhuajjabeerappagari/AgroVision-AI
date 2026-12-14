import React, { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import {
  BookOpen,
  Camera,
  Globe,
  History,
  Home,
  LayoutDashboard,
  Leaf,
  Menu,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  WifiOff,
  X,
} from "lucide-react";
import { LANGUAGES } from "../i18n/translations";
import { useLanguage } from "../context/LanguageContext";
import { useApp } from "../context/AppContext";

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const { lang, changeLanguage, t } = useLanguage();
  const { isOnline } = useApp();

  const navItems = [
    { to: "/", label: t("navHome"), icon: Home },
    { to: "/detect", label: t("navDetect"), icon: Camera },
    { to: "/history", label: t("navHistory"), icon: History },
    { to: "/encyclopedia", label: t("navEncyclopedia"), icon: BookOpen },
    { to: "/treatments", label: t("navTreatments"), icon: Stethoscope },
    { to: "/advisory", label: t("navAdvisory"), icon: Sparkles },
    { to: "/dashboard", label: t("navDashboard"), icon: LayoutDashboard },
    { to: "/admin", label: t("navAdmin"), icon: ShieldCheck },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-forest-100 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-800 text-harvest-300 shadow-sm">
            <Leaf className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-extrabold tracking-tight text-forest-950">
              {t("brand")}
            </span>
            <span className="hidden text-[11px] font-medium text-forest-700 sm:block">
              Plant Pathology & Advisory
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 lg:flex">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-semibold transition-colors ${
                  isActive
                    ? "bg-forest-800 text-white"
                    : "text-slate-700 hover:bg-forest-50 hover:text-forest-900"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          {!isOnline && (
            <span className="hidden items-center gap-1 rounded-full bg-harvest-100 px-2.5 py-1 text-xs font-semibold text-harvest-600 sm:inline-flex">
              <WifiOff className="h-3.5 w-3.5" />
              Offline
            </span>
          )}

          <div className="flex items-center gap-1 rounded-xl border border-forest-200 bg-cream-100 px-2 py-1">
            <Globe className="h-4 w-4 text-forest-800" />
            <select
              aria-label="Language"
              value={lang}
              onChange={(e) => changeLanguage(e.target.value)}
              className="bg-transparent text-xs font-semibold text-forest-950 focus:outline-none"
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            className="rounded-xl border border-forest-100 p-2 text-forest-900 lg:hidden"
            aria-label="Toggle Menu"
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {open && (
        <div className="border-t border-forest-100 bg-white px-4 py-3 lg:hidden">
          <div className="grid grid-cols-2 gap-2">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold ${
                    isActive ? "bg-forest-800 text-white" : "bg-cream-100 text-forest-950"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
          </div>
        </div>
      )}
    </header>
  );
}
