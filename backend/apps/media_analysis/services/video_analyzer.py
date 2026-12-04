"""
Detex — Video Analyzer Service.

Handles video deepfake detection by extracting key frames, running
per-frame ViT-based classification, and performing temporal aggregation
to produce an overall synthetic probability score.
"""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

import numpy as np

logger = logging.getLogger('apps')

# Default configuration
DEFAULT_FRAME_INTERVAL_SECONDS = 1.0
MAX_FRAMES = 300
FACE_DETECTION_CONFIDENCE_THRESHOLD = 0.5
VIT_MODEL_NAME = 'deepfake-vit-base'


class VideoAnalyzer:
    """
    Analyzes video files for deepfake/AI-generated content.

    Pipeline:
    1. Extract key frames at regular intervals using FFmpeg.
    2. Detect faces in each frame.
    3. Run ViT-based classifier on each frame (face region or full frame).
    4. Analyze temporal consistency across frames.
    5. Aggregate per-frame scores with weighted averaging.
    """

    def __init__(
        self,
        frame_interval: float = DEFAULT_FRAME_INTERVAL_SECONDS,
        max_frames: int = MAX_FRAMES,
    ):
        """
        Initialize the VideoAnalyzer.

        Args:
            frame_interval: Time interval in seconds between extracted frames.
            max_frames: Maximum number of frames to extract and analyze.
        """
        self.frame_interval = frame_interval
        self.max_frames = max_frames
        self._model = None
        self._face_detector = None

    def analyze(self, file_path: str) -> dict:
        """
        Analyze a video file for deepfake content.

        Args:
            file_path: Absolute path to the video file.

        Returns:
            Dict containing:
                - ai_probability: Overall score 0-100.
                - duration_seconds: Video duration.
                - frames: List of per-frame analysis dicts.
                - details: Aggregated model metadata.
                - heatmap_url: URL to manipulation heatmap (if generated).
        """
        from .media_utils import FFmpegWrapper

        ffmpeg = FFmpegWrapper()

        # Get video metadata
        metadata = ffmpeg.get_media_info(file_path)
        duration = metadata.get('duration_seconds', 0.0)

        logger.info(
            'Analyzing video: %s (duration=%.1fs)',
            os.path.basename(file_path), duration,
        )

        # Extract frames
        with tempfile.TemporaryDirectory(prefix='detex_video_') as tmp_dir:
            frame_paths = ffmpeg.extract_frames(
                file_path,
                output_dir=tmp_dir,
                interval_seconds=self.frame_interval,
                max_frames=self.max_frames,
            )

            if not frame_paths:
                logger.warning('No frames extracted from video: %s', file_path)
                return {
                    'ai_probability': 0.0,
                    'duration_seconds': duration,
                    'frames': [],
                    'details': {'error': 'No frames could be extracted'},
                    'heatmap_url': None,
                }

            # Analyze each frame
            frame_results = []
            for idx, frame_path in enumerate(frame_paths):
                frame_result = self._analyze_frame(frame_path, idx)
                frame_results.append(frame_result)

        # Temporal consistency analysis
        temporal_score = self._analyze_temporal_consistency(frame_results)

        # Aggregate per-frame scores
        ai_probability = self._aggregate_frame_scores(frame_results, temporal_score)

        # Build per-frame output
        frames = [
            {
                'frame_number': fr['frame_number'],
                'timestamp_seconds': fr['frame_number'] * self.frame_interval,
                'ai_probability': fr['ai_probability'],
                'face_detected': fr['face_detected'],
                'details': fr.get('details', {}),
            }
            for fr in frame_results
        ]

        details = {
            'total_frames_analyzed': len(frame_results),
            'frames_with_faces': sum(1 for fr in frame_results if fr['face_detected']),
            'temporal_consistency_score': temporal_score,
            'frame_score_mean': float(np.mean([fr['ai_probability'] for fr in frame_results])),
            'frame_score_std': float(np.std([fr['ai_probability'] for fr in frame_results])),
            'frame_score_max': float(np.max([fr['ai_probability'] for fr in frame_results])),
            'model': VIT_MODEL_NAME,
        }

        return {
            'ai_probability': round(ai_probability, 2),
            'duration_seconds': duration,
            'frames': frames,
            'details': details,
            'heatmap_url': None,
        }

    def _analyze_frame(self, frame_path: str, frame_number: int) -> dict:
        """
        Analyze a single extracted frame for deepfake indicators.

        Args:
            frame_path: Path to the frame image file.
            frame_number: Sequential frame index.

        Returns:
            Dict with frame_number, ai_probability, face_detected, details.
        """
        try:
            from PIL import Image

            img = Image.open(frame_path).convert('RGB')

            # Face detection
            face_detected, face_region = self._detect_face(img)

            # Run classifier on face region if detected, otherwise full frame
            analysis_region = face_region if face_detected and face_region else img

            # ViT classification
            vit_score = self._run_vit_classifier(analysis_region)

            # Frequency domain analysis on the frame
            freq_score = self._run_frequency_analysis(img)

            # Weighted combination
            if face_detected:
                ai_probability = vit_score * 0.7 + freq_score * 0.3
            else:
                ai_probability = vit_score * 0.5 + freq_score * 0.5

            return {
                'frame_number': frame_number,
                'ai_probability': round(ai_probability, 2),
                'face_detected': face_detected,
                'details': {
                    'vit_score': round(vit_score, 4),
                    'frequency_score': round(freq_score, 4),
                },
            }

        except Exception as exc:
            logger.warning('Frame %d analysis failed: %s', frame_number, exc)
            return {
                'frame_number': frame_number,
                'ai_probability': 0.0,
                'face_detected': False,
                'details': {'error': str(exc)},
            }

    def _detect_face(self, image) -> tuple[bool, object | None]:
        """
        Detect faces in the given PIL image.

        Args:
            image: PIL Image object.

        Returns:
            Tuple of (face_detected, cropped_face_region_or_None).
        """
        try:
            img_array = np.array(image)

            # Use OpenCV's DNN-based face detector for reliability
            import cv2

            if self._face_detector is None:
                proto_path = os.path.join(
                    os.path.dirname(__file__), '..', 'models', 'deploy.prototxt',
                )
                model_path = os.path.join(
                    os.path.dirname(__file__), '..', 'models',
                    'res10_300x300_ssd_iter_140000.caffemodel',
                )
                if os.path.exists(proto_path) and os.path.exists(model_path):
                    self._face_detector = cv2.dnn.readNetFromCaffe(proto_path, model_path)
                else:
                    # Fallback to Haar cascade
                    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                    self._face_detector = cv2.CascadeClassifier(cascade_path)

            if isinstance(self._face_detector, cv2.CascadeClassifier):
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
                faces = self._face_detector.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60),
                )
                if len(faces) > 0:
                    x, y, w, h = faces[0]
                    # Add padding
                    pad = int(max(w, h) * 0.2)
                    x1 = max(0, x - pad)
                    y1 = max(0, y - pad)
                    x2 = min(img_array.shape[1], x + w + pad)
                    y2 = min(img_array.shape[0], y + h + pad)
                    from PIL import Image as PILImage
                    face_crop = PILImage.fromarray(img_array[y1:y2, x1:x2])
                    return True, face_crop
            else:
                # DNN-based detector
                h, w = img_array.shape[:2]
                blob = cv2.dnn.blobFromImage(
                    cv2.resize(img_array, (300, 300)),
                    1.0, (300, 300), (104.0, 177.0, 123.0),
                )
                self._face_detector.setInput(blob)
                detections = self._face_detector.forward()

                for i in range(detections.shape[2]):
                    conf = detections[0, 0, i, 2]
                    if conf > FACE_DETECTION_CONFIDENCE_THRESHOLD:
                        box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                        x1, y1, x2, y2 = box.astype(int)
                        pad = int(max(x2 - x1, y2 - y1) * 0.2)
                        x1 = max(0, x1 - pad)
                        y1 = max(0, y1 - pad)
                        x2 = min(w, x2 + pad)
                        y2 = min(h, y2 + pad)
                        from PIL import Image as PILImage
                        face_crop = PILImage.fromarray(img_array[y1:y2, x1:x2])
                        return True, face_crop

            return False, None

        except ImportError:
            logger.debug('OpenCV not available for face detection')
            return False, None
        except Exception as exc:
            logger.debug('Face detection failed: %s', exc)
            return False, None

    def _run_vit_classifier(self, image) -> float:
        """
        Run the ViT-based deepfake classifier on an image.

        Args:
            image: PIL Image object (face crop or full frame).

        Returns:
            AI/synthetic probability score 0-100.
        """
        try:
            from django.conf import settings

            model_endpoint = getattr(settings, 'DETEX_VIDEO_MODEL_ENDPOINT', None)
            if model_endpoint:
                return self._call_model_api(model_endpoint, image)

            # Local inference fallback using transformers
            import torch
            from transformers import AutoFeatureExtractor, AutoModelForImageClassification

            model_name = getattr(
                settings, 'DETEX_VIDEO_MODEL_NAME',
                'dima806/deepfake_vs_real_faces_detection',
            )

            if self._model is None:
                self._model = {
                    'extractor': AutoFeatureExtractor.from_pretrained(model_name),
                    'model': AutoModelForImageClassification.from_pretrained(model_name),
                }
                self._model['model'].eval()

            extractor = self._model['extractor']
            model = self._model['model']

            inputs = extractor(images=image, return_tensors='pt')
            with torch.no_grad():
                outputs = model(**inputs)
                probs = torch.softmax(outputs.logits, dim=-1)

            # Assume label index 1 is 'fake/synthetic'
            fake_idx = 1
            labels = getattr(model.config, 'id2label', {})
            for idx, label in labels.items():
                if 'fake' in label.lower() or 'synthetic' in label.lower():
                    fake_idx = int(idx)
                    break

            score = float(probs[0][fake_idx]) * 100
            return score

        except ImportError:
            logger.warning('transformers/torch not available, returning 0.0')
            return 0.0
        except Exception as exc:
            logger.warning('ViT classifier failed: %s', exc)
            return 0.0

    def _call_model_api(self, endpoint: str, image) -> float:
        """
        Call an external model API for classification.

        Args:
            endpoint: API endpoint URL.
            image: PIL Image to classify.

        Returns:
            AI probability score 0-100.
        """
        import io

        import requests

        buffer = io.BytesIO()
        image.save(buffer, format='JPEG')
        buffer.seek(0)

        try:
            response = requests.post(
                endpoint,
                files={'file': ('frame.jpg', buffer, 'image/jpeg')},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            return float(data.get('ai_probability', data.get('score', 0.0)))
        except Exception as exc:
            logger.warning('Model API call failed: %s', exc)
            return 0.0

    def _run_frequency_analysis(self, image) -> float:
        """
        Perform frequency domain analysis to detect GAN artifacts.

        GAN-generated images often exhibit specific patterns in the
        frequency domain (e.g., spectral peaks at certain frequencies).

        Args:
            image: PIL Image object.

        Returns:
            AI probability score 0-100 based on frequency anomalies.
        """
        try:
            img_array = np.array(image.convert('L'), dtype=np.float32)

            # Apply 2D FFT
            f_transform = np.fft.fft2(img_array)
            f_shift = np.fft.fftshift(f_transform)
            magnitude = np.log1p(np.abs(f_shift))

            # Analyze radial power spectrum
            rows, cols = magnitude.shape
            cy, cx = rows // 2, cols // 2
            max_radius = min(cy, cx)

            radial_profile = np.zeros(max_radius)
            count = np.zeros(max_radius)

            for y in range(rows):
                for x in range(cols):
                    r = int(np.sqrt((y - cy) ** 2 + (x - cx) ** 2))
                    if r < max_radius:
                        radial_profile[r] += magnitude[y, x]
                        count[r] += 1

            # Avoid division by zero
            count[count == 0] = 1
            radial_profile /= count

            # Detect anomalies: GAN artifacts show periodic peaks
            if len(radial_profile) > 10:
                profile_diff = np.diff(radial_profile)
                variance = np.var(profile_diff)
                mean_mag = np.mean(radial_profile)

                # High variance in spectral profile suggests GAN artifacts
                anomaly_score = min(100.0, (variance / (mean_mag + 1e-6)) * 50)
                return float(anomaly_score)

            return 0.0

        except Exception as exc:
            logger.debug('Frequency analysis failed: %s', exc)
            return 0.0

    def _analyze_temporal_consistency(self, frame_results: list[dict]) -> float:
        """
        Analyze temporal consistency across video frames.

        Real videos have smooth transitions between frames. Deepfakes
        often show inconsistencies in lighting, face geometry, or
        texture between adjacent frames.

        Args:
            frame_results: List of per-frame analysis dicts.

        Returns:
            Temporal consistency anomaly score 0-100.
            Higher score indicates more temporal inconsistency (more likely fake).
        """
        if len(frame_results) < 3:
            return 0.0

        scores = [fr['ai_probability'] for fr in frame_results]

        # Check for sudden jumps in score (temporal inconsistency)
        diffs = np.abs(np.diff(scores))
        mean_diff = float(np.mean(diffs))
        max_diff = float(np.max(diffs))
        std_scores = float(np.std(scores))

        # Higher variance and jumps suggest manipulation
        temporal_anomaly = min(100.0, (mean_diff * 0.5 + max_diff * 0.3 + std_scores * 0.2))

        return round(temporal_anomaly, 2)

    def _aggregate_frame_scores(
        self,
        frame_results: list[dict],
        temporal_score: float,
    ) -> float:
        """
        Aggregate per-frame scores and temporal analysis into overall probability.

        Uses weighted averaging with extra weight on frames containing faces
        and incorporates temporal consistency as an additional signal.

        Args:
            frame_results: List of per-frame analysis dicts.
            temporal_score: Temporal consistency anomaly score.

        Returns:
            Overall AI probability 0-100.
        """
        if not frame_results:
            return 0.0

        # Weight face frames more heavily
        weights = []
        scores = []
        for fr in frame_results:
            weight = 2.0 if fr['face_detected'] else 1.0
            weights.append(weight)
            scores.append(fr['ai_probability'])

        weights = np.array(weights)
        scores = np.array(scores)

        weighted_mean = float(np.average(scores, weights=weights))

        # Combine frame-level and temporal scores
        overall = weighted_mean * 0.85 + temporal_score * 0.15

        return min(100.0, max(0.0, overall))
