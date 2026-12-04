"""
Detex -- GEO (Generative Engine Optimization) Service.

Analyzes content readiness for AI-powered search engines and generative
retrieval systems (e.g., Google SGE, Bing Copilot, Perplexity).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class GEOAnalysisResult:
    """Container for GEO analysis results."""

    structured_data_score: float = 0.0
    faq_readiness: float = 0.0
    citation_score: float = 0.0
    recommendations: list[str] = field(default_factory=list)


class GEOOptimizer:
    """
    Analyzes content for Generative Engine Optimization (GEO).

    Evaluates how well content is structured for consumption by
    AI-powered search engines and generative retrieval systems.

    Key analysis areas:
    - Structured data readiness (schema.org, JSON-LD potential)
    - FAQ schema readiness (question-answer pattern detection)
    - Citation and attribution quality (sources, references)

    Usage::

        optimizer = GEOOptimizer()
        result = optimizer.analyze("Your content here...")
    """

    # Patterns that indicate structured content
    DEFINITION_PATTERNS = [
        re.compile(r'\b(?:is defined as|refers to|means|is a|are a)\b', re.IGNORECASE),
        re.compile(r'\b(?:definition|meaning|concept)\b', re.IGNORECASE),
    ]

    # Patterns that indicate FAQ-style content
    QUESTION_PATTERNS = [
        re.compile(r'^(?:what|how|why|when|where|who|which|can|does|is|are|do|will|should)\b.*\?', re.IGNORECASE | re.MULTILINE),
        re.compile(r'<h[2-4][^>]*>.*\?.*</h[2-4]>', re.IGNORECASE),
        re.compile(r'^#{2,4}\s+.*\?', re.MULTILINE),
    ]

    # Citation/reference patterns
    CITATION_PATTERNS = [
        re.compile(r'\b(?:according to|source:|reference:|cited from|as stated by)\b', re.IGNORECASE),
        re.compile(r'\[\d+\]'),  # Numbered citations like [1], [2]
        re.compile(r'\((?:et al\.?|[A-Z][a-z]+,?\s*\d{4})\)'),  # Academic citations
        re.compile(r'https?://\S+'),  # URLs
    ]

    # Patterns indicating lists and structured content
    LIST_PATTERNS = [
        re.compile(r'^\s*[-*+]\s+', re.MULTILINE),  # Markdown lists
        re.compile(r'^\s*\d+[.)]\s+', re.MULTILINE),  # Numbered lists
        re.compile(r'<[ou]l>.*?</[ou]l>', re.IGNORECASE | re.DOTALL),  # HTML lists
    ]

    def analyze(self, text: str) -> GEOAnalysisResult:
        """
        Perform a full GEO analysis on the provided text.

        Args:
            text: The content to analyze.

        Returns:
            GEOAnalysisResult with scores and recommendations.
        """
        structured_data_score = self._compute_structured_data_score(text)
        faq_readiness = self._compute_faq_readiness(text)
        citation_score = self._compute_citation_score(text)

        recommendations = self._generate_recommendations(
            text, structured_data_score, faq_readiness, citation_score,
        )

        return GEOAnalysisResult(
            structured_data_score=round(structured_data_score, 2),
            faq_readiness=round(faq_readiness, 2),
            citation_score=round(citation_score, 2),
            recommendations=recommendations,
        )

    def structured_data_suggestions(self, text: str) -> dict[str, Any]:
        """
        Analyze content and suggest appropriate schema.org structured data types.

        Returns:
            Dict with suggested schemas, current structure quality, and improvement tips.
        """
        suggestions: list[dict[str, str]] = []

        # Check for article-like content
        word_count = len(re.findall(r'\w+', text))
        if word_count > 200:
            suggestions.append({
                'type': 'Article',
                'reason': 'Content length suggests an article format.',
                'schema': 'https://schema.org/Article',
            })

        # Check for definition patterns
        for pattern in self.DEFINITION_PATTERNS:
            if pattern.search(text):
                suggestions.append({
                    'type': 'DefinedTerm',
                    'reason': 'Content contains definitions that can be marked up.',
                    'schema': 'https://schema.org/DefinedTerm',
                })
                break

        # Check for how-to / instructional content
        step_patterns = re.findall(
            r'(?:step\s+\d|first,?\s|second,?\s|third,?\s|finally,?\s)',
            text,
            re.IGNORECASE,
        )
        if len(step_patterns) >= 2:
            suggestions.append({
                'type': 'HowTo',
                'reason': 'Content contains step-by-step instructions.',
                'schema': 'https://schema.org/HowTo',
            })

        # Check for list-based content
        for pattern in self.LIST_PATTERNS:
            matches = pattern.findall(text)
            if len(matches) >= 3:
                suggestions.append({
                    'type': 'ItemList',
                    'reason': 'Content contains structured lists.',
                    'schema': 'https://schema.org/ItemList',
                })
                break

        # Check for FAQ patterns
        question_count = sum(
            len(p.findall(text)) for p in self.QUESTION_PATTERNS
        )
        if question_count >= 2:
            suggestions.append({
                'type': 'FAQPage',
                'reason': f'Found {question_count} question-answer patterns.',
                'schema': 'https://schema.org/FAQPage',
            })

        return {
            'suggested_schemas': suggestions,
            'total_suggestions': len(suggestions),
        }

    def faq_schema_check(self, text: str) -> dict[str, Any]:
        """
        Evaluate content for FAQ schema readiness.

        Detects question-answer pairs and evaluates their quality
        for FAQ rich results.

        Returns:
            Dict with detected Q&A pairs, readiness score, and suggestions.
        """
        qa_pairs: list[dict[str, str]] = []

        # Detect question headings followed by answer paragraphs
        # Pattern: heading with question mark, followed by text
        sections = re.split(r'(?=<h[2-4]|^#{2,4}\s)', text, flags=re.MULTILINE)

        for section in sections:
            # Check for question in heading
            q_match = re.match(
                r'(?:<h[2-4][^>]*>(.*?\?.*?)</h[2-4]>|^#{2,4}\s+(.*?\?.*)$)',
                section.strip(),
                re.MULTILINE | re.IGNORECASE,
            )
            if q_match:
                question = (q_match.group(1) or q_match.group(2) or '').strip()
                question = re.sub(r'<[^>]+>', '', question)
                # Get answer text (rest of section)
                answer_text = section[q_match.end():].strip()
                answer_text = re.sub(r'<[^>]+>', '', answer_text)
                answer_text = re.sub(r'\s+', ' ', answer_text).strip()

                if question and answer_text:
                    qa_pairs.append({
                        'question': question,
                        'answer_preview': answer_text[:200],
                        'answer_length': len(answer_text),
                    })

        # Also detect inline Q&A patterns (Q: ... A: ...)
        qa_inline = re.finditer(
            r'(?:Q:|Question:)\s*(.*?)\n+(?:A:|Answer:)\s*(.*?)(?=\n{2,}|(?:Q:|Question:)|$)',
            text,
            re.IGNORECASE | re.DOTALL,
        )
        for match in qa_inline:
            qa_pairs.append({
                'question': match.group(1).strip(),
                'answer_preview': match.group(2).strip()[:200],
                'answer_length': len(match.group(2).strip()),
            })

        # Evaluate quality
        quality_issues: list[str] = []
        for qa in qa_pairs:
            if qa['answer_length'] < 50:
                quality_issues.append(
                    f'Answer to "{qa["question"][:50]}..." is too short. '
                    f'Aim for 50+ characters for rich results.'
                )
            elif qa['answer_length'] > 500:
                quality_issues.append(
                    f'Answer to "{qa["question"][:50]}..." is very long. '
                    f'Consider breaking into sub-sections.'
                )

        return {
            'qa_pairs': qa_pairs,
            'total_pairs': len(qa_pairs),
            'quality_issues': quality_issues,
            'faq_schema_ready': len(qa_pairs) >= 2 and len(quality_issues) == 0,
        }

    def citation_format_check(self, text: str) -> dict[str, Any]:
        """
        Evaluate citation and source attribution quality.

        Checks for proper source references, which help AI engines
        establish content authority and trustworthiness.

        Returns:
            Dict with citation counts, quality assessment, and suggestions.
        """
        citations: dict[str, list[str]] = {
            'inline_attributions': [],
            'numbered_references': [],
            'academic_citations': [],
            'urls': [],
        }

        # Count each type
        for match in self.CITATION_PATTERNS[0].finditer(text):
            citations['inline_attributions'].append(match.group(0))

        for match in self.CITATION_PATTERNS[1].finditer(text):
            citations['numbered_references'].append(match.group(0))

        for match in self.CITATION_PATTERNS[2].finditer(text):
            citations['academic_citations'].append(match.group(0))

        for match in self.CITATION_PATTERNS[3].finditer(text):
            citations['urls'].append(match.group(0))

        total_citations = sum(len(v) for v in citations.values())
        word_count = len(re.findall(r'\w+', text))

        # Compute citation density (citations per 500 words)
        citation_density = (
            (total_citations / word_count * 500) if word_count > 0 else 0
        )

        suggestions: list[str] = []
        if total_citations == 0:
            suggestions.append(
                'No citations or source attributions found. '
                'Add references to improve content authority for AI engines.'
            )
        elif citation_density < 1.0:
            suggestions.append(
                'Citation density is low. Consider adding more source '
                'attributions throughout the content.'
            )

        if not citations['inline_attributions']:
            suggestions.append(
                'Add inline attributions (e.g., "according to...") '
                'to help AI engines identify authoritative claims.'
            )

        return {
            'citations': {k: len(v) for k, v in citations.items()},
            'total_citations': total_citations,
            'citation_density': round(citation_density, 2),
            'suggestions': suggestions,
        }

    def _compute_structured_data_score(self, text: str) -> float:
        """Score from 0-100 for structured data readiness."""
        score = 0.0
        suggestions = self.structured_data_suggestions(text)
        total = suggestions['total_suggestions']

        # More applicable schemas = better structure
        score += min(total * 20, 60)

        # Check for existing JSON-LD or microdata
        if re.search(r'application/ld\+json|itemscope|itemtype', text, re.IGNORECASE):
            score += 30
        elif re.search(r'schema\.org', text, re.IGNORECASE):
            score += 20

        # Check for clear section structure
        headings = re.findall(r'<h[1-6]|^#{1,6}\s', text, re.MULTILINE)
        if len(headings) >= 3:
            score += 10

        return min(score, 100.0)

    def _compute_faq_readiness(self, text: str) -> float:
        """Score from 0-100 for FAQ schema readiness."""
        faq_check = self.faq_schema_check(text)
        total_pairs = faq_check['total_pairs']
        quality_issues = len(faq_check['quality_issues'])

        if total_pairs == 0:
            return 0.0

        # Base score from Q&A count
        score = min(total_pairs * 20, 70)

        # Bonus for schema readiness
        if faq_check['faq_schema_ready']:
            score += 30

        # Penalty for quality issues
        score -= quality_issues * 10

        return max(min(score, 100.0), 0.0)

    def _compute_citation_score(self, text: str) -> float:
        """Score from 0-100 for citation quality."""
        citation_check = self.citation_format_check(text)
        total = citation_check['total_citations']
        density = citation_check['citation_density']

        if total == 0:
            return 0.0

        # Base score from count
        score = min(total * 10, 50)

        # Density bonus
        if density >= 2.0:
            score += 30
        elif density >= 1.0:
            score += 20
        elif density >= 0.5:
            score += 10

        # Diversity bonus (using multiple citation styles)
        styles_used = sum(
            1 for count in citation_check['citations'].values() if count > 0
        )
        score += min(styles_used * 5, 20)

        return min(score, 100.0)

    def _generate_recommendations(
        self,
        text: str,
        structured_score: float,
        faq_score: float,
        citation_score: float,
    ) -> list[str]:
        """Generate prioritized GEO recommendations."""
        recommendations: list[str] = []

        if structured_score < 50:
            suggestions = self.structured_data_suggestions(text)
            if suggestions['suggested_schemas']:
                schemas = ', '.join(
                    s['type'] for s in suggestions['suggested_schemas']
                )
                recommendations.append(
                    f'Add structured data markup. Suggested schemas: {schemas}.'
                )
            else:
                recommendations.append(
                    'Improve content structure with clear headings, lists, '
                    'and definitions to enable structured data markup.'
                )

        if faq_score < 50:
            recommendations.append(
                'Add FAQ-style question-answer sections to improve '
                'visibility in AI-generated search results.'
            )

        if citation_score < 50:
            recommendations.append(
                'Include source citations and attributions to establish '
                'content authority for generative search engines.'
            )

        # General GEO tips
        word_count = len(re.findall(r'\w+', text))
        if word_count < 500:
            recommendations.append(
                'Content is short for GEO optimization. '
                'Longer, comprehensive content performs better in AI retrieval.'
            )

        # Check for clear, direct answers
        direct_answer_patterns = re.findall(
            r'\b(?:the answer is|in summary|to summarize|in conclusion)\b',
            text,
            re.IGNORECASE,
        )
        if not direct_answer_patterns:
            recommendations.append(
                'Include clear, direct answers to potential questions. '
                'AI engines prefer content with explicit, concise answers.'
            )

        if not recommendations:
            recommendations.append(
                'Content is well-optimized for generative engines. '
                'Continue maintaining structured, well-cited content.'
            )

        return recommendations
