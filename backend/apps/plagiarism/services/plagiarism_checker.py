"""
Detex — Plagiarism Checker Service.

Checks text for plagiarism using Elasticsearch match_phrase queries
for verbatim detection and Sentence-BERT cosine similarity for
paraphrase detection.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import numpy as np

logger = logging.getLogger('apps')

# Configuration
MIN_SHINGLE_WORDS = 8
MAX_SHINGLE_WORDS = 30
SHINGLE_STEP_WORDS = 5
VERBATIM_SIMILARITY_THRESHOLD = 0.90
PARAPHRASE_SIMILARITY_THRESHOLD = 0.75
ES_INDEX_NAME = 'detex_web_content'
SBERT_MODEL_NAME = 'all-MiniLM-L6-v2'


class PlagiarismChecker:
    """
    Checks text for plagiarism against indexed web content.

    Uses a two-stage approach:
    1. Elasticsearch match_phrase for fast verbatim match detection.
    2. Sentence-BERT embeddings with cosine similarity for paraphrase detection.

    Produces a list of matches with source attribution and
    position markers in the original text.
    """

    def __init__(self):
        """Initialize the PlagiarismChecker."""
        self._sbert_model = None
        self._es_client = None

    def check(self, text: str) -> dict:
        """
        Check the given text for plagiarism.

        Args:
            text: The full text to check for plagiarism.

        Returns:
            Dict containing:
                - matches: List of match dicts with matched_text, source_url,
                  source_title, similarity_score, match_type,
                  position_start, position_end.
                - overall_similarity: Estimated overall similarity percentage.
        """
        if not text or len(text.strip()) < 20:
            return {'matches': [], 'overall_similarity': 0.0}

        # Split text into sentences for analysis
        sentences = self._split_into_sentences(text)
        if not sentences:
            return {'matches': [], 'overall_similarity': 0.0}

        # Generate shingles (overlapping text windows)
        shingles = self._generate_shingles(text, sentences)

        all_matches = []

        # Stage 1: Verbatim matching via Elasticsearch
        verbatim_matches = self._search_verbatim(shingles, text)
        all_matches.extend(verbatim_matches)

        # Stage 2: Paraphrase detection via Sentence-BERT
        # Only check sentences not already matched verbatim
        matched_positions = set()
        for match in verbatim_matches:
            for pos in range(match['position_start'], match['position_end']):
                matched_positions.add(pos)

        unmatched_sentences = [
            s for s in sentences
            if s['start'] not in matched_positions
        ]

        if unmatched_sentences:
            paraphrase_matches = self._search_paraphrase(unmatched_sentences, text)
            all_matches.extend(paraphrase_matches)

        # Deduplicate overlapping matches
        all_matches = self._deduplicate_matches(all_matches)

        # Calculate overall similarity
        overall_similarity = self._calculate_overall_similarity(all_matches, len(text))

        return {
            'matches': all_matches,
            'overall_similarity': round(overall_similarity, 2),
        }

    def _split_into_sentences(self, text: str) -> list[dict]:
        """
        Split text into sentences with position tracking.

        Args:
            text: The full text.

        Returns:
            List of dicts with 'text', 'start', 'end' keys.
        """
        sentence_pattern = re.compile(
            r'(?<=[.!?])\s+(?=[A-Z\u0410-\u042f])|(?<=\n)\s*',
        )

        sentences = []
        last_end = 0

        for match in sentence_pattern.finditer(text):
            start = last_end
            end = match.start()
            sentence_text = text[start:end].strip()
            if sentence_text and len(sentence_text.split()) >= 3:
                sentences.append({
                    'text': sentence_text,
                    'start': start,
                    'end': end,
                })
            last_end = match.end()

        # Add the last sentence
        remaining = text[last_end:].strip()
        if remaining and len(remaining.split()) >= 3:
            sentences.append({
                'text': remaining,
                'start': last_end,
                'end': len(text),
            })

        return sentences

    def _generate_shingles(
        self,
        text: str,
        sentences: list[dict],
    ) -> list[dict]:
        """
        Generate overlapping text shingles for matching.

        Args:
            text: Full text.
            sentences: List of sentence dicts.

        Returns:
            List of shingle dicts with 'text', 'start', 'end'.
        """
        words = text.split()
        shingles = []

        if len(words) <= MIN_SHINGLE_WORDS:
            shingles.append({
                'text': text,
                'start': 0,
                'end': len(text),
            })
            return shingles

        # Pre-compute cumulative character offsets for each word
        _char_offsets = []
        _pos = 0
        for w in words:
            idx = text.find(w, _pos)
            if idx == -1:
                idx = _pos
            _char_offsets.append(idx)
            _pos = idx + len(w)

        # Word-level shingles
        for size in range(MIN_SHINGLE_WORDS, min(MAX_SHINGLE_WORDS + 1, len(words) + 1), SHINGLE_STEP_WORDS):
            for i in range(0, len(words) - size + 1, SHINGLE_STEP_WORDS):
                shingle_words = words[i:i + size]
                shingle_text = ' '.join(shingle_words)

                # Use pre-computed character offset for accurate positioning
                start_pos = _char_offsets[i]
                end_pos = _char_offsets[i + size - 1] + len(words[i + size - 1])

                shingles.append({
                    'text': shingle_text,
                    'start': start_pos,
                    'end': min(end_pos, len(text)),
                })

        # Also use sentences as shingles
        for sentence in sentences:
            if len(sentence['text'].split()) >= MIN_SHINGLE_WORDS:
                shingles.append(sentence)

        return shingles

    def _search_verbatim(
        self,
        shingles: list[dict],
        original_text: str,
    ) -> list[dict]:
        """
        Search for verbatim matches using Elasticsearch match_phrase.

        Args:
            shingles: List of text shingles to search.
            original_text: The full original text.

        Returns:
            List of match dicts.
        """
        es = self._get_es_client()
        if es is None:
            return []

        matches = []

        for shingle in shingles:
            try:
                query = {
                    'query': {
                        'match_phrase': {
                            'content': {
                                'query': shingle['text'],
                                'slop': 2,
                            },
                        },
                    },
                    'size': 3,
                    '_source': ['url', 'title', 'content'],
                    'highlight': {
                        'fields': {
                            'content': {
                                'fragment_size': 300,
                                'number_of_fragments': 1,
                            },
                        },
                    },
                }

                response = es.search(index=ES_INDEX_NAME, body=query)
                hits = response.get('hits', {}).get('hits', [])

                for hit in hits:
                    score = hit.get('_score', 0.0)
                    source = hit.get('_source', {})

                    # Calculate exact similarity
                    source_content = source.get('content', '')
                    similarity = self._compute_string_similarity(
                        shingle['text'], source_content,
                    )

                    if similarity >= VERBATIM_SIMILARITY_THRESHOLD:
                        matches.append({
                            'matched_text': shingle['text'],
                            'source_url': source.get('url', ''),
                            'source_title': source.get('title', ''),
                            'similarity_score': round(similarity, 4),
                            'match_type': 'verbatim',
                            'position_start': shingle['start'],
                            'position_end': shingle['end'],
                        })

            except Exception as exc:
                logger.debug('ES search failed for shingle: %s', exc)
                continue

        return matches

    def _search_paraphrase(
        self,
        sentences: list[dict],
        original_text: str,
    ) -> list[dict]:
        """
        Search for paraphrased matches using Sentence-BERT cosine similarity.

        Args:
            sentences: List of sentence dicts to check.
            original_text: The full original text.

        Returns:
            List of match dicts.
        """
        es = self._get_es_client()
        sbert = self._get_sbert_model()

        if sbert is None:
            return []

        matches = []

        # Encode all input sentences at once for efficiency
        sentence_texts = [s['text'] for s in sentences]
        try:
            sentence_embeddings = sbert.encode(sentence_texts, show_progress_bar=False)
        except Exception as exc:
            logger.warning('SBERT encoding failed: %s', exc)
            return []

        for idx, sentence in enumerate(sentences):
            try:
                query_embedding = sentence_embeddings[idx]

                # Search ES using semantic similarity if vector search is available
                candidate_texts = self._get_candidate_texts(sentence['text'], es)

                if not candidate_texts:
                    continue

                # Encode candidates
                candidate_embeddings = sbert.encode(
                    [c['content'] for c in candidate_texts],
                    show_progress_bar=False,
                )

                # Compute cosine similarities
                similarities = self._cosine_similarity_batch(
                    query_embedding, candidate_embeddings,
                )

                for j, similarity in enumerate(similarities):
                    if similarity >= PARAPHRASE_SIMILARITY_THRESHOLD:
                        candidate = candidate_texts[j]
                        matches.append({
                            'matched_text': sentence['text'],
                            'source_url': candidate.get('url', ''),
                            'source_title': candidate.get('title', ''),
                            'similarity_score': round(float(similarity), 4),
                            'match_type': 'paraphrase',
                            'position_start': sentence['start'],
                            'position_end': sentence['end'],
                        })

            except Exception as exc:
                logger.debug('Paraphrase search failed for sentence: %s', exc)
                continue

        return matches

    def _get_candidate_texts(
        self,
        query_text: str,
        es_client,
    ) -> list[dict]:
        """
        Get candidate texts from Elasticsearch for paraphrase comparison.

        Args:
            query_text: The text to find candidates for.
            es_client: Elasticsearch client instance.

        Returns:
            List of dicts with 'content', 'url', 'title'.
        """
        if es_client is None:
            return []

        try:
            # Use more_like_this for semantic candidate retrieval
            query = {
                'query': {
                    'more_like_this': {
                        'fields': ['content'],
                        'like': query_text,
                        'min_term_freq': 1,
                        'min_doc_freq': 1,
                        'max_query_terms': 25,
                    },
                },
                'size': 10,
                '_source': ['url', 'title', 'content'],
            }

            response = es_client.search(index=ES_INDEX_NAME, body=query)
            hits = response.get('hits', {}).get('hits', [])

            return [
                {
                    'content': hit['_source'].get('content', ''),
                    'url': hit['_source'].get('url', ''),
                    'title': hit['_source'].get('title', ''),
                }
                for hit in hits
                if hit['_source'].get('content')
            ]

        except Exception as exc:
            logger.debug('ES candidate retrieval failed: %s', exc)
            return []

    def _compute_string_similarity(self, text1: str, text2: str) -> float:
        """
        Compute string-level similarity between two texts.

        Uses a combination of token overlap and longest common subsequence.

        Args:
            text1: First text.
            text2: Second text.

        Returns:
            Similarity score between 0.0 and 1.0.
        """
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        jaccard = len(intersection) / len(union)

        # Check if text1 is contained in text2
        containment = len(intersection) / len(words1) if words1 else 0.0

        return max(jaccard, containment)

    def _cosine_similarity_batch(
        self,
        query_vec: np.ndarray,
        candidate_vecs: np.ndarray,
    ) -> np.ndarray:
        """
        Compute cosine similarity between a query vector and multiple candidates.

        Args:
            query_vec: Query embedding vector.
            candidate_vecs: Matrix of candidate embedding vectors.

        Returns:
            Array of similarity scores.
        """
        query_norm = query_vec / (np.linalg.norm(query_vec) + 1e-10)
        candidate_norms = candidate_vecs / (
            np.linalg.norm(candidate_vecs, axis=1, keepdims=True) + 1e-10
        )
        similarities = candidate_norms @ query_norm
        return similarities

    def _deduplicate_matches(self, matches: list[dict]) -> list[dict]:
        """
        Remove overlapping matches, keeping the highest-scoring one.

        Args:
            matches: List of match dicts.

        Returns:
            Deduplicated list of matches.
        """
        if not matches:
            return []

        # Sort by similarity score descending
        sorted_matches = sorted(matches, key=lambda m: -m['similarity_score'])
        result = []
        used_ranges = []

        for match in sorted_matches:
            start = match['position_start']
            end = match['position_end']

            # Check for significant overlap with existing matches
            overlapping = False
            for used_start, used_end in used_ranges:
                overlap_start = max(start, used_start)
                overlap_end = min(end, used_end)
                if overlap_end > overlap_start:
                    overlap_length = overlap_end - overlap_start
                    match_length = end - start
                    if match_length > 0 and overlap_length / match_length > 0.5:
                        overlapping = True
                        break

            if not overlapping:
                result.append(match)
                used_ranges.append((start, end))

        return sorted(result, key=lambda m: m['position_start'])

    def _calculate_overall_similarity(
        self,
        matches: list[dict],
        text_length: int,
    ) -> float:
        """
        Calculate overall similarity percentage.

        Args:
            matches: List of deduplicated match dicts.
            text_length: Total length of the original text.

        Returns:
            Overall similarity percentage 0-100.
        """
        if not matches or text_length == 0:
            return 0.0

        # Calculate total matched character coverage
        total_matched = sum(
            m['position_end'] - m['position_start']
            for m in matches
        )

        return min(100.0, (total_matched / text_length) * 100)

    def _get_es_client(self):
        """
        Get or create an Elasticsearch client.

        Returns:
            Elasticsearch client instance, or None if unavailable.
        """
        if self._es_client is not None:
            return self._es_client

        try:
            from django.conf import settings
            from elasticsearch import Elasticsearch

            es_url = getattr(settings, 'ELASTICSEARCH_URL', 'http://localhost:9200')
            es_user = getattr(settings, 'ELASTICSEARCH_USER', None)
            es_password = getattr(settings, 'ELASTICSEARCH_PASSWORD', None)

            kwargs = {
                'hosts': [es_url],
                'timeout': 30,
                'max_retries': 2,
                'retry_on_timeout': True,
            }

            if es_user and es_password:
                kwargs['http_auth'] = (es_user, es_password)

            self._es_client = Elasticsearch(**kwargs)

            # Verify connection
            if not self._es_client.ping():
                logger.warning('Elasticsearch is not reachable')
                self._es_client = None

            return self._es_client

        except ImportError:
            logger.warning('elasticsearch-py not installed')
            return None
        except Exception as exc:
            logger.warning('Failed to connect to Elasticsearch: %s', exc)
            return None

    def _get_sbert_model(self):
        """
        Get or create a Sentence-BERT model.

        Returns:
            SentenceTransformer model instance, or None if unavailable.
        """
        if self._sbert_model is not None:
            return self._sbert_model

        try:
            from sentence_transformers import SentenceTransformer

            from django.conf import settings

            model_name = getattr(
                settings, 'DETEX_SBERT_MODEL_NAME', SBERT_MODEL_NAME,
            )
            self._sbert_model = SentenceTransformer(model_name)
            return self._sbert_model

        except ImportError:
            logger.warning('sentence-transformers not installed')
            return None
        except Exception as exc:
            logger.warning('Failed to load SBERT model: %s', exc)
            return None
