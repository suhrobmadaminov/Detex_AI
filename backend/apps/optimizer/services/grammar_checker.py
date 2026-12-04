"""
Detex -- Grammar Checker Service.

Provides grammar checking via LanguageTool integration and custom
Uzbek-language rule checks.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class GrammarError:
    """Represents a single grammar error with correction details."""

    position: int
    length: int
    original: str
    suggestion: str
    rule: str
    severity: str  # 'error', 'warning', 'info'
    message: str = ''


@dataclass
class GrammarCheckResult:
    """Container for grammar check results."""

    total_errors: int = 0
    errors: list[dict[str, Any]] = field(default_factory=list)
    corrected_text: str = ''


class GrammarChecker:
    """
    Grammar checking service using LanguageTool and custom Uzbek rules.

    Uses the LanguageTool API (self-hosted or public) for standard language
    checks, and applies custom regex-based rules for Uzbek language support.

    Usage::

        checker = GrammarChecker()
        result = checker.check("Your text here...", language="en")
    """

    # Default LanguageTool API endpoint
    DEFAULT_LT_URL = 'http://localhost:8081/v2/check'

    # Custom Uzbek grammar rules: (pattern, message, rule_name, suggestion_fn)
    UZBEK_RULES: list[tuple[str, str, str, Any]] = [
        # Double space check
        (
            r'  +',
            'Ortiqcha bo\'sh joy (double space).',
            'UZ_DOUBLE_SPACE',
            lambda m: ' ',
        ),
        # Missing space after punctuation
        (
            r'[.!?,;:][A-Za-z\u0400-\u04FF]',
            'Tinish belgisidan keyin bo\'sh joy qo\'ying.',
            'UZ_SPACE_AFTER_PUNCT',
            lambda m: m.group(0)[0] + ' ' + m.group(0)[1],
        ),
        # Common Uzbek misspellings
        (
            r'\bshunday\s+qilib\b',
            '"shu bilan" yoki "shunday qilib" to\'g\'ri yozilishi kerak.',
            'UZ_SPELLING_SHUNDAYQILIB',
            None,
        ),
        # Repeated words
        (
            r'\b(\w+)\s+\1\b',
            'So\'z takrorlanmoqda.',
            'UZ_REPEATED_WORD',
            lambda m: m.group(1),
        ),
        # Incorrect apostrophe usage in Uzbek (o` vs o')
        (
            r"[oO]`",
            "O'zbek tilida tutuq belgisi sifatida ' ishlating, ` emas.",
            'UZ_APOSTROPHE',
            lambda m: m.group(0).replace('`', "'"),
        ),
    ]

    def __init__(self, languagetool_url: str | None = None) -> None:
        self._lt_url = (
            languagetool_url
            or getattr(settings, 'LANGUAGETOOL_URL', None)
            or self.DEFAULT_LT_URL
        )
        self._timeout = getattr(settings, 'LANGUAGETOOL_TIMEOUT', 15)

    def check(self, text: str, language: str = 'en') -> GrammarCheckResult:
        """
        Perform a full grammar check on the provided text.

        For Uzbek text, applies custom rules. For other languages,
        delegates to LanguageTool and merges custom rule results.

        Args:
            text: The input text to check.
            language: ISO language code (en, uz, ru, etc.).

        Returns:
            GrammarCheckResult with errors and corrected text.
        """
        errors: list[GrammarError] = []

        # Run LanguageTool for supported languages
        if language in ('en', 'ru', 'de', 'fr', 'es', 'pt', 'nl', 'it', 'pl', 'uk'):
            lt_errors = self._check_with_languagetool(text, language)
            errors.extend(lt_errors)

        # Always run custom Uzbek rules for Uzbek text
        if language == 'uz':
            uz_errors = self._check_uzbek_rules(text)
            errors.extend(uz_errors)

        # Sort errors by position (reverse) for correction
        errors.sort(key=lambda e: e.position)

        # Build corrected text by applying suggestions in reverse order
        corrected_text = self._apply_corrections(text, errors)

        # Serialize errors to dicts
        error_dicts = [
            {
                'position': e.position,
                'length': e.length,
                'original': e.original,
                'suggestion': e.suggestion,
                'rule': e.rule,
                'severity': e.severity,
                'message': e.message,
            }
            for e in errors
        ]

        return GrammarCheckResult(
            total_errors=len(errors),
            errors=error_dicts,
            corrected_text=corrected_text,
        )

    def _check_with_languagetool(
        self, text: str, language: str,
    ) -> list[GrammarError]:
        """
        Send text to the LanguageTool API and parse the response.

        Args:
            text: Text to check.
            language: LanguageTool language code.

        Returns:
            List of GrammarError objects from LanguageTool matches.
        """
        errors: list[GrammarError] = []

        try:
            response = requests.post(
                self._lt_url,
                data={
                    'text': text,
                    'language': language,
                    'enabledOnly': 'false',
                },
                timeout=self._timeout,
            )
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.ConnectionError:
            logger.warning(
                'LanguageTool server not available at %s. '
                'Skipping external grammar check.',
                self._lt_url,
            )
            return errors
        except requests.exceptions.RequestException:
            logger.exception('LanguageTool API request failed.')
            return errors

        for match in data.get('matches', []):
            offset = match.get('offset', 0)
            length = match.get('length', 0)
            original = text[offset:offset + length]
            replacements = match.get('replacements', [])
            suggestion = replacements[0]['value'] if replacements else original

            # Map LanguageTool issue type to severity
            issue_type = match.get('rule', {}).get('issueType', 'grammar')
            if issue_type in ('typographical', 'style'):
                severity = 'info'
            elif issue_type == 'misspelling':
                severity = 'warning'
            else:
                severity = 'error'

            errors.append(GrammarError(
                position=offset,
                length=length,
                original=original,
                suggestion=suggestion,
                rule=match.get('rule', {}).get('id', 'UNKNOWN'),
                severity=severity,
                message=match.get('message', ''),
            ))

        return errors

    def _check_uzbek_rules(self, text: str) -> list[GrammarError]:
        """
        Apply custom regex-based grammar rules for Uzbek language.

        Returns:
            List of GrammarError objects from custom rule matches.
        """
        errors: list[GrammarError] = []

        for pattern, message, rule_name, suggestion_fn in self.UZBEK_RULES:
            for match in re.finditer(pattern, text):
                original = match.group(0)
                suggestion = suggestion_fn(match) if suggestion_fn else original

                errors.append(GrammarError(
                    position=match.start(),
                    length=len(original),
                    original=original,
                    suggestion=suggestion,
                    rule=rule_name,
                    severity='warning',
                    message=message,
                ))

        return errors

    def _apply_corrections(
        self, text: str, errors: list[GrammarError],
    ) -> str:
        """
        Apply all grammar corrections to the text.

        Processes errors in reverse position order to maintain
        correct offsets during replacement.

        Args:
            text: Original text.
            errors: List of errors sorted by position.

        Returns:
            Text with all corrections applied.
        """
        corrected = text
        # Apply in reverse order to preserve positions
        for error in reversed(errors):
            if error.suggestion and error.suggestion != error.original:
                start = error.position
                end = start + error.length
                corrected = corrected[:start] + error.suggestion + corrected[end:]
        return corrected
