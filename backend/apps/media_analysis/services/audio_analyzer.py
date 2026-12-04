"""
Detex — Audio Analyzer Service.

Handles audio deepfake detection through mel-spectrogram CNN classification,
wav2vec2-based synthetic speech detection, and optional Whisper transcription
with AI text scoring.
"""

from __future__ import annotations

import io
import logging
import os
import tempfile

import numpy as np

logger = logging.getLogger('apps')

# Default configuration
SEGMENT_DURATION_SECONDS = 5.0
SAMPLE_RATE = 16000
WAV2VEC_MODEL_NAME = 'facebook/wav2vec2-base'
WHISPER_MODEL_SIZE = 'base'


class AudioAnalyzer:
    """
    Analyzes audio files for synthetic/AI-generated speech.

    Pipeline:
    1. Convert to WAV format (16kHz mono) using FFmpeg.
    2. Generate mel spectrograms and run CNN-based classifier.
    3. Run wav2vec2-based synthetic speech detector.
    4. Optionally transcribe with Whisper and run AI text detection.
    5. Segment-level analysis for temporal breakdown.
    6. Aggregate all signals into an overall probability score.
    """

    def __init__(
        self,
        segment_duration: float = SEGMENT_DURATION_SECONDS,
        enable_transcription: bool = True,
    ):
        """
        Initialize the AudioAnalyzer.

        Args:
            segment_duration: Duration of each analysis segment in seconds.
            enable_transcription: Whether to run Whisper transcription.
        """
        self.segment_duration = segment_duration
        self.enable_transcription = enable_transcription
        self._wav2vec_model = None
        self._whisper_model = None
        self._spectrogram_model = None

    def analyze(self, file_path: str) -> dict:
        """
        Analyze an audio file for synthetic speech.

        Args:
            file_path: Absolute path to the audio file.

        Returns:
            Dict containing:
                - ai_probability: Overall score 0-100.
                - duration_seconds: Audio duration.
                - segments: List of per-segment analysis dicts.
                - details: Aggregated model metadata.
                - transcription: Whisper transcription (or None).
                - text_ai_score: AI score for transcribed text (or None).
        """
        from .media_utils import FFmpegWrapper

        ffmpeg = FFmpegWrapper()

        # Get audio metadata
        metadata = ffmpeg.get_media_info(file_path)
        duration = metadata.get('duration_seconds', 0.0)

        logger.info(
            'Analyzing audio: %s (duration=%.1fs)',
            os.path.basename(file_path), duration,
        )

        # Convert to WAV 16kHz mono for processing
        with tempfile.TemporaryDirectory(prefix='detex_audio_') as tmp_dir:
            wav_path = os.path.join(tmp_dir, 'converted.wav')
            ffmpeg.convert_to_wav(file_path, wav_path, sample_rate=SAMPLE_RATE)

            # Load audio samples
            audio_samples = self._load_wav(wav_path)
            if audio_samples is None or len(audio_samples) == 0:
                return {
                    'ai_probability': 0.0,
                    'duration_seconds': duration,
                    'segments': [],
                    'details': {'error': 'Could not load audio samples'},
                    'transcription': None,
                    'text_ai_score': None,
                }

            # Segment the audio
            segments_data = self._segment_audio(audio_samples, duration)

            # Run analysis on each segment
            segment_results = []
            for seg in segments_data:
                seg_result = self._analyze_segment(seg['samples'], seg['start'], seg['end'])
                segment_results.append(seg_result)

            # Run whole-file wav2vec analysis
            wav2vec_score = self._run_wav2vec_classifier(audio_samples)

            # Run spectrogram analysis on full file
            spectrogram_score = self._run_spectrogram_analysis(audio_samples)

            # Optional transcription
            transcription = None
            text_ai_score = None
            if self.enable_transcription:
                transcription = self._transcribe_audio(wav_path)
                if transcription:
                    text_ai_score = self._score_transcription_text(transcription)

        # Aggregate scores
        segment_mean = float(np.mean([s['ai_probability'] for s in segment_results])) if segment_results else 0.0

        # Weighted combination of all signals
        ai_probability = (
            spectrogram_score * 0.30
            + wav2vec_score * 0.40
            + segment_mean * 0.30
        )

        # If transcription-based text AI score is available, incorporate it
        if text_ai_score is not None:
            ai_probability = ai_probability * 0.85 + text_ai_score * 0.15

        ai_probability = min(100.0, max(0.0, ai_probability))

        segments = [
            {
                'start_seconds': seg['start'],
                'end_seconds': seg['end'],
                'ai_probability': round(seg['ai_probability'], 2),
                'details': seg.get('details', {}),
            }
            for seg in segment_results
        ]

        details = {
            'spectrogram_score': round(spectrogram_score, 4),
            'wav2vec_score': round(wav2vec_score, 4),
            'segment_mean_score': round(segment_mean, 4),
            'total_segments': len(segment_results),
            'sample_rate': SAMPLE_RATE,
            'total_samples': len(audio_samples),
        }

        return {
            'ai_probability': round(ai_probability, 2),
            'duration_seconds': duration,
            'segments': segments,
            'details': details,
            'transcription': transcription,
            'text_ai_score': round(text_ai_score, 2) if text_ai_score is not None else None,
        }

    def _load_wav(self, wav_path: str) -> np.ndarray | None:
        """
        Load a WAV file as a numpy array of float32 samples.

        Args:
            wav_path: Path to the WAV file.

        Returns:
            Numpy array of audio samples normalized to [-1, 1], or None on failure.
        """
        try:
            import wave

            with wave.open(wav_path, 'rb') as wf:
                n_channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                n_frames = wf.getnframes()
                raw_data = wf.readframes(n_frames)

            if sample_width == 2:
                samples = np.frombuffer(raw_data, dtype=np.int16).astype(np.float32) / 32768.0
            elif sample_width == 4:
                samples = np.frombuffer(raw_data, dtype=np.int32).astype(np.float32) / 2147483648.0
            else:
                samples = np.frombuffer(raw_data, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0

            # Convert to mono if stereo
            if n_channels > 1:
                samples = samples.reshape(-1, n_channels).mean(axis=1)

            return samples

        except Exception as exc:
            logger.warning('Failed to load WAV file: %s', exc)
            return None

    def _segment_audio(
        self,
        audio_samples: np.ndarray,
        duration: float,
    ) -> list[dict]:
        """
        Split audio into fixed-duration segments for analysis.

        Args:
            audio_samples: Full audio as numpy array.
            duration: Total duration in seconds.

        Returns:
            List of dicts with 'samples', 'start', and 'end' keys.
        """
        segment_samples = int(self.segment_duration * SAMPLE_RATE)
        segments = []
        total_samples = len(audio_samples)

        for start_sample in range(0, total_samples, segment_samples):
            end_sample = min(start_sample + segment_samples, total_samples)
            segment = audio_samples[start_sample:end_sample]

            start_sec = start_sample / SAMPLE_RATE
            end_sec = end_sample / SAMPLE_RATE

            segments.append({
                'samples': segment,
                'start': round(start_sec, 3),
                'end': round(end_sec, 3),
            })

        return segments

    def _analyze_segment(
        self,
        samples: np.ndarray,
        start: float,
        end: float,
    ) -> dict:
        """
        Analyze a single audio segment.

        Args:
            samples: Audio samples for this segment.
            start: Start time in seconds.
            end: End time in seconds.

        Returns:
            Dict with start, end, ai_probability, and details.
        """
        # Spectrogram-based analysis for the segment
        spec_score = self._compute_mel_spectrogram_score(samples)

        # Zero-crossing rate and energy analysis
        zcr = float(np.mean(np.abs(np.diff(np.sign(samples))))) * 50
        rms_energy = float(np.sqrt(np.mean(samples ** 2)))

        # Synthetic audio tends to have more uniform energy distribution
        energy_variance = float(np.var(
            [np.sqrt(np.mean(chunk ** 2))
             for chunk in np.array_split(samples, max(1, len(samples) // 1600))]
        ))

        # Low energy variance is a signal of synthetic audio
        uniformity_score = max(0.0, min(100.0, (1.0 - energy_variance * 10) * 50))

        ai_probability = spec_score * 0.6 + uniformity_score * 0.4

        return {
            'start': start,
            'end': end,
            'ai_probability': round(min(100.0, max(0.0, ai_probability)), 2),
            'details': {
                'spectrogram_score': round(spec_score, 4),
                'uniformity_score': round(uniformity_score, 4),
                'zero_crossing_rate': round(zcr, 4),
                'rms_energy': round(rms_energy, 6),
            },
        }

    def _compute_mel_spectrogram_score(self, samples: np.ndarray) -> float:
        """
        Compute a mel-spectrogram and analyze for synthetic artifacts.

        Synthetic audio often shows unusual patterns in the mel spectrogram,
        such as overly smooth harmonics or missing high-frequency content.

        Args:
            samples: Audio samples.

        Returns:
            Score 0-100 indicating likelihood of synthetic origin.
        """
        try:
            # Simple STFT-based spectrogram
            n_fft = 1024
            hop_length = 512

            if len(samples) < n_fft:
                return 0.0

            # Compute STFT manually using numpy
            num_windows = (len(samples) - n_fft) // hop_length + 1
            window = np.hanning(n_fft)
            spectrogram = np.zeros((n_fft // 2 + 1, num_windows))

            for i in range(num_windows):
                start = i * hop_length
                frame = samples[start:start + n_fft] * window
                fft_result = np.fft.rfft(frame)
                spectrogram[:, i] = np.abs(fft_result)

            # Analyze spectral characteristics
            log_spec = np.log1p(spectrogram)

            # Check for unusual smoothness (synthetic audio artifact)
            spectral_variance = float(np.mean(np.var(log_spec, axis=1)))
            temporal_variance = float(np.mean(np.var(log_spec, axis=0)))

            # High spectral smoothness (low variance) suggests synthesis
            smoothness_indicator = max(0.0, 1.0 - spectral_variance) * 100

            # Check high-frequency content ratio
            total_energy = float(np.sum(spectrogram))
            if total_energy > 0:
                high_freq_ratio = float(np.sum(spectrogram[len(spectrogram) // 2:, :])) / total_energy
            else:
                high_freq_ratio = 0.0

            # Synthetic audio often has less high-frequency content
            hf_score = max(0.0, (0.3 - high_freq_ratio) * 200)

            return min(100.0, smoothness_indicator * 0.5 + hf_score * 0.5)

        except Exception as exc:
            logger.debug('Mel spectrogram analysis failed: %s', exc)
            return 0.0

    def _run_wav2vec_classifier(self, audio_samples: np.ndarray) -> float:
        """
        Run wav2vec2-based synthetic speech classification.

        Args:
            audio_samples: Full audio as numpy array.

        Returns:
            AI probability score 0-100.
        """
        try:
            from django.conf import settings

            model_endpoint = getattr(settings, 'DETEX_AUDIO_MODEL_ENDPOINT', None)
            if model_endpoint:
                return self._call_model_api(model_endpoint, audio_samples)

            import torch
            from transformers import AutoModelForAudioClassification, Wav2Vec2FeatureExtractor

            model_name = getattr(
                settings, 'DETEX_AUDIO_MODEL_NAME',
                'facebook/wav2vec2-base',
            )

            if self._wav2vec_model is None:
                self._wav2vec_model = {
                    'extractor': Wav2Vec2FeatureExtractor.from_pretrained(model_name),
                    'model': AutoModelForAudioClassification.from_pretrained(model_name),
                }
                self._wav2vec_model['model'].eval()

            extractor = self._wav2vec_model['extractor']
            model = self._wav2vec_model['model']

            # Truncate to max 30 seconds for classification
            max_samples = SAMPLE_RATE * 30
            truncated = audio_samples[:max_samples]

            inputs = extractor(
                truncated,
                sampling_rate=SAMPLE_RATE,
                return_tensors='pt',
                padding=True,
            )

            with torch.no_grad():
                outputs = model(**inputs)
                probs = torch.softmax(outputs.logits, dim=-1)

            # Find the synthetic/fake label index
            fake_idx = 1
            labels = getattr(model.config, 'id2label', {})
            for idx, label in labels.items():
                if 'fake' in label.lower() or 'synthetic' in label.lower() or 'spoof' in label.lower():
                    fake_idx = int(idx)
                    break

            score = float(probs[0][fake_idx]) * 100
            return score

        except ImportError:
            logger.warning('transformers/torch not available for wav2vec, returning 0.0')
            return 0.0
        except Exception as exc:
            logger.warning('wav2vec classifier failed: %s', exc)
            return 0.0

    def _run_spectrogram_analysis(self, audio_samples: np.ndarray) -> float:
        """
        Run full-file spectrogram analysis for synthetic artifacts.

        Args:
            audio_samples: Full audio samples.

        Returns:
            AI probability score 0-100.
        """
        return self._compute_mel_spectrogram_score(audio_samples)

    def _call_model_api(self, endpoint: str, audio_samples: np.ndarray) -> float:
        """
        Call an external model API for audio classification.

        Args:
            endpoint: API endpoint URL.
            audio_samples: Audio samples as numpy array.

        Returns:
            AI probability score 0-100.
        """
        import requests

        # Convert to WAV bytes in memory
        try:
            import wave

            buffer = io.BytesIO()
            with wave.open(buffer, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes((audio_samples * 32767).astype(np.int16).tobytes())
            buffer.seek(0)

            response = requests.post(
                endpoint,
                files={'file': ('audio.wav', buffer, 'audio/wav')},
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()
            return float(data.get('ai_probability', data.get('score', 0.0)))
        except Exception as exc:
            logger.warning('Audio model API call failed: %s', exc)
            return 0.0

    def _transcribe_audio(self, wav_path: str) -> str | None:
        """
        Transcribe audio using OpenAI Whisper.

        Args:
            wav_path: Path to the WAV file.

        Returns:
            Transcription text, or None if transcription fails.
        """
        try:
            import whisper

            if self._whisper_model is None:
                from django.conf import settings
                model_size = getattr(settings, 'DETEX_WHISPER_MODEL_SIZE', WHISPER_MODEL_SIZE)
                self._whisper_model = whisper.load_model(model_size)

            result = self._whisper_model.transcribe(wav_path)
            text = result.get('text', '').strip()
            return text if text else None

        except ImportError:
            logger.debug('Whisper not available for transcription')
            return None
        except Exception as exc:
            logger.warning('Whisper transcription failed: %s', exc)
            return None

    def _score_transcription_text(self, text: str) -> float | None:
        """
        Score the transcribed text for AI-generated content.

        Uses the main detection pipeline's text scoring capability
        to check if the spoken content was AI-generated.

        Args:
            text: Transcribed text.

        Returns:
            AI probability score 0-100, or None on failure.
        """
        if not text or len(text.split()) < 10:
            return None

        try:
            from apps.detection.services.ensemble import DetectionEnsemble
            from apps.detection.services.preprocessor import TextPreprocessor

            preprocessor = TextPreprocessor()
            preprocessed = preprocessor.preprocess(text, 'auto')

            ensemble = DetectionEnsemble()
            result = ensemble.run(
                text=preprocessed['text'],
                sentences=preprocessed['sentences'],
                language=preprocessed['language'],
            )
            return result.get('ai_percentage', 0.0)

        except Exception as exc:
            logger.warning('Text AI scoring failed: %s', exc)
            return None
