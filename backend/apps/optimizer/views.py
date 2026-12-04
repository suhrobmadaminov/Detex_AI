"""
Detex -- Optimizer Views.

API views for readability analysis, grammar checking, SEO optimization,
and Generative Engine Optimization (GEO).
"""

from __future__ import annotations

import logging
import time

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    GEOResult,
    GrammarResult,
    OptimizationScan,
    ReadabilityResult,
    SEOResult,
)
from .serializers import (
    GEOResultSerializer,
    GrammarResultSerializer,
    OptimizationScanCreateSerializer,
    ReadabilityResultSerializer,
    SEOResultSerializer,
)
from .services.geo_optimizer import GEOOptimizer
from .services.grammar_checker import GrammarChecker
from .services.readability import ReadabilityAnalyzer
from .services.seo_optimizer import SEOOptimizer

logger = logging.getLogger(__name__)


class ReadabilityView(APIView):
    """
    Analyze text readability using six standard formulas.

    POST /api/v1/optimizer/readability/

    Computes Flesch-Kincaid, Flesch Reading Ease, Gunning Fog,
    Coleman-Liau, SMOG, and ARI scores with grade-level interpretation.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Readability analysis',
        description='Analyze text readability with 6 standard formulas (Flesch-Kincaid, Gunning Fog, etc).',
        request=OptimizationScanCreateSerializer,
        responses={201: ReadabilityResultSerializer},
        tags=['Content Optimizer'],
    )
    def post(self, request: Request) -> Response:
        """Analyze text readability and return scores."""
        logger.info('Readability analysis requested by user=%s', request.user.email)
        serializer = OptimizationScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        language = serializer.validated_data.get('language', 'en')

        # Create scan record
        scan = OptimizationScan.objects.create(
            user=request.user,
            text=text,
            scan_type='readability',
            status='processing',
            language=language,
        )

        start_time = time.monotonic()

        try:
            analyzer = ReadabilityAnalyzer()
            scores = analyzer.analyze(text)

            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            result = ReadabilityResult.objects.create(
                scan=scan,
                flesch_kincaid=scores.flesch_kincaid,
                flesch_reading_ease=scores.flesch_reading_ease,
                gunning_fog=scores.gunning_fog,
                coleman_liau=scores.coleman_liau,
                smog=scores.smog,
                ari=scores.ari,
                grade_level=scores.grade_level,
                recommendations=scores.recommendations,
            )

            scan.status = 'completed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])

            return Response(
                ReadabilityResultSerializer(result).data,
                status=status.HTTP_200_OK,
            )

        except Exception:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            scan.status = 'failed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])
            logger.exception('Readability analysis failed for scan %s', scan.id)
            return Response(
                {'error': 'Readability analysis failed. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class GrammarCheckView(APIView):
    """
    Check text for grammar errors.

    POST /api/v1/optimizer/grammar/

    Uses LanguageTool integration for standard languages and
    custom rules for Uzbek language support.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Grammar check',
        description='Check text for grammar and spelling errors with suggested corrections.',
        request=OptimizationScanCreateSerializer,
        responses={200: GrammarResultSerializer},
        tags=['Content Optimizer'],
    )
    def post(self, request: Request) -> Response:
        """Check text grammar and return errors with corrections."""
        logger.info('Grammar check requested by user=%s', request.user.email)
        serializer = OptimizationScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        language = serializer.validated_data.get('language', 'en')

        scan = OptimizationScan.objects.create(
            user=request.user,
            text=text,
            scan_type='grammar',
            status='processing',
            language=language,
        )

        start_time = time.monotonic()

        try:
            checker = GrammarChecker()
            check_result = checker.check(text, language=language)

            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            result = GrammarResult.objects.create(
                scan=scan,
                total_errors=check_result.total_errors,
                errors=check_result.errors,
                corrected_text=check_result.corrected_text,
            )

            scan.status = 'completed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])

            return Response(
                GrammarResultSerializer(result).data,
                status=status.HTTP_200_OK,
            )

        except Exception:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            scan.status = 'failed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])
            logger.exception('Grammar check failed for scan %s', scan.id)
            return Response(
                {'error': 'Grammar check failed. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class SEOAnalyzeView(APIView):
    """
    Analyze text for SEO optimization.

    POST /api/v1/optimizer/seo/

    Evaluates keyword density, heading structure, content length,
    and generates meta description suggestions.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='SEO analysis',
        description='Analyze text for SEO: keyword density, heading structure, meta description, content length.',
        request=OptimizationScanCreateSerializer,
        responses={200: SEOResultSerializer},
        tags=['Content Optimizer'],
    )
    def post(self, request: Request) -> Response:
        """Analyze text SEO and return optimization metrics."""
        logger.info('SEO analysis requested by user=%s', request.user.email)
        serializer = OptimizationScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        language = serializer.validated_data.get('language', 'en')
        target_keywords = serializer.validated_data.get('target_keywords', [])

        scan = OptimizationScan.objects.create(
            user=request.user,
            text=text,
            scan_type='seo',
            status='processing',
            language=language,
        )

        start_time = time.monotonic()

        try:
            optimizer = SEOOptimizer()
            analysis = optimizer.analyze(text, target_keywords=target_keywords or None)

            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            result = SEOResult.objects.create(
                scan=scan,
                keyword_density=analysis.keyword_density,
                heading_structure=analysis.heading_structure,
                meta_description_suggestion=analysis.meta_description_suggestion,
                content_length_analysis=analysis.content_length_analysis,
                score=analysis.score,
                recommendations=analysis.recommendations,
            )

            scan.status = 'completed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])

            return Response(
                SEOResultSerializer(result).data,
                status=status.HTTP_200_OK,
            )

        except Exception:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            scan.status = 'failed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])
            logger.exception('SEO analysis failed for scan %s', scan.id)
            return Response(
                {'error': 'SEO analysis failed. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class GEOAnalyzeView(APIView):
    """
    Analyze text for Generative Engine Optimization (GEO).

    POST /api/v1/optimizer/geo/

    Evaluates structured data readiness, FAQ schema potential,
    and citation quality for AI-powered search engines.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='GEO analysis',
        description='Analyze text for Generative Engine Optimization: structured data, FAQ readiness, citation quality.',
        request=OptimizationScanCreateSerializer,
        responses={200: GEOResultSerializer},
        tags=['Content Optimizer'],
    )
    def post(self, request: Request) -> Response:
        """Analyze text GEO and return optimization metrics."""
        logger.info('GEO analysis requested by user=%s', request.user.email)
        serializer = OptimizationScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        language = serializer.validated_data.get('language', 'en')

        scan = OptimizationScan.objects.create(
            user=request.user,
            text=text,
            scan_type='geo',
            status='processing',
            language=language,
        )

        start_time = time.monotonic()

        try:
            optimizer = GEOOptimizer()
            analysis = optimizer.analyze(text)

            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            result = GEOResult.objects.create(
                scan=scan,
                structured_data_score=analysis.structured_data_score,
                faq_readiness=analysis.faq_readiness,
                citation_score=analysis.citation_score,
                recommendations=analysis.recommendations,
            )

            scan.status = 'completed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])

            return Response(
                GEOResultSerializer(result).data,
                status=status.HTTP_200_OK,
            )

        except Exception:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            scan.status = 'failed'
            scan.processing_time_ms = elapsed_ms
            scan.save(update_fields=['status', 'processing_time_ms'])
            logger.exception('GEO analysis failed for scan %s', scan.id)
            return Response(
                {'error': 'GEO analysis failed. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
