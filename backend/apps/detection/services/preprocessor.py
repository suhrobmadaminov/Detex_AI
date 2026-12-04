"""
Detex — Text Preprocessor Service.

Handles text cleaning, sentence splitting, language detection,
and text extraction from uploaded files and URLs.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Any

from django.conf import settings

from core.validators import validate_text_length

logger = logging.getLogger('apps')


class TextPreprocessor:
    """Preprocesses text for the AI detection pipeline."""

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Clean and normalize text content.

        - Normalize unicode characters
        - Remove zero-width characters
        - Collapse multiple whitespace
        - Strip leading/trailing whitespace
        """
        text = unicodedata.normalize('NFKC', text)
        text = re.sub(r'[\u200b\u200c\u200d\ufeff\u00ad]', '', text)
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    @staticmethod
    def split_sentences(text: str) -> list[str]:
        """
        Split text into sentences using spaCy sentencizer with regex fallback.

        Returns list of non-empty sentences.
        """
        try:
            import spacy
            nlp = spacy.blank('xx')
            nlp.add_pipe('sentencizer')
            doc = nlp(text)
            sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
        except (ImportError, OSError):
            sentences = re.split(r'(?<=[.!?])\s+', text)
            sentences = [s.strip() for s in sentences if s.strip()]

        return sentences

    @staticmethod
    def detect_language(text: str) -> str:
        """
        Detect the language of the text.

        Returns language code: 'en', 'ru', 'uz', or 'unknown'.
        """
        try:
            from langdetect import detect, DetectorFactory
            DetectorFactory.seed = 42
            lang = detect(text)
            lang_map = {
                'en': 'en', 'ru': 'ru', 'uz': 'uz',
                'tr': 'tr', 'kk': 'kk', 'ky': 'ky', 'tg': 'tg',
            }
            return lang_map.get(lang, lang)
        except Exception:
            return 'unknown'

    @staticmethod
    def validate_and_analyze(text: str) -> dict[str, Any]:
        """
        Validate text length and return analysis metadata.

        Returns dict with word_count, character_count, is_low_confidence.
        Raises ValidationError if text is too short/long.
        """
        return validate_text_length(text)

    @staticmethod
    def extract_text_from_file(file) -> str:
        """
        Extract text content from uploaded file (PDF, DOCX, TXT).

        Args:
            file: Django UploadedFile or file-like object.

        Returns:
            Extracted text content.
        """
        filename = getattr(file, 'name', '').lower()

        if filename.endswith('.txt') or filename.endswith('.md'):
            content = file.read()
            if isinstance(content, bytes):
                content = content.decode('utf-8', errors='replace')
            return content

        elif filename.endswith('.pdf'):
            try:
                import pdfplumber
                text_parts = []
                with pdfplumber.open(file) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                return '\n\n'.join(text_parts)
            except Exception as exc:
                logger.error('PDF extraction failed: %s', exc)
                raise ValueError(f'Failed to extract text from PDF: {exc}')

        elif filename.endswith('.docx') or filename.endswith('.doc'):
            try:
                from docx import Document
                doc = Document(file)
                paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
                return '\n\n'.join(paragraphs)
            except Exception as exc:
                logger.error('DOCX extraction failed: %s', exc)
                raise ValueError(f'Failed to extract text from DOCX: {exc}')

        else:
            raise ValueError(f'Unsupported file format: {filename}')

    @staticmethod
    def fetch_url_content(url: str, max_retries: int = 3) -> str:
        """
        Fetch and extract text content from a URL.

        Retries up to ``max_retries`` times with exponential backoff on
        transient network errors.

        Args:
            url: The URL to fetch.
            max_retries: Maximum number of retry attempts (default 3).

        Returns:
            Extracted text content from the web page.
        """
        import time

        import httpx

        last_exc: Exception | None = None
        for attempt in range(max_retries):
            try:
                response = httpx.get(url, timeout=30, follow_redirects=True)
                response.raise_for_status()
                break
            except (httpx.TransportError, httpx.TimeoutException) as exc:
                last_exc = exc
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 1s, 2s backoff
                    continue
                logger.error(
                    'URL fetch failed after %d attempts for %s: %s',
                    max_retries, url, exc,
                )
                raise ValueError(
                    f'Failed to fetch content from URL after {max_retries} attempts: {exc}',
                )
            except httpx.HTTPStatusError as exc:
                # Non-retryable HTTP errors (4xx, etc.)
                raise ValueError(f'Failed to fetch content from URL: {exc}')

        from html.parser import HTMLParser

        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.result = []
                self.skip = False

            def handle_starttag(self, tag, attrs):
                if tag in ('script', 'style', 'nav', 'footer', 'header'):
                    self.skip = True

            def handle_endtag(self, tag):
                if tag in ('script', 'style', 'nav', 'footer', 'header'):
                    self.skip = False
                if tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'):
                    self.result.append('\n')

            def handle_data(self, data):
                if not self.skip:
                    self.result.append(data)

        extractor = TextExtractor()
        extractor.feed(response.text)
        text = ''.join(extractor.result)

        # Clean up extracted text
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        return text.strip()

    def preprocess(self, text: str, language: str = 'auto') -> dict[str, Any]:
        """
        Full preprocessing pipeline.

        Returns dict with all preprocessed data needed by the detection pipeline.
        """
        cleaned = self.clean_text(text)
        metadata = self.validate_and_analyze(cleaned)
        sentences = self.split_sentences(cleaned)

        detected_language = language if language != 'auto' else self.detect_language(cleaned)

        return {
            'text': cleaned,
            'sentences': sentences,
            'language': detected_language,
            'word_count': metadata['word_count'],
            'character_count': metadata['character_count'],
            'sentence_count': len(sentences),
            'is_low_confidence': metadata['is_low_confidence'],
        }
