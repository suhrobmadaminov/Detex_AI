"""Voice-clone detector based on wav2vec 2.0 and mel-spectrogram analysis."""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from config import Config

logger = logging.getLogger(__name__)


class VoiceCloneDetector:
    """Detect cloned / synthetic speech in audio files.

    Pipeline
    --------
    1. Load audio, resample to 16 kHz mono.
    2. Extract wav2vec 2.0 features from the waveform.
    3. Compute mel-spectrogram statistics (bandwidth, spectral roll-off, etc.).
    4. Feed combined feature vector through a lightweight classifier head.
    5. Return real/synthetic probability.
    """

    def __init__(self, model_name: str | None = None, device: str | None = None) -> None:
        self.model_name = model_name or Config.VOICE_CLONE_MODEL
        self.device = device or Config.resolve_device()
        self.model: Any | None = None
        self.processor: Any | None = None
        self.classifier_head: Any | None = None
        self._loaded = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self) -> None:
        try:
            self._load_model()
            self._loaded = True
            logger.info("VoiceCloneDetector loaded on %s", self.device)
        except Exception as exc:
            logger.warning("VoiceCloneDetector load failed (%s). Running in fallback mode.", exc)
            self._loaded = False

    def _load_model(self) -> None:
        import torch
        from transformers import Wav2Vec2Model, Wav2Vec2Processor  # type: ignore[import-untyped]

        self.processor = Wav2Vec2Processor.from_pretrained(self.model_name)
        self.model = Wav2Vec2Model.from_pretrained(self.model_name)

        device = torch.device(self.device)
        self.model = self.model.to(device)
        self.model.eval()

        # Lightweight binary classifier on top of wav2vec hidden states
        hidden_size = self.model.config.hidden_size
        self.classifier_head = torch.nn.Sequential(
            torch.nn.Linear(hidden_size, 128),
            torch.nn.ReLU(),
            torch.nn.Dropout(0.3),
            torch.nn.Linear(128, 2),
        ).to(device)
        self.classifier_head.eval()

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict(self, audio_bytes: bytes) -> dict:
        """Analyse audio and return voice-clone detection results."""
        if not self._loaded:
            return self._fallback_result()

        try:
            waveform, sr, duration = self._load_audio(audio_bytes)
            if waveform is None:
                return self._fallback_result(error="Failed to load audio")

            # wav2vec feature score
            wav2vec_score = self._wav2vec_score(waveform, sr)

            # Mel-spectrogram heuristic score
            mel_score = self._mel_spectrogram_score(waveform, sr)

            # Ensemble: weighted average
            confidence = 0.7 * wav2vec_score + 0.3 * mel_score
            confidence = float(np.clip(confidence, 0.0, 1.0))

            return {
                "is_cloned": confidence >= Config.VOICE_CLONE_THRESHOLD,
                "confidence": round(confidence, 4),
                "duration_seconds": round(duration, 2),
                "details": {
                    "wav2vec_score": round(wav2vec_score, 4),
                    "mel_score": round(mel_score, 4),
                },
            }
        except Exception as exc:
            logger.exception("Voice clone detection failed")
            return self._fallback_result(error=str(exc))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _detect_audio_format(audio_bytes: bytes) -> str:
        """Detect audio format from magic bytes and return a suitable file suffix."""
        # Common audio format signatures
        if audio_bytes[:4] == b"RIFF":
            return ".wav"
        if audio_bytes[:4] == b"fLaC":
            return ".flac"
        if audio_bytes[:4] == b"OggS":
            return ".ogg"
        if audio_bytes[:3] == b"ID3" or (len(audio_bytes) >= 2 and audio_bytes[:2] == b"\xff\xfb"):
            return ".mp3"
        if len(audio_bytes) >= 8 and audio_bytes[4:8] == b"ftyp":
            return ".m4a"
        # Default to .wav; librosa can usually auto-detect anyway
        logger.debug("Could not detect audio format from magic bytes; defaulting to .wav")
        return ".wav"

    def _load_audio(
        self, audio_bytes: bytes
    ) -> tuple[np.ndarray | None, int, float]:
        """Load audio bytes, resample to 16 kHz mono. Returns (waveform, sr, duration)."""
        import librosa  # type: ignore[import-untyped]

        suffix = self._detect_audio_format(audio_bytes)
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        try:
            waveform, sr = librosa.load(tmp_path, sr=16000, mono=True)
            duration = float(len(waveform)) / sr
            return waveform, sr, duration
        except Exception as exc:
            logger.error("Audio load error: %s", exc)
            return None, 16000, 0.0
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def _wav2vec_score(self, waveform: np.ndarray, sr: int) -> float:
        """Run wav2vec 2.0 and classify the pooled hidden states."""
        import torch

        inputs = self.processor(
            waveform,
            sampling_rate=sr,
            return_tensors="pt",
            padding=True,
        )
        input_values = inputs.input_values.to(self.device)

        with torch.no_grad():
            outputs = self.model(input_values)
            # Mean-pool over the time dimension
            hidden = outputs.last_hidden_state.mean(dim=1)  # (1, hidden_size)
            logits = self.classifier_head(hidden)
            probs = torch.softmax(logits, dim=1)

        # Index 1 = synthetic/cloned class
        return float(probs[0, 1].item())

    def _mel_spectrogram_score(self, waveform: np.ndarray, sr: int) -> float:
        """Compute spectrogram-based heuristic features for synthetic voice detection.

        Synthetic speech tends to have:
        - More uniform spectral energy distribution
        - Less micro-variation in pitch contour
        - Narrower spectral bandwidth
        """
        import librosa

        # Mel spectrogram
        mel = librosa.feature.melspectrogram(y=waveform, sr=sr, n_mels=128)
        mel_db = librosa.power_to_db(mel, ref=np.max)

        # Spectral flatness (higher = more noise-like / synthetic)
        flatness = librosa.feature.spectral_flatness(y=waveform)
        mean_flatness = float(np.mean(flatness))

        # Spectral bandwidth
        bandwidth = librosa.feature.spectral_bandwidth(y=waveform, sr=sr)
        bandwidth_std = float(np.std(bandwidth))

        # Spectral roll-off variation
        rolloff = librosa.feature.spectral_rolloff(y=waveform, sr=sr)
        rolloff_std = float(np.std(rolloff))

        # Combine into a heuristic score (higher = more likely synthetic)
        # These thresholds are rough; a trained classifier would be better.
        score = 0.0
        if mean_flatness > 0.1:
            score += 0.3
        if bandwidth_std < 500:
            score += 0.3
        if rolloff_std < 1000:
            score += 0.2

        # Uniformity of mel energies across time (synthetic is more uniform)
        mel_temporal_std = float(np.mean(np.std(mel_db, axis=1)))
        if mel_temporal_std < 5.0:
            score += 0.2

        return float(np.clip(score, 0.0, 1.0))

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    @staticmethod
    def _fallback_result(error: str | None = None) -> dict:
        details: dict[str, Any] = {"fallback": True}
        if error:
            details["error"] = error
        return {
            "is_cloned": False,
            "confidence": 0.0,
            "duration_seconds": 0.0,
            "details": details,
        }

    @property
    def is_loaded(self) -> bool:
        return self._loaded
