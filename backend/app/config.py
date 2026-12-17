"""Application settings and path resolution."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _resolve_path(path_value: str) -> Path:
    p = Path(path_value)
    return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AgroVision AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'backend' / 'agrovision.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"
    SERVE_FRONTEND: bool = False

    MODEL_PATH: str = "./backend/models/experiments/phase2_mobilenetv2/agrovision_mobilenetv2_phase2.keras"
    CLASS_INDICES_PATH: str = "./backend/models/experiments/phase2_mobilenetv2/class_indices.json"
    METRICS_PATH: str = "./backend/models/experiments/phase2_mobilenetv2/evaluation_metrics.json"
    CONFUSION_MATRIX_PATH: str = "./backend/models/experiments/phase2_mobilenetv2/confusion_matrix.png"

    MAX_UPLOAD_MB: int = 10
    LOW_CONFIDENCE_THRESHOLD: float = 50.0
    UPLOAD_DIR: str = "./backend/uploads"
    GRADCAM_DIR: str = "./backend/gradcam_outputs"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def model_path_resolved(self) -> Path:
        return _resolve_path(self.MODEL_PATH)

    @property
    def class_indices_path_resolved(self) -> Path:
        return _resolve_path(self.CLASS_INDICES_PATH)

    @property
    def metrics_path_resolved(self) -> Path:
        return _resolve_path(self.METRICS_PATH)

    @property
    def confusion_matrix_path_resolved(self) -> Path:
        return _resolve_path(self.CONFUSION_MATRIX_PATH)

    @property
    def upload_dir_resolved(self) -> Path:
        p = _resolve_path(self.UPLOAD_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def gradcam_dir_resolved(self) -> Path:
        p = _resolve_path(self.GRADCAM_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
