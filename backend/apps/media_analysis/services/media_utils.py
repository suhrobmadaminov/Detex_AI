"""
Detex — Media Utilities.

Utility classes for FFmpeg operations and file type detection
used across video, audio, and image analysis pipelines.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import os
import subprocess
from pathlib import Path

logger = logging.getLogger('apps')

# Supported media types and their extensions
MEDIA_TYPE_MAP = {
    'video': {
        'extensions': {'mp4', 'avi', 'mov', 'mkv', 'webm', 'wmv', 'flv', 'mpeg', 'mpg'},
        'mimetypes': {'video/mp4', 'video/x-msvideo', 'video/quicktime', 'video/x-matroska',
                       'video/webm', 'video/x-ms-wmv', 'video/x-flv'},
    },
    'audio': {
        'extensions': {'mp3', 'wav', 'ogg', 'flac', 'aac', 'm4a', 'wma', 'opus'},
        'mimetypes': {'audio/mpeg', 'audio/wav', 'audio/ogg', 'audio/flac',
                       'audio/aac', 'audio/mp4', 'audio/x-ms-wma'},
    },
    'image': {
        'extensions': {'jpg', 'jpeg', 'png', 'webp', 'bmp', 'tiff', 'tif', 'gif'},
        'mimetypes': {'image/jpeg', 'image/png', 'image/webp', 'image/bmp',
                       'image/tiff', 'image/gif'},
    },
}


def _validate_media_path(file_path: str) -> str:
    """
    Validate that a file path is absolute and within the allowed media directory.

    Resolves symlinks and relative components (e.g. '..') to prevent path traversal.

    Args:
        file_path: The path to validate.

    Returns:
        The resolved absolute path as a string.

    Raises:
        ValueError: If the path is outside the allowed media directory.
    """
    from django.conf import settings

    allowed_root = Path(getattr(settings, 'MEDIA_ROOT', '/tmp/detex-media')).resolve()
    resolved = Path(file_path).resolve()

    if not str(resolved).startswith(str(allowed_root)):
        raise ValueError(
            f'Path traversal detected: {file_path!r} resolves outside '
            f'the allowed media directory ({allowed_root})'
        )

    return str(resolved)


class FFmpegWrapper:
    """
    Wrapper around FFmpeg/FFprobe for media file operations.

    Provides methods for extracting metadata, converting audio formats,
    and extracting video frames for analysis.
    """

    def __init__(self, ffmpeg_path: str = 'ffmpeg', ffprobe_path: str = 'ffprobe'):
        """
        Initialize the FFmpegWrapper.

        Args:
            ffmpeg_path: Path to the ffmpeg binary.
            ffprobe_path: Path to the ffprobe binary.
        """
        self.ffmpeg_path = ffmpeg_path
        self.ffprobe_path = ffprobe_path

    def get_media_info(self, file_path: str) -> dict:
        """
        Get metadata about a media file using FFprobe.

        Args:
            file_path: Absolute path to the media file.

        Returns:
            Dict containing duration_seconds, codec, format, dimensions, etc.
        """
        try:
            file_path = _validate_media_path(file_path)

            cmd = [
                self.ffprobe_path,
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                file_path,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                logger.warning('FFprobe failed for %s: %s', file_path, result.stderr)
                return self._fallback_media_info(file_path)

            probe_data = json.loads(result.stdout)

            # Extract format info
            format_info = probe_data.get('format', {})
            duration = float(format_info.get('duration', 0.0))

            # Extract stream info
            streams = probe_data.get('streams', [])
            video_stream = next((s for s in streams if s['codec_type'] == 'video'), None)
            audio_stream = next((s for s in streams if s['codec_type'] == 'audio'), None)

            info = {
                'duration_seconds': duration,
                'format_name': format_info.get('format_name', ''),
                'file_size': int(format_info.get('size', 0)),
                'bit_rate': int(format_info.get('bit_rate', 0)),
            }

            if video_stream:
                info.update({
                    'video_codec': video_stream.get('codec_name', ''),
                    'width': int(video_stream.get('width', 0)),
                    'height': int(video_stream.get('height', 0)),
                    'fps': self._parse_fps(video_stream.get('r_frame_rate', '0/1')),
                    'total_frames': int(video_stream.get('nb_frames', 0)),
                })

            if audio_stream:
                info.update({
                    'audio_codec': audio_stream.get('codec_name', ''),
                    'sample_rate': int(audio_stream.get('sample_rate', 0)),
                    'channels': int(audio_stream.get('channels', 0)),
                })

            return info

        except FileNotFoundError:
            logger.warning('FFprobe not found at: %s', self.ffprobe_path)
            return self._fallback_media_info(file_path)
        except subprocess.TimeoutExpired:
            logger.warning('FFprobe timed out for: %s', file_path)
            return self._fallback_media_info(file_path)
        except Exception as exc:
            logger.warning('FFprobe error for %s: %s', file_path, exc)
            return self._fallback_media_info(file_path)

    def extract_frames(
        self,
        video_path: str,
        output_dir: str,
        interval_seconds: float = 1.0,
        max_frames: int = 300,
    ) -> list[str]:
        """
        Extract frames from a video at regular intervals.

        Args:
            video_path: Path to the video file.
            output_dir: Directory to save extracted frame images.
            interval_seconds: Interval between extracted frames.
            max_frames: Maximum number of frames to extract.

        Returns:
            List of paths to extracted frame images, sorted by frame number.
        """
        video_path = _validate_media_path(video_path)
        output_dir = _validate_media_path(output_dir)
        os.makedirs(output_dir, exist_ok=True)

        fps_filter = f'fps=1/{interval_seconds}'
        output_pattern = os.path.join(output_dir, 'frame_%06d.jpg')

        try:
            cmd = [
                self.ffmpeg_path,
                '-i', video_path,
                '-vf', f'{fps_filter},select=not(gt(n\\,{max_frames}))',
                '-vsync', 'vfr',
                '-q:v', '2',
                '-frames:v', str(max_frames),
                output_pattern,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode != 0:
                logger.warning('FFmpeg frame extraction failed: %s', result.stderr[:500])
                return []

            # Collect extracted frames
            frame_paths = sorted(
                [
                    os.path.join(output_dir, f)
                    for f in os.listdir(output_dir)
                    if f.startswith('frame_') and f.endswith('.jpg')
                ]
            )

            logger.info('Extracted %d frames from %s', len(frame_paths), video_path)
            return frame_paths

        except FileNotFoundError:
            logger.error('FFmpeg not found at: %s', self.ffmpeg_path)
            return []
        except subprocess.TimeoutExpired:
            logger.error('FFmpeg frame extraction timed out for: %s', video_path)
            return []
        except Exception as exc:
            logger.error('Frame extraction error: %s', exc)
            return []

    def convert_to_wav(
        self,
        input_path: str,
        output_path: str,
        sample_rate: int = 16000,
        channels: int = 1,
    ) -> bool:
        """
        Convert an audio file to WAV format with specified parameters.

        Args:
            input_path: Path to the input audio file.
            output_path: Path for the output WAV file.
            sample_rate: Target sample rate in Hz.
            channels: Number of audio channels (1=mono, 2=stereo).

        Returns:
            True if conversion succeeded, False otherwise.
        """
        try:
            input_path = _validate_media_path(input_path)
            output_path = _validate_media_path(output_path)

            cmd = [
                self.ffmpeg_path,
                '-i', input_path,
                '-ar', str(sample_rate),
                '-ac', str(channels),
                '-f', 'wav',
                '-y',
                output_path,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )

            if result.returncode != 0:
                logger.warning('FFmpeg audio conversion failed: %s', result.stderr[:500])
                return False

            logger.info(
                'Converted %s to WAV (%dHz, %dch)',
                os.path.basename(input_path), sample_rate, channels,
            )
            return True

        except FileNotFoundError:
            logger.error('FFmpeg not found at: %s', self.ffmpeg_path)
            return False
        except subprocess.TimeoutExpired:
            logger.error('FFmpeg conversion timed out for: %s', input_path)
            return False
        except Exception as exc:
            logger.error('Audio conversion error: %s', exc)
            return False

    def extract_audio_from_video(
        self,
        video_path: str,
        output_path: str,
        sample_rate: int = 16000,
    ) -> bool:
        """
        Extract the audio track from a video file.

        Args:
            video_path: Path to the video file.
            output_path: Path for the output audio file.
            sample_rate: Target sample rate.

        Returns:
            True if extraction succeeded, False otherwise.
        """
        try:
            video_path = _validate_media_path(video_path)
            output_path = _validate_media_path(output_path)

            cmd = [
                self.ffmpeg_path,
                '-i', video_path,
                '-vn',
                '-ar', str(sample_rate),
                '-ac', '1',
                '-f', 'wav',
                '-y',
                output_path,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )

            return result.returncode == 0

        except Exception as exc:
            logger.error('Audio extraction error: %s', exc)
            return False

    def _parse_fps(self, fps_string: str) -> float:
        """
        Parse FFprobe frame rate string (e.g., '30/1', '24000/1001').

        Args:
            fps_string: Frame rate as a fraction string.

        Returns:
            Frame rate as a float.
        """
        try:
            if '/' in fps_string:
                num, den = fps_string.split('/')
                if int(den) == 0:
                    return 0.0
                return round(int(num) / int(den), 3)
            return float(fps_string)
        except (ValueError, ZeroDivisionError):
            return 0.0

    def _fallback_media_info(self, file_path: str) -> dict:
        """
        Provide basic file info when FFprobe is not available.

        Args:
            file_path: Path to the media file.

        Returns:
            Dict with basic file metadata.
        """
        stat = os.stat(file_path)
        return {
            'duration_seconds': 0.0,
            'format_name': Path(file_path).suffix.lstrip('.'),
            'file_size': stat.st_size,
            'bit_rate': 0,
        }


class FileTypeDetector:
    """
    Detects media file types by extension and MIME type.

    Provides validation and classification of uploaded media files
    to route them to the correct analysis pipeline.
    """

    @staticmethod
    def detect_type(filename: str) -> str | None:
        """
        Detect the media type from a filename.

        Args:
            filename: The filename or file path to check.

        Returns:
            'video', 'audio', 'image', or None if unrecognized.
        """
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''

        for media_type, config in MEDIA_TYPE_MAP.items():
            if ext in config['extensions']:
                return media_type

        return None

    @staticmethod
    def detect_type_from_mime(mime_type: str) -> str | None:
        """
        Detect the media type from a MIME type string.

        Args:
            mime_type: MIME type string (e.g., 'video/mp4').

        Returns:
            'video', 'audio', 'image', or None if unrecognized.
        """
        if not mime_type:
            return None

        mime_lower = mime_type.lower()
        for media_type, config in MEDIA_TYPE_MAP.items():
            if mime_lower in config['mimetypes']:
                return media_type

        # Fallback: check MIME type prefix
        if mime_lower.startswith('video/'):
            return 'video'
        elif mime_lower.startswith('audio/'):
            return 'audio'
        elif mime_lower.startswith('image/'):
            return 'image'

        return None

    @staticmethod
    def get_allowed_extensions(media_type: str) -> set[str]:
        """
        Get the set of allowed extensions for a media type.

        Args:
            media_type: 'video', 'audio', or 'image'.

        Returns:
            Set of allowed file extensions.
        """
        config = MEDIA_TYPE_MAP.get(media_type, {})
        return config.get('extensions', set())

    @staticmethod
    def validate_file(filename: str, expected_type: str) -> bool:
        """
        Validate that a file matches the expected media type.

        Args:
            filename: The filename to validate.
            expected_type: Expected media type ('video', 'audio', 'image').

        Returns:
            True if the file matches the expected type.
        """
        detected = FileTypeDetector.detect_type(filename)
        return detected == expected_type

    @staticmethod
    def get_mime_type(filename: str) -> str:
        """
        Get the MIME type for a filename.

        Args:
            filename: The filename.

        Returns:
            MIME type string, or 'application/octet-stream' if unknown.
        """
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type or 'application/octet-stream'
