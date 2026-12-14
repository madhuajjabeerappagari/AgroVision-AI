import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import OfflineBanner from "./components/OfflineBanner";
import { AppProvider } from "./context/AppContext";
import { LanguageProvider } from "./context/LanguageContext";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import DetectPage from "./pages/DetectPage";
import EncyclopediaPage from "./pages/EncyclopediaPage";
import HistoryPage from "./pages/HistoryPage";
import HomePage from "./pages/HomePage";
import ResultPage from "./pages/ResultPage";
import SmartAdvisoryPage from "./pages/SmartAdvisoryPage";
import TreatmentsPage from "./pages/TreatmentsPage";
import UserDashboardPage from "./pages/UserDashboardPage";

export default function App() {
  return (
    <LanguageProvider>
      <AppProvider>
        <BrowserRouter>
          <div className="flex min-h-screen flex-col bg-cream-50">
            <OfflineBanner />
            <Navbar />
            <main className="flex-1">
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/detect" element={<DetectPage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/result" element={<ResultPage />} />
                <Route path="/result/:id" element={<ResultPage />} />
                <Route path="/encyclopedia" element={<EncyclopediaPage />} />
                <Route path="/treatments" element={<TreatmentsPage />} />
                <Route path="/advisory" element={<SmartAdvisoryPage />} />
                <Route path="/dashboard" element={<UserDashboardPage />} />
                <Route path="/admin" element={<AdminDashboardPage />} />
              </Routes>
            </main>
            <Footer />
          </div>
        </BrowserRouter>
      </AppProvider>
    </LanguageProvider>
  );
}
