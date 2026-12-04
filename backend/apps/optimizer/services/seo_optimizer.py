"""
Detex -- SEO Optimizer Service.

Provides keyword density analysis, heading structure evaluation,
meta description suggestions, and content length analysis.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SEOAnalysisResult:
    """Container for SEO analysis results."""

    keyword_density: dict[str, Any] = field(default_factory=dict)
    heading_structure: dict[str, Any] = field(default_factory=dict)
    meta_description_suggestion: str = ''
    content_length_analysis: dict[str, Any] = field(default_factory=dict)
    score: float = 0.0
    recommendations: list[str] = field(default_factory=list)


class SEOOptimizer:
    """
    Analyzes text content for search engine optimization quality.

    Provides analysis of keyword usage, heading structure, content length,
    and generates meta description suggestions.

    Usage::

        optimizer = SEOOptimizer()
        result = optimizer.analyze("Your content here...", target_keywords=["python", "django"])
    """

    # Ideal ranges for SEO metrics
    IDEAL_KEYWORD_DENSITY_MIN = 0.5  # percent
    IDEAL_KEYWORD_DENSITY_MAX = 2.5  # percent
    IDEAL_CONTENT_LENGTH_MIN = 300   # words
    IDEAL_CONTENT_LENGTH_BLOG = 1500  # words for blog posts
    IDEAL_META_DESC_LENGTH = 155     # characters
    STOP_WORDS = frozenset({
        'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'is', 'it', 'as', 'was', 'were', 'be',
        'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
        'would', 'could', 'should', 'may', 'might', 'can', 'shall', 'this',
        'that', 'these', 'those', 'i', 'you', 'he', 'she', 'we', 'they',
        'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'its', 'our',
        'their', 'not', 'no', 'so', 'if', 'then', 'than', 'too', 'very',
        'just', 'about', 'above', 'after', 'again', 'all', 'also', 'any',
        'are', 'because', 'before', 'between', 'both', 'each', 'few', 'get',
        'got', 'here', 'how', 'into', 'more', 'most', 'new', 'now', 'only',
        'other', 'out', 'over', 'own', 'same', 'some', 'such', 'there',
        'through', 'under', 'up', 'what', 'when', 'where', 'which', 'while',
        'who', 'why',
    })

    def analyze(
        self,
        text: str,
        target_keywords: list[str] | None = None,
    ) -> SEOAnalysisResult:
        """
        Perform a full SEO analysis on the provided text.

        Args:
            text: The content to analyze (may contain HTML/Markdown headings).
            target_keywords: Optional list of target keywords to check density for.

        Returns:
            SEOAnalysisResult with all computed metrics and recommendations.
        """
        keyword_density = self.keyword_density_analysis(text, target_keywords)
        heading_structure = self.heading_structure_analysis(text)
        meta_suggestion = self.meta_description_suggestion(text)
        content_length = self.content_length_analysis(text)

        score = self._compute_score(
            keyword_density, heading_structure, content_length,
        )
        recommendations = self._generate_recommendations(
            keyword_density, heading_structure, content_length, score,
        )

        return SEOAnalysisResult(
            keyword_density=keyword_density,
            heading_structure=heading_structure,
            meta_description_suggestion=meta_suggestion,
            content_length_analysis=content_length,
            score=round(score, 2),
            recommendations=recommendations,
        )

    def keyword_density_analysis(
        self,
        text: str,
        target_keywords: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Analyze keyword density in the text.

        If target_keywords are provided, checks their density specifically.
        Otherwise, extracts the top keywords automatically.

        Returns:
            Dict with per-keyword stats: {keyword: {count, density, status}}.
        """
        words = re.findall(r'[a-zA-Z\u0400-\u04FF]+', text.lower())
        word_count = len(words)

        if word_count == 0:
            return {'total_words': 0, 'keywords': {}}

        # Filter stop words for auto-detection
        content_words = [w for w in words if w not in self.STOP_WORDS and len(w) > 2]
        word_freq = Counter(content_words)

        result: dict[str, Any] = {'total_words': word_count, 'keywords': {}}

        if target_keywords:
            keywords_to_check = [kw.lower() for kw in target_keywords]
        else:
            # Auto-detect top 10 keywords
            keywords_to_check = [kw for kw, _ in word_freq.most_common(10)]

        for keyword in keywords_to_check:
            count = word_freq.get(keyword, 0)
            # Also check multi-word phrases in the original text
            if ' ' in keyword:
                count = text.lower().count(keyword)

            density = (count / word_count * 100) if word_count > 0 else 0
            density = round(density, 2)

            if density < self.IDEAL_KEYWORD_DENSITY_MIN:
                status = 'low'
            elif density > self.IDEAL_KEYWORD_DENSITY_MAX:
                status = 'high'
            else:
                status = 'optimal'

            result['keywords'][keyword] = {
                'count': count,
                'density': density,
                'status': status,
            }

        return result

    def heading_structure_analysis(self, text: str) -> dict[str, Any]:
        """
        Analyze heading hierarchy in text (HTML and Markdown formats).

        Returns:
            Dict with heading counts and structural issues.
        """
        headings: dict[str, int] = {f'h{i}': 0 for i in range(1, 7)}
        heading_list: list[dict[str, Any]] = []
        issues: list[str] = []

        # Match HTML headings
        html_pattern = re.compile(r'<h([1-6])[^>]*>(.*?)</h\1>', re.IGNORECASE)
        for match in html_pattern.finditer(text):
            level = int(match.group(1))
            content = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            headings[f'h{level}'] += 1
            heading_list.append({'level': level, 'text': content})

        # Match Markdown headings
        md_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        for match in md_pattern.finditer(text):
            level = len(match.group(1))
            content = match.group(2).strip()
            headings[f'h{level}'] += 1
            heading_list.append({'level': level, 'text': content})

        # Analyze structure issues
        if headings['h1'] == 0:
            issues.append('Missing H1 heading. Every page should have exactly one H1.')
        elif headings['h1'] > 1:
            issues.append(
                f'Multiple H1 headings found ({headings["h1"]}). '
                f'Use only one H1 per page.'
            )

        # Check for heading level skips
        prev_level = 0
        for h in heading_list:
            if h['level'] > prev_level + 1 and prev_level > 0:
                issues.append(
                    f'Heading level skip detected: H{prev_level} -> H{h["level"]}. '
                    f'Use sequential heading levels.'
                )
            prev_level = h['level']

        if not heading_list:
            issues.append(
                'No headings found. Add headings to improve content structure and SEO.'
            )

        return {
            'counts': headings,
            'headings': heading_list,
            'total': len(heading_list),
            'issues': issues,
        }

    def meta_description_suggestion(self, text: str) -> str:
        """
        Generate a meta description suggestion from the content.

        Extracts the first meaningful sentences and trims to the
        ideal meta description length (155 characters).

        Returns:
            Suggested meta description string.
        """
        # Strip HTML tags and Markdown syntax
        clean = re.sub(r'<[^>]+>', '', text)
        clean = re.sub(r'#{1,6}\s+', '', clean)
        clean = re.sub(r'\*{1,2}(.*?)\*{1,2}', r'\1', clean)
        clean = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', clean)
        clean = re.sub(r'\s+', ' ', clean).strip()

        if not clean:
            return ''

        # Extract first few sentences
        sentences = re.split(r'[.!?]+', clean)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return clean[:self.IDEAL_META_DESC_LENGTH]

        description = ''
        for sentence in sentences:
            candidate = f'{description} {sentence}.'.strip() if description else f'{sentence}.'
            if len(candidate) <= self.IDEAL_META_DESC_LENGTH:
                description = candidate
            else:
                if not description:
                    # First sentence is too long; truncate
                    description = sentence[:self.IDEAL_META_DESC_LENGTH - 3] + '...'
                break

        return description

    def content_length_analysis(self, text: str) -> dict[str, Any]:
        """
        Analyze content length and provide recommendations.

        Returns:
            Dict with word_count, character_count, paragraph_count,
            recommended length, and status.
        """
        # Strip markup for accurate counting
        clean = re.sub(r'<[^>]+>', '', text)
        clean = re.sub(r'#{1,6}\s+', '', clean)

        words = re.findall(r'[a-zA-Z\u0400-\u04FF]+', clean)
        word_count = len(words)
        char_count = len(clean.strip())
        paragraphs = [p.strip() for p in clean.split('\n\n') if p.strip()]
        paragraph_count = max(len(paragraphs), 1)

        if word_count < self.IDEAL_CONTENT_LENGTH_MIN:
            status = 'too_short'
            recommendation = (
                f'Content has {word_count} words. '
                f'Aim for at least {self.IDEAL_CONTENT_LENGTH_MIN} words '
                f'for basic SEO coverage.'
            )
        elif word_count < self.IDEAL_CONTENT_LENGTH_BLOG:
            status = 'acceptable'
            recommendation = (
                f'Content has {word_count} words. '
                f'For comprehensive blog posts, aim for '
                f'{self.IDEAL_CONTENT_LENGTH_BLOG}+ words.'
            )
        else:
            status = 'good'
            recommendation = (
                f'Content length ({word_count} words) is excellent for SEO.'
            )

        return {
            'word_count': word_count,
            'character_count': char_count,
            'paragraph_count': paragraph_count,
            'recommended_min': self.IDEAL_CONTENT_LENGTH_MIN,
            'recommended_blog': self.IDEAL_CONTENT_LENGTH_BLOG,
            'status': status,
            'recommendation': recommendation,
        }

    def _compute_score(
        self,
        keyword_density: dict[str, Any],
        heading_structure: dict[str, Any],
        content_length: dict[str, Any],
    ) -> float:
        """
        Compute an overall SEO score from 0-100.

        Weights: keyword density 30%, heading structure 30%, content length 40%.
        """
        score = 0.0

        # Keyword density score (30 points)
        keywords = keyword_density.get('keywords', {})
        if keywords:
            optimal_count = sum(
                1 for kw in keywords.values() if kw.get('status') == 'optimal'
            )
            keyword_score = (optimal_count / len(keywords)) * 30 if keywords else 0
            score += keyword_score
        else:
            score += 15  # Neutral if no keywords analyzed

        # Heading structure score (30 points)
        issues = heading_structure.get('issues', [])
        total_headings = heading_structure.get('total', 0)
        heading_score = 30.0
        heading_score -= len(issues) * 7.5
        if total_headings == 0:
            heading_score = 0
        score += max(heading_score, 0)

        # Content length score (40 points)
        status = content_length.get('status', 'too_short')
        if status == 'good':
            score += 40
        elif status == 'acceptable':
            score += 25
        else:
            score += 10

        return min(score, 100.0)

    def _generate_recommendations(
        self,
        keyword_density: dict[str, Any],
        heading_structure: dict[str, Any],
        content_length: dict[str, Any],
        score: float,
    ) -> list[str]:
        """Generate prioritized SEO recommendations."""
        recommendations: list[str] = []

        # Keyword recommendations
        keywords = keyword_density.get('keywords', {})
        for kw, data in keywords.items():
            if data.get('status') == 'low':
                recommendations.append(
                    f'Keyword "{kw}" density is low ({data["density"]}%). '
                    f'Try to use it more naturally in your content.'
                )
            elif data.get('status') == 'high':
                recommendations.append(
                    f'Keyword "{kw}" density is too high ({data["density"]}%). '
                    f'Reduce usage to avoid keyword stuffing penalties.'
                )

        # Heading recommendations
        for issue in heading_structure.get('issues', []):
            recommendations.append(issue)

        # Content length recommendations
        if content_length.get('status') != 'good':
            recommendations.append(content_length.get('recommendation', ''))

        if not recommendations:
            recommendations.append(
                'SEO analysis looks good. Continue creating quality content.'
            )

        return recommendations
