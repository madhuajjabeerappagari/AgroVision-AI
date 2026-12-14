import React, { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Loader2,
  RefreshCw,
  Sparkles,
  Terminal,
  UploadCloud,
  X,
} from "lucide-react";
import { useApp } from "../context/AppContext";
import { useLanguage } from "../context/LanguageContext";
import { api } from "../services/api";

const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp", "image/jpg"];

export default function DetectPage() {
  const { t } = useLanguage();
  const { saveLatestResult } = useApp();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [crops, setCrops] = useState([]);
  const [cropSelected, setCropSelected] = useState("Auto-Detect");
  const [modelStatus, setModelStatus] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [setupInfo, setSetupInfo] = useState(null);

  // Camera state
  const [cameraOpen, setCameraOpen] = useState(searchParams.get("mode") === "camera");
  const [cameraError, setCameraError] = useState("");
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const fileInputRef = useRef(null);
  const mobileCameraRef = useRef(null);

  useEffect(() => {
    api.getCrops().then(setCrops).catch(() => {});
    api.getModelStatus().then(setModelStatus).catch(() => {});
    return () => stopCamera();
  }, []);

  useEffect(() => {
    if (cameraOpen) {
      startCamera();
    } else {
      stopCamera();
    }
  }, [cameraOpen]);

  const startCamera = async () => {
    setCameraError("");
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError("Live camera API is unavailable in this browser. Use 'Mobile Camera Capture' below.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch {
      setCameraError(
        "Camera permission denied or no camera detected. You can still upload a leaf photo or use mobile camera input."
      );
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  const handleFilePick = (file) => {
    setErrorMsg("");
    setSetupInfo(null);
    if (!file) return;

    if (!ALLOWED_TYPES.includes(file.type) && !/\.(jpe?g|png|webp)$/i.test(file.name)) {
      setErrorMsg("Unsupported file format. Please select a JPG, PNG, or WEBP leaf image.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setErrorMsg("Image exceeds 10 MB limit. Please choose a smaller photograph.");
      return;
    }

    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setCameraOpen(false);
  };

  const captureFromWebcam = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const captured = new File([blob], `camera_leaf_${Date.now()}.jpg`, { type: "image/jpeg" });
        handleFilePick(captured);
      },
      "image/jpeg",
      0.92
    );
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setErrorMsg("Please upload or capture a leaf image before running analysis.");
      return;
    }

    setLoading(true);
    setErrorMsg("");
    setSetupInfo(null);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("crop_selected", cropSelected);

      const response = await api.predictLeaf(formData);
      saveLatestResult(response);
      navigate(`/result/${response.record.id}`, { state: { result: response } });
    } catch (err) {
      if (err.status === 503 && err.payload?.detail?.error === "model_unavailable") {
        setSetupInfo(err.payload.detail);
      } else {
        setErrorMsg(err.message || "Analysis failed. Please check the image and backend server.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-forest-950">{t("detectTitle")}</h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-600">{t("detectSubtitle")}</p>
        </div>

        {modelStatus && (
          <div
            className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-bold ${
              modelStatus.available
                ? "border-forest-300 bg-forest-50 text-forest-800"
                : "border-harvest-400 bg-harvest-100 text-forest-950"
            }`}
          >
            {modelStatus.available ? (
              <CheckCircle2 className="h-4 w-4 text-forest-700" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-harvest-600" />
            )}
            {modelStatus.available
              ? `MobileNetV2 Ready (${modelStatus.num_classes} classes)`
              : "Model Not Trained Yet"}
          </div>
        )}
      </div>

      {/* Honest setup message when MobileNetV2 weights have not been trained yet */}
      {modelStatus && !modelStatus.available && (
        <div className="mt-6 rounded-2xl border border-harvest-400 bg-harvest-100/70 p-5 text-sm text-forest-950">
          <div className="flex items-start gap-3">
            <Terminal className="mt-0.5 h-5 w-5 shrink-0 text-harvest-600" />
            <div>
              <h2 className="font-bold">Trained PlantVillage Model Required</h2>
              <p className="mt-1 text-xs leading-relaxed text-slate-700">
                AgroVision AI never generates fake predictions. To enable real MobileNetV2
                inference and Grad-CAM heatmaps, prepare the PlantVillage dataset and train the
                model:
              </p>
              <pre className="mt-2 overflow-x-auto rounded-xl bg-forest-950 p-3 text-xs text-forest-100">
{`python -m ml.dataset_prep --raw-dir data/raw/PlantVillage
python -m ml.train --epochs-head 10 --epochs-finetune 10`}
              </pre>
            </div>
          </div>
        </div>
      )}

      <div className="mt-8 grid gap-6 lg:grid-cols-5">
        {/* Left: Upload & Camera Panel */}
        <div className="agro-card p-6 lg:col-span-3">
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => {
                setCameraOpen(false);
                fileInputRef.current?.click();
              }}
              className="agro-btn-primary"
            >
              <UploadCloud className="h-4 w-4" />
              Choose File
            </button>

            <button
              type="button"
              onClick={() => setCameraOpen((v) => !v)}
              className="agro-btn-accent"
            >
              <Camera className="h-4 w-4" />
              {cameraOpen ? "Close Live Camera" : "Live Camera"}
            </button>

            <button
              type="button"
              onClick={() => mobileCameraRef.current?.click()}
              className="agro-btn-secondary"
            >
              <Camera className="h-4 w-4" />
              Mobile Camera Input
            </button>

            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={(e) => handleFilePick(e.target.files?.[0])}
            />
            <input
              ref={mobileCameraRef}
              type="file"
              accept="image/*"
              capture="environment"
              className="hidden"
              onChange={(e) => handleFilePick(e.target.files?.[0])}
            />
          </div>

          {cameraOpen ? (
            <div className="mt-5 space-y-3">
              {cameraError ? (
                <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-xs text-red-700">
                  {cameraError}
                </div>
              ) : (
                <div className="relative overflow-hidden rounded-2xl border border-forest-200 bg-black">
                  <video ref={videoRef} autoPlay playsInline className="h-72 w-full object-cover" />
                  <div className="absolute bottom-3 left-0 right-0 flex justify-center gap-3">
                    <button type="button" onClick={captureFromWebcam} className="agro-btn-accent">
                      <Camera className="h-4 w-4" /> Capture Leaf Photo
                    </button>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFilePick(e.dataTransfer.files?.[0]);
              }}
              className="mt-5 flex min-h-[290px] flex-col items-center justify-center rounded-2xl border-2 border-dashed border-forest-300 bg-cream-100 p-6 text-center"
            >
              {previewUrl ? (
                <div className="relative w-full">
                  <img
                    src={previewUrl}
                    alt="Uploaded leaf preview"
                    className="mx-auto max-h-72 rounded-xl object-contain shadow-sm"
                  />
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedFile(null);
                      setPreviewUrl("");
                    }}
                    className="absolute right-2 top-2 rounded-full bg-white/90 p-1.5 text-slate-700 shadow hover:text-red-600"
                    title="Remove image"
                  >
                    <X className="h-4 w-4" />
                  </button>
                  <p className="mt-3 text-xs font-semibold text-forest-800">{selectedFile?.name}</p>
                </div>
              ) : (
                <>
                  <UploadCloud className="h-12 w-12 text-forest-600" />
                  <p className="mt-3 text-sm font-bold text-forest-950">
                    Drag & drop a leaf photograph here
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Supports JPG, JPEG, PNG, WEBP up to 10 MB
                  </p>
                </>
              )}
            </div>
          )}
        </div>

        {/* Right: Controls & Action */}
        <div className="agro-card flex flex-col justify-between p-6 lg:col-span-2">
          <div className="space-y-5">
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-forest-800">
                {t("selectCrop")}
              </label>
              <select
                value={cropSelected}
                onChange={(e) => setCropSelected(e.target.value)}
                className="mt-2 w-full rounded-xl border border-forest-200 bg-cream-50 px-3.5 py-2.5 text-sm font-semibold text-forest-950 focus:border-forest-600 focus:outline-none"
              >
                <option value="Auto-Detect">{t("autoDetect")}</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.name}>
                    {c.name} ({c.scientific_name})
                  </option>
                ))}
              </select>
            </div>

            <div className="rounded-xl bg-forest-50 p-4 text-xs leading-relaxed text-forest-900">
              <p className="font-bold">Tips for Best Accuracy:</p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700">
                <li>Place a single symptomatic leaf against a plain background.</li>
                <li>Use bright natural daylight without harsh flash glare.</li>
                <li>Keep lesions in sharp focus before capturing.</li>
              </ul>
            </div>

            {errorMsg && (
              <div className="rounded-xl border border-red-200 bg-red-50 p-3.5 text-xs font-semibold text-red-700">
                {errorMsg}
              </div>
            )}

            {setupInfo && (
              <div className="rounded-xl border border-harvest-400 bg-harvest-100 p-4 text-xs text-forest-950">
                <p className="font-bold">{setupInfo.message}</p>
                <ul className="mt-2 space-y-1 text-[11px]">
                  {setupInfo.setup_steps?.map((s) => (
                    <li key={s}>{s}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="mt-6 space-y-3">
            <button
              type="button"
              disabled={loading || !selectedFile}
              onClick={handleAnalyze}
              className="agro-btn-primary w-full py-3.5 text-base"
            >
              {loading ? (
                <>
                  <Loader2 className="h-5 w-5 animate-spin" />
                  {t("analyzingLabel")}
                </>
              ) : (
                <>
                  <Sparkles className="h-5 w-5 text-harvest-300" />
                  {t("analyzeBtn")}
                </>
              )}
            </button>

            <button
              type="button"
              onClick={() => api.getModelStatus().then(setModelStatus).catch(() => {})}
              className="agro-btn-secondary w-full text-xs"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh Model Status
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
