import React from "react";
import { Link } from "react-router-dom";
import { Leaf, Mail, MapPin, ShieldAlert } from "lucide-react";

export default function Footer() {
  return (
    <footer className="mt-16 border-t border-forest-200 bg-forest-950 text-forest-100">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-3">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-forest-800 text-harvest-300">
              <Leaf className="h-5 w-5" />
            </div>
            <span className="text-lg font-extrabold text-white">AgroVision AI</span>
          </div>
          <p className="mt-3 text-sm leading-relaxed text-forest-200">
            Smart Plant Disease Detection & Agricultural Advisory System combining MobileNetV2 deep
            learning, Grad-CAM explainability, and verified extension pathology references.
          </p>
        </div>

        <div>
          <h4 className="text-sm font-bold uppercase tracking-wider text-harvest-300">
            Quick Navigation
          </h4>
          <ul className="mt-3 space-y-2 text-sm text-forest-200">
            <li>
              <Link to="/detect" className="hover:text-white">
                Leaf Disease Detection
              </Link>
            </li>
            <li>
              <Link to="/encyclopedia" className="hover:text-white">
                Disease Encyclopedia
              </Link>
            </li>
            <li>
              <Link to="/treatments" className="hover:text-white">
                Treatment & Safety Guide
              </Link>
            </li>
            <li>
              <Link to="/advisory" className="hover:text-white">
                AI Assistant & Weather Alerts
              </Link>
            </li>
            <li>
              <Link to="/dashboard" className="hover:text-white">
                User Dashboard & PDF Reports
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <h4 className="text-sm font-bold uppercase tracking-wider text-harvest-300">
            Extension & Safety Notice
          </h4>
          <p className="mt-3 flex items-start gap-2 text-xs leading-relaxed text-forest-200">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-harvest-300" />
            AI predictions are preliminary decision-support outputs. Always verify with an
            agronomist and read registered product labels before applying chemical treatments.
          </p>
          <div className="mt-4 space-y-1 text-xs text-forest-300">
            <p className="flex items-center gap-2">
              <Mail className="h-3.5 w-3.5" /> support@agrovision-ai.local
            </p>
            <p className="flex items-center gap-2">
              <MapPin className="h-3.5 w-3.5" /> Agricultural AI Engineering Research Lab
            </p>
          </div>
        </div>
      </div>
      <div className="border-t border-forest-900 py-4 text-center text-xs text-forest-300">
        © {new Date().getFullYear()} AgroVision AI — Final-Year Engineering Project
      </div>
    </footer>
  );
}
