"""
Detex — Layer 5: Internet Text Search Service.

Searches for matching text fragments in Elasticsearch index
to detect verbatim or near-verbatim copies from web sources.

Not active in MVP (Phase 1). Activated in Phase 2.
"""

from __future__ import annotations

import logging
from typing import Any

from django.conf import settings

logger = logging.getLogger('apps')


class InternetTextSearchService:
    """
    Layer 5: Internet text search for plagiarism-style detection.

    Searches Elasticsearch index for matching text fragments
    to identify content copied from web sources.

    Weight in ensemble: 5%
    """

    def __init__(self) -> None:
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from elasticsearch import Elasticsearch
                self._client = Elasticsearch(settings.ELASTICSEARCH_URL)
            except Exception as exc:
                logger.warning('Elasticsearch not available: %s', exc)
                self._client = False
        return self._client

    def search_text_fragments(
        self,
        text: str,
        sentences: list[str],
        min_ngram_size: int = 5,
    ) -> dict[str, Any]:
        """
        Search for matching text fragments in Elasticsearch.

        Args:
            text: Full text content.
            sentences: List of sentences to search individually.
            min_ngram_size: Minimum number of words for a valid match.

        Returns:
            Dict with match count, percentage, and details.
        """
        client = self._get_client()
        if not client:
            return {
                'ai_probability': 0.0,
                'details': {
                    'status': 'not_available',
                    'message': 'Elasticsearch not configured.',
                },
            }

        matches = []
        for sentence in sentences:
            if len(sentence.split()) < min_ngram_size:
                continue

            try:
                result = client.search(
                    index='web_content',
                    body={
                        'query': {
                            'match_phrase': {
                                'content': {
                                    'query': sentence,
                                    'slop': 3,
                                }
                            }
                        },
                        'size': 3,
                    },
                )

                if result['hits']['total']['value'] > 0:
                    matches.append({
                        'sentence': sentence,
                        'sources': [
                            hit['_source'].get('url', 'unknown')
                            for hit in result['hits']['hits'][:3]
                        ],
                        'score': result['hits']['max_score'],
                    })
            except Exception:
                continue

        match_percentage = len(matches) / max(1, len(sentences))

        return {
            'ai_probability': min(1.0, match_percentage * 2),
            'details': {
                'total_matches': len(matches),
                'matched_sentences': len(matches),
                'total_sentences': len(sentences),
                'match_percentage': round(match_percentage, 4),
                'matches': matches[:10],
            },
        }
