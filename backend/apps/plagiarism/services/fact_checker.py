"""
Detex — Fact Checker Service.

Extracts verifiable factual claims from text, searches the web
for supporting or contradicting evidence, cross-references
multiple sources, and scores each claim's accuracy.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger('apps')

# Configuration
MAX_CLAIMS_PER_TEXT = 50
SEARCH_RESULTS_PER_CLAIM = 5
VERIFICATION_CONFIDENCE_THRESHOLD = 0.6

# Verification status scoring weights
STATUS_SCORES = {
    'verified': 1.0,
    'partially_verified': 0.5,
    'unverified': 0.0,
    'contradicted': -0.5,
}


class FactChecker:
    """
    Checks factual claims in text against web sources.

    Pipeline:
    1. Extract verifiable factual claims using NLP (spaCy/heuristic).
    2. Search the web for each claim using a search API.
    3. Cross-reference each claim against multiple sources.
    4. Score each claim's accuracy and assign verification status.
    5. Compute overall accuracy score.
    """

    def __init__(self):
        """Initialize the FactChecker."""
        self._nlp = None
        self._sbert_model = None

    def check(self, text: str) -> dict:
        """
        Fact-check the given text.

        Args:
            text: The text containing claims to verify.

        Returns:
            Dict containing:
                - claims: List of claim dicts with claim_text,
                  verification_status, confidence, sources, explanation.
                - overall_accuracy: Aggregate accuracy score 0-100.
        """
        if not text or len(text.strip()) < 10:
            return {'claims': [], 'overall_accuracy': 0.0}

        # Extract factual claims
        claims = self._extract_claims(text)

        if not claims:
            return {'claims': [], 'overall_accuracy': 0.0, 'note': 'No verifiable claims found'}

        # Verify each claim
        verified_claims = []
        for claim_text in claims[:MAX_CLAIMS_PER_TEXT]:
            result = self._verify_claim(claim_text)
            verified_claims.append(result)

        # Calculate overall accuracy
        overall_accuracy = self._calculate_overall_accuracy(verified_claims)

        return {
            'claims': verified_claims,
            'overall_accuracy': round(overall_accuracy, 2),
        }

    def _extract_claims(self, text: str) -> list[str]:
        """
        Extract verifiable factual claims from the text.

        Uses a combination of NLP techniques and heuristic rules
        to identify statements that can be fact-checked.

        Args:
            text: The full text.

        Returns:
            List of claim text strings.
        """
        # Split into sentences
        sentences = self._split_sentences(text)

        claims = []
        for sentence in sentences:
            if self._is_factual_claim(sentence):
                # Clean and normalize the claim
                claim = sentence.strip()
                if claim and len(claim) > 10:
                    claims.append(claim)

        return claims

    def _split_sentences(self, text: str) -> list[str]:
        """
        Split text into individual sentences.

        Args:
            text: The text to split.

        Returns:
            List of sentence strings.
        """
        try:
            nlp = self._get_nlp()
            if nlp is not None:
                doc = nlp(text[:100000])  # Limit for performance
                return [sent.text.strip() for sent in doc.sents if sent.text.strip()]
        except Exception as exc:
            logger.debug('spaCy sentence splitting failed: %s', exc)

        # Fallback: regex-based splitting
        sentences = re.split(
            r'(?<=[.!?])\s+(?=[A-Z\u0410-\u042f])',
            text,
        )
        return [s.strip() for s in sentences if s.strip()]

    def _is_factual_claim(self, sentence: str) -> bool:
        """
        Determine if a sentence contains a verifiable factual claim.

        Filters out opinions, questions, commands, and subjective statements.

        Args:
            sentence: A single sentence.

        Returns:
            True if the sentence appears to contain a factual claim.
        """
        sentence_lower = sentence.lower().strip()

        # Skip questions
        if sentence.rstrip().endswith('?'):
            return False

        # Skip very short sentences
        if len(sentence.split()) < 4:
            return False

        # Skip subjective/opinion indicators
        opinion_markers = [
            'i think', 'i believe', 'in my opinion', 'i feel',
            'it seems', 'probably', 'maybe', 'perhaps',
            'should', 'could be', 'might be',
        ]
        if any(marker in sentence_lower for marker in opinion_markers):
            return False

        # Look for factual indicators
        factual_indicators = [
            # Numbers and statistics
            r'\d+%',
            r'\d+\s*(million|billion|trillion|thousand)',
            r'\b\d{4}\b',  # Years
            # Definitive statements
            r'\bis\b', r'\bwas\b', r'\bare\b', r'\bwere\b',
            r'\bhas\b', r'\bhave\b', r'\bhad\b',
            # Named entities often indicate factual claims
            r'[A-Z][a-z]+\s+[A-Z][a-z]+',  # Proper nouns
        ]

        for pattern in factual_indicators:
            if re.search(pattern, sentence):
                return True

        # Check for quantitative claims
        if re.search(r'\d', sentence):
            return True

        # Use spaCy for named entity detection
        try:
            nlp = self._get_nlp()
            if nlp is not None:
                doc = nlp(sentence)
                # If the sentence has named entities, it likely contains a factual claim
                factual_entity_types = {
                    'PERSON', 'ORG', 'GPE', 'LOC', 'DATE', 'TIME',
                    'MONEY', 'PERCENT', 'QUANTITY', 'EVENT',
                }
                entities = [ent for ent in doc.ents if ent.label_ in factual_entity_types]
                if len(entities) >= 1:
                    return True
        except Exception:
            pass

        return False

    def _verify_claim(self, claim_text: str) -> dict:
        """
        Verify a single factual claim against web sources.

        Args:
            claim_text: The claim to verify.

        Returns:
            Dict with claim_text, verification_status, confidence,
            sources, and explanation.
        """
        # Search for supporting/contradicting evidence
        search_results = self._search_web(claim_text)

        # Deduplicate results by URL
        seen_urls: set[str] = set()
        unique_results: list[dict] = []
        for result in search_results:
            url = result.get('url', '').rstrip('/')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
        search_results = unique_results

        if not search_results:
            return {
                'claim_text': claim_text,
                'verification_status': 'unverified',
                'confidence': 0.0,
                'sources': [],
                'explanation': 'No relevant sources found to verify this claim.',
            }

        # Analyze search results for support/contradiction
        support_score, analysis = self._analyze_evidence(claim_text, search_results)

        # Determine verification status
        if support_score >= 0.7:
            status = 'verified'
            confidence = min(1.0, support_score)
        elif support_score >= 0.4:
            status = 'partially_verified'
            confidence = support_score
        elif support_score <= -0.3:
            status = 'contradicted'
            confidence = abs(support_score)
        else:
            status = 'unverified'
            confidence = 0.3

        # Format sources
        sources = [
            {
                'url': result.get('url', ''),
                'title': result.get('title', ''),
                'snippet': result.get('snippet', ''),
            }
            for result in search_results[:3]
        ]

        return {
            'claim_text': claim_text,
            'verification_status': status,
            'confidence': round(confidence, 4),
            'sources': sources,
            'explanation': analysis.get('explanation', ''),
        }

    def _search_web(self, query: str) -> list[dict]:
        """
        Search the web for information about a claim.

        Supports multiple search backends: Google Custom Search API,
        Bing Web Search API, or SerpAPI.

        Args:
            query: The search query (claim text).

        Returns:
            List of search result dicts with url, title, snippet.
        """
        from django.conf import settings

        # Try Google Custom Search API
        google_api_key = getattr(settings, 'GOOGLE_SEARCH_API_KEY', None)
        google_cx = getattr(settings, 'GOOGLE_SEARCH_CX', None)

        if google_api_key and google_cx:
            return self._search_google(query, google_api_key, google_cx)

        # Try SerpAPI
        serp_api_key = getattr(settings, 'SERPAPI_KEY', None)
        if serp_api_key:
            return self._search_serpapi(query, serp_api_key)

        # Try Bing Web Search API
        bing_api_key = getattr(settings, 'BING_SEARCH_API_KEY', None)
        if bing_api_key:
            return self._search_bing(query, bing_api_key)

        logger.warning('No search API configured for fact-checking')
        return []

    def _search_google(
        self,
        query: str,
        api_key: str,
        cx: str,
    ) -> list[dict]:
        """
        Search using Google Custom Search API.

        Args:
            query: Search query.
            api_key: Google API key.
            cx: Custom Search Engine ID.

        Returns:
            List of search result dicts.
        """
        import requests

        try:
            response = requests.get(
                'https://www.googleapis.com/customsearch/v1',
                params={
                    'key': api_key,
                    'cx': cx,
                    'q': query[:200],
                    'num': SEARCH_RESULTS_PER_CLAIM,
                },
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

            return [
                {
                    'url': item.get('link', ''),
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                }
                for item in data.get('items', [])
            ]

        except Exception as exc:
            logger.warning('Google search failed: %s', exc)
            return []

    def _search_serpapi(self, query: str, api_key: str) -> list[dict]:
        """
        Search using SerpAPI.

        Args:
            query: Search query.
            api_key: SerpAPI key.

        Returns:
            List of search result dicts.
        """
        import requests

        try:
            response = requests.get(
                'https://serpapi.com/search.json',
                params={
                    'api_key': api_key,
                    'q': query[:200],
                    'num': SEARCH_RESULTS_PER_CLAIM,
                    'engine': 'google',
                },
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

            return [
                {
                    'url': result.get('link', ''),
                    'title': result.get('title', ''),
                    'snippet': result.get('snippet', ''),
                }
                for result in data.get('organic_results', [])
            ]

        except Exception as exc:
            logger.warning('SerpAPI search failed: %s', exc)
            return []

    def _search_bing(self, query: str, api_key: str) -> list[dict]:
        """
        Search using Bing Web Search API.

        Args:
            query: Search query.
            api_key: Bing API key.

        Returns:
            List of search result dicts.
        """
        import requests

        try:
            response = requests.get(
                'https://api.bing.microsoft.com/v7.0/search',
                headers={'Ocp-Apim-Subscription-Key': api_key},
                params={
                    'q': query[:200],
                    'count': SEARCH_RESULTS_PER_CLAIM,
                    'responseFilter': 'Webpages',
                },
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

            return [
                {
                    'url': page.get('url', ''),
                    'title': page.get('name', ''),
                    'snippet': page.get('snippet', ''),
                }
                for page in data.get('webPages', {}).get('value', [])
            ]

        except Exception as exc:
            logger.warning('Bing search failed: %s', exc)
            return []

    def _analyze_evidence(
        self,
        claim: str,
        search_results: list[dict],
    ) -> tuple[float, dict]:
        """
        Analyze search results to determine if they support or
        contradict the claim.

        Uses Sentence-BERT cosine similarity and keyword analysis
        to score evidence relevance and support.

        Args:
            claim: The factual claim.
            search_results: List of search result dicts.

        Returns:
            Tuple of (support_score from -1 to 1, analysis_dict).
        """
        claim_lower = claim.lower()

        # Extract key terms from the claim
        claim_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', claim_lower))
        # Remove common stop words
        stop_words = {
            'the', 'and', 'was', 'were', 'has', 'have', 'had', 'are',
            'been', 'being', 'that', 'this', 'with', 'from', 'for',
            'not', 'but', 'they', 'his', 'her', 'its', 'which',
        }
        claim_keywords = claim_words - stop_words

        support_scores = []
        contradiction_indicators = 0
        relevant_snippets = []

        for result in search_results:
            snippet = result.get('snippet', '').lower()
            title = result.get('title', '').lower()
            combined = f'{title} {snippet}'

            # Check keyword overlap
            combined_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', combined))
            if not claim_keywords:
                continue

            overlap = claim_keywords & combined_words
            keyword_score = len(overlap) / len(claim_keywords)

            # Check for contradiction indicators
            contradiction_words = [
                'false', 'incorrect', 'wrong', 'debunked', 'myth',
                'misleading', 'inaccurate', 'not true', 'fake',
                'disproven', 'refuted', 'contrary',
            ]
            has_contradiction = any(word in combined for word in contradiction_words)

            if has_contradiction and keyword_score > 0.3:
                contradiction_indicators += 1

            # Semantic similarity using SBERT if available
            semantic_score = self._compute_semantic_similarity(claim, combined)

            if semantic_score is not None:
                relevance_score = keyword_score * 0.4 + semantic_score * 0.6
            else:
                relevance_score = keyword_score

            if relevance_score > 0.3:
                relevant_snippets.append(result.get('snippet', ''))

            if has_contradiction:
                support_scores.append(-relevance_score)
            else:
                support_scores.append(relevance_score)

        if not support_scores:
            return 0.0, {'explanation': 'Could not determine claim accuracy from available sources.'}

        avg_score = sum(support_scores) / len(support_scores)

        # Generate explanation
        if avg_score >= 0.7:
            explanation = (
                'This claim is well-supported by multiple sources. '
                f'Found {len(relevant_snippets)} relevant references.'
            )
        elif avg_score >= 0.4:
            explanation = (
                'This claim has partial support from available sources. '
                'Some details could not be fully verified.'
            )
        elif contradiction_indicators > 0:
            explanation = (
                f'This claim appears to be contradicted by {contradiction_indicators} '
                'source(s). The information may be inaccurate.'
            )
        else:
            explanation = (
                'Insufficient evidence found to verify this claim. '
                'The claim could not be confirmed from available sources.'
            )

        return avg_score, {'explanation': explanation}

    def _compute_semantic_similarity(
        self,
        text1: str,
        text2: str,
    ) -> float | None:
        """
        Compute semantic similarity between two texts using Sentence-BERT.

        Args:
            text1: First text.
            text2: Second text.

        Returns:
            Similarity score 0-1, or None if SBERT is not available.
        """
        sbert = self._get_sbert_model()
        if sbert is None:
            return None

        try:
            import numpy as np

            embeddings = sbert.encode([text1[:500], text2[:500]], show_progress_bar=False)
            similarity = float(np.dot(embeddings[0], embeddings[1]) / (
                np.linalg.norm(embeddings[0]) * np.linalg.norm(embeddings[1]) + 1e-10
            ))
            return max(0.0, similarity)
        except Exception as exc:
            logger.debug('SBERT similarity computation failed: %s', exc)
            return None

    def _calculate_overall_accuracy(self, claims: list[dict]) -> float:
        """
        Calculate overall factual accuracy score.

        Args:
            claims: List of verified claim dicts.

        Returns:
            Overall accuracy percentage 0-100.
        """
        if not claims:
            return 100.0

        total_score = 0.0
        total_weight = 0.0

        for claim in claims:
            status = claim.get('verification_status', 'unverified')
            confidence = claim.get('confidence', 0.0)

            status_score = STATUS_SCORES.get(status, 0.0)
            weight = max(0.1, confidence)

            total_score += status_score * weight
            total_weight += weight

        if total_weight == 0:
            return 0.0

        normalized = total_score / total_weight
        # Map from [-0.5, 1.0] range to [0, 100]
        accuracy = ((normalized + 0.5) / 1.5) * 100
        return min(100.0, max(0.0, accuracy))

    def _get_nlp(self):
        """
        Get or create a spaCy NLP model.

        Returns:
            spaCy Language model, or None if unavailable.
        """
        if self._nlp is not None:
            return self._nlp

        try:
            import spacy
            self._nlp = spacy.load('en_core_web_sm')
            return self._nlp
        except (ImportError, OSError):
            logger.debug('spaCy en_core_web_sm not available')
            return None

    def _get_sbert_model(self):
        """
        Get or create a Sentence-BERT model.

        Returns:
            SentenceTransformer model, or None if unavailable.
        """
        if self._sbert_model is not None:
            return self._sbert_model

        try:
            from sentence_transformers import SentenceTransformer

            from django.conf import settings

            model_name = getattr(
                settings, 'DETEX_SBERT_MODEL_NAME', 'all-MiniLM-L6-v2',
            )
            self._sbert_model = SentenceTransformer(model_name)
            return self._sbert_model
        except ImportError:
            logger.debug('sentence-transformers not installed')
            return None
        except Exception as exc:
            logger.debug('SBERT model load failed: %s', exc)
            return None
