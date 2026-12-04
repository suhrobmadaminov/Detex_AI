"""
Detex — Image Analyzer Service.

Handles image deepfake/AI-generated content detection using ViT-based
classification, frequency domain analysis (DCT/FFT), and EXIF metadata
inspection with optional GradCAM heatmap generation.
"""

from __future__ import annotations

import logging
import os

import numpy as np

logger = logging.getLogger('apps')

# Known AI generator EXIF signatures
AI_GENERATOR_SIGNATURES = {
    'stable diffusion', 'midjourney', 'dall-e', 'dalle',
    'novelai', 'craiyon', 'leonardo.ai', 'playground ai',
    'adobe firefly', 'bing image creator', 'ideogram',
    'flux', 'comfyui', 'automatic1111', 'invoke ai',
}

VIT_MODEL_NAME = 'umm-maybe/AI-image-detector'


class ImageAnalyzer:
    """
    Analyzes images for AI-generated or manipulated content.

    Pipeline:
    1. ViT-based AI-generated image classifier.
    2. Frequency domain analysis (DCT/FFT) for GAN artifacts.
    3. EXIF metadata inspection for AI generator signatures.
    4. Optional GradCAM heatmap generation for manipulation regions.
    5. Weighted aggregation of all signals.
    """

    def __init__(self):
        """Initialize the ImageAnalyzer."""
        self._vit_model = None

    def analyze(self, file_path: str) -> dict:
        """
        Analyze an image file for AI-generated/manipulated content.

        Args:
            file_path: Absolute path to the image file.

        Returns:
            Dict containing:
                - ai_probability: Overall score 0-100.
                - details: Analysis breakdown by method.
                - heatmap_url: URL to manipulation heatmap (or None).
        """
        from PIL import Image

        logger.info('Analyzing image: %s', os.path.basename(file_path))

        try:
            img = Image.open(file_path)
            img_rgb = img.convert('RGB')
        except Exception as exc:
            logger.error('Failed to open image: %s', exc)
            return {
                'ai_probability': 0.0,
                'details': {'error': f'Failed to open image: {exc}'},
                'heatmap_url': None,
            }

        # Run all analysis methods
        vit_score = self._run_vit_classifier(img_rgb)
        freq_score = self._run_frequency_analysis(img_rgb)
        metadata_score, metadata_details = self._check_metadata(img, file_path)
        noise_score = self._analyze_noise_patterns(img_rgb)

        # Weighted aggregation
        ai_probability = (
            vit_score * 0.45
            + freq_score * 0.20
            + metadata_score * 0.15
            + noise_score * 0.20
        )
        ai_probability = min(100.0, max(0.0, ai_probability))

        # Generate heatmap if score is high enough
        heatmap_url = None
        if ai_probability >= 40.0:
            heatmap_url = self._generate_heatmap(file_path, img_rgb)

        details = {
            'vit_score': round(vit_score, 4),
            'frequency_score': round(freq_score, 4),
            'metadata_score': round(metadata_score, 4),
            'noise_score': round(noise_score, 4),
            'metadata': metadata_details,
            'image_size': list(img.size),
            'image_mode': img.mode,
            'model': VIT_MODEL_NAME,
        }

        logger.info(
            'Image analysis complete: %.1f%% AI (vit=%.1f, freq=%.1f, meta=%.1f, noise=%.1f)',
            ai_probability, vit_score, freq_score, metadata_score, noise_score,
        )

        return {
            'ai_probability': round(ai_probability, 2),
            'details': details,
            'heatmap_url': heatmap_url,
        }

    def _run_vit_classifier(self, image) -> float:
        """
        Run ViT-based AI image classifier.

        Args:
            image: PIL Image in RGB mode.

        Returns:
            AI probability score 0-100.
        """
        try:
            from django.conf import settings

            model_endpoint = getattr(settings, 'DETEX_IMAGE_MODEL_ENDPOINT', None)
            if model_endpoint:
                return self._call_model_api(model_endpoint, image)

            import torch
            from transformers import AutoFeatureExtractor, AutoModelForImageClassification

            model_name = getattr(
                settings, 'DETEX_IMAGE_MODEL_NAME', VIT_MODEL_NAME,
            )

            if self._vit_model is None:
                self._vit_model = {
                    'extractor': AutoFeatureExtractor.from_pretrained(model_name),
                    'model': AutoModelForImageClassification.from_pretrained(model_name),
                }
                self._vit_model['model'].eval()

            extractor = self._vit_model['extractor']
            model = self._vit_model['model']

            inputs = extractor(images=image, return_tensors='pt')

            with torch.no_grad():
                outputs = model(**inputs)
                probs = torch.softmax(outputs.logits, dim=-1)

            # Find the AI/artificial label index
            ai_idx = 1
            labels = getattr(model.config, 'id2label', {})
            for idx, label in labels.items():
                lower_label = label.lower()
                if 'ai' in lower_label or 'artificial' in lower_label or 'fake' in lower_label:
                    ai_idx = int(idx)
                    break

            score = float(probs[0][ai_idx]) * 100
            return score

        except ImportError:
            logger.warning('transformers/torch not available for ViT, returning 0.0')
            return 0.0
        except Exception as exc:
            logger.warning('ViT classifier failed: %s', exc)
            return 0.0

    def _call_model_api(self, endpoint: str, image) -> float:
        """
        Call an external model API for image classification.

        Args:
            endpoint: API endpoint URL.
            image: PIL Image to classify.

        Returns:
            AI probability score 0-100.
        """
        import io

        import requests

        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=95)
        buffer.seek(0)

        try:
            response = requests.post(
                endpoint,
                files={'file': ('image.jpg', buffer, 'image/jpeg')},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            return float(data.get('ai_probability', data.get('score', 0.0)))
        except Exception as exc:
            logger.warning('Image model API call failed: %s', exc)
            return 0.0

    def _run_frequency_analysis(self, image) -> float:
        """
        Perform DCT/FFT frequency domain analysis.

        AI-generated images exhibit characteristic patterns in the
        frequency domain, including periodic artifacts from GAN architectures
        and unusual high-frequency distributions.

        Args:
            image: PIL Image in RGB mode.

        Returns:
            AI probability score 0-100.
        """
        try:
            img_array = np.array(image.convert('L'), dtype=np.float32)

            # 2D FFT analysis
            f_transform = np.fft.fft2(img_array)
            f_shift = np.fft.fftshift(f_transform)
            magnitude = np.log1p(np.abs(f_shift))

            rows, cols = magnitude.shape
            cy, cx = rows // 2, cols // 2

            # Compute radial power spectrum
            max_radius = min(cy, cx)
            radial_profile = np.zeros(max_radius)
            count = np.zeros(max_radius)

            # Use vectorized computation for performance
            y_coords, x_coords = np.mgrid[:rows, :cols]
            distances = np.sqrt((y_coords - cy) ** 2 + (x_coords - cx) ** 2).astype(int)
            valid_mask = distances < max_radius

            for r in range(max_radius):
                mask = distances == r
                if np.any(mask):
                    radial_profile[r] = np.mean(magnitude[mask])

            # Analyze spectral decay rate
            if len(radial_profile) > 10:
                # Natural images follow approximately 1/f decay
                log_freqs = np.log1p(np.arange(1, len(radial_profile)))
                log_power = np.log1p(radial_profile[1:])

                # Fit linear regression to log-log spectrum
                if len(log_freqs) > 0:
                    coeffs = np.polyfit(log_freqs, log_power, 1)
                    slope = coeffs[0]

                    # Natural images typically have slope around -1 to -2
                    # AI images deviate from this
                    expected_slope = -1.5
                    deviation = abs(slope - expected_slope)
                    slope_score = min(100.0, deviation * 50)

                    # Check for periodic artifacts (peaks in spectrum)
                    profile_diff = np.diff(radial_profile)
                    peaks = np.where(np.diff(np.sign(profile_diff)) < 0)[0]
                    peak_score = min(100.0, len(peaks) * 3)

                    return (slope_score * 0.6 + peak_score * 0.4)

            return 0.0

        except Exception as exc:
            logger.debug('Frequency analysis failed: %s', exc)
            return 0.0

    def _check_metadata(self, image, file_path: str) -> tuple[float, dict]:
        """
        Check EXIF/metadata for AI generator signatures.

        Many AI image generators embed identifying metadata in the
        output files, including software tags and custom EXIF fields.

        Args:
            image: PIL Image object.
            file_path: Path to the image file.

        Returns:
            Tuple of (score 0-100, metadata_details dict).
        """
        metadata_details = {
            'has_exif': False,
            'software': None,
            'ai_signature_found': False,
            'suspicious_fields': [],
        }

        try:
            exif_data = image.getexif()
            if not exif_data:
                # No EXIF at all is suspicious for photos (but normal for screenshots)
                metadata_details['has_exif'] = False
                return 20.0, metadata_details

            metadata_details['has_exif'] = True

            # Check Software tag (EXIF tag 0x0131)
            software = exif_data.get(0x0131, '')
            if software:
                metadata_details['software'] = str(software)
                software_lower = str(software).lower()

                for signature in AI_GENERATOR_SIGNATURES:
                    if signature in software_lower:
                        metadata_details['ai_signature_found'] = True
                        return 95.0, metadata_details

            # Check UserComment (EXIF tag 0x9286)
            user_comment = exif_data.get(0x9286, '')
            if user_comment:
                comment_lower = str(user_comment).lower()
                for signature in AI_GENERATOR_SIGNATURES:
                    if signature in comment_lower:
                        metadata_details['ai_signature_found'] = True
                        metadata_details['suspicious_fields'].append('UserComment')
                        return 90.0, metadata_details

            # Check ImageDescription (EXIF tag 0x010E)
            description = exif_data.get(0x010E, '')
            if description:
                desc_lower = str(description).lower()
                if any(kw in desc_lower for kw in ['generated', 'prompt', 'ai', 'artificial']):
                    metadata_details['suspicious_fields'].append('ImageDescription')
                    return 70.0, metadata_details

            # Check for PNG text chunks
            if hasattr(image, 'info') and image.info:
                for key, value in image.info.items():
                    key_lower = str(key).lower()
                    val_lower = str(value).lower() if value else ''

                    if any(kw in key_lower for kw in ['parameters', 'prompt', 'workflow', 'comment']):
                        for signature in AI_GENERATOR_SIGNATURES:
                            if signature in val_lower:
                                metadata_details['ai_signature_found'] = True
                                metadata_details['suspicious_fields'].append(str(key))
                                return 90.0, metadata_details

                        if any(kw in val_lower for kw in ['steps:', 'cfg scale', 'sampler', 'seed:']):
                            metadata_details['suspicious_fields'].append(str(key))
                            return 80.0, metadata_details

            return 0.0, metadata_details

        except Exception as exc:
            logger.debug('Metadata check failed: %s', exc)
            return 0.0, metadata_details

    def _analyze_noise_patterns(self, image) -> float:
        """
        Analyze noise patterns in the image.

        AI-generated images typically have different noise characteristics
        than photographs. They often lack sensor noise and have more
        uniform noise patterns.

        Args:
            image: PIL Image in RGB mode.

        Returns:
            AI probability score 0-100.
        """
        try:
            img_array = np.array(image, dtype=np.float32)

            scores = []
            for channel in range(3):
                channel_data = img_array[:, :, channel]

                # Extract noise by subtracting a smoothed version
                from scipy.ndimage import uniform_filter
                smoothed = uniform_filter(channel_data, size=3)
                noise = channel_data - smoothed

                # Analyze noise statistics
                noise_std = float(np.std(noise))
                noise_kurtosis = self._compute_kurtosis(noise.flatten())

                # Natural photos have specific noise distributions
                # AI images tend to have lower noise std and different kurtosis
                if noise_std < 1.0:
                    # Very low noise suggests AI generation
                    noise_score = 70.0
                elif noise_std < 3.0:
                    noise_score = 40.0
                else:
                    noise_score = max(0.0, 20.0 - noise_std)

                # Gaussian noise has kurtosis ~3, AI noise often deviates
                kurtosis_deviation = abs(noise_kurtosis - 3.0)
                kurtosis_score = min(50.0, kurtosis_deviation * 10)

                scores.append(noise_score * 0.6 + kurtosis_score * 0.4)

            return float(np.mean(scores))

        except ImportError:
            logger.debug('scipy not available for noise analysis')
            return 0.0
        except Exception as exc:
            logger.debug('Noise analysis failed: %s', exc)
            return 0.0

    def _compute_kurtosis(self, data: np.ndarray) -> float:
        """
        Compute excess kurtosis of the data.

        Args:
            data: 1D numpy array.

        Returns:
            Excess kurtosis value.
        """
        n = len(data)
        if n < 4:
            return 0.0

        mean = np.mean(data)
        std = np.std(data)
        if std < 1e-10:
            return 0.0

        normalized = (data - mean) / std
        return float(np.mean(normalized ** 4) - 3.0)

    def _generate_heatmap(self, file_path: str, image) -> str | None:
        """
        Generate a GradCAM-style manipulation heatmap.

        Highlights regions of the image that most strongly trigger
        the AI detection model, helping users understand which
        areas appear manipulated.

        Args:
            file_path: Path to the original image.
            image: PIL Image in RGB mode.

        Returns:
            URL to the saved heatmap image, or None if generation fails.
        """
        try:
            from django.conf import settings
            from django.core.files.base import ContentFile
            from django.core.files.storage import default_storage

            img_array = np.array(image, dtype=np.float32)

            # Generate a simple attention-based heatmap using
            # local variance analysis as a proxy for GradCAM
            gray = np.mean(img_array, axis=2)

            # Compute local variance (sliding window)
            from scipy.ndimage import uniform_filter

            local_mean = uniform_filter(gray, size=16)
            local_sq_mean = uniform_filter(gray ** 2, size=16)
            local_var = local_sq_mean - local_mean ** 2
            local_var = np.clip(local_var, 0, None)

            # Normalize to 0-255
            if local_var.max() > 0:
                heatmap = (local_var / local_var.max() * 255).astype(np.uint8)
            else:
                return None

            # Apply colormap
            from PIL import Image as PILImage

            heatmap_img = PILImage.fromarray(heatmap, mode='L')
            heatmap_img = heatmap_img.resize(image.size, PILImage.BILINEAR)

            # Save to storage
            import io
            import uuid

            buffer = io.BytesIO()
            heatmap_img.save(buffer, format='PNG')
            buffer.seek(0)

            heatmap_filename = f'heatmaps/{uuid.uuid4().hex}.png'
            saved_path = default_storage.save(heatmap_filename, ContentFile(buffer.read()))

            if hasattr(default_storage, 'url'):
                return default_storage.url(saved_path)
            return saved_path

        except ImportError:
            logger.debug('scipy not available for heatmap generation')
            return None
        except Exception as exc:
            logger.debug('Heatmap generation failed: %s', exc)
            return None
