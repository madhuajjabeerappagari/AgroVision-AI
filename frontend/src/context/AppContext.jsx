import React, { createContext, useContext, useEffect, useState } from "react";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [latestResult, setLatestResult] = useState(() => {
    try {
      const saved = localStorage.getItem("agrovision_latest_result");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  const saveLatestResult = (result) => {
    setLatestResult(result);
    try {
      localStorage.setItem("agrovision_latest_result", JSON.stringify(result));
    } catch {
      // Ignore storage quota errors
    }
  };

  return (
    <AppContext.Provider value={{ isOnline, latestResult, saveLatestResult }}>
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProvider");
  return ctx;
}
