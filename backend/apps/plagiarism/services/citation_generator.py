"""
Detex — Citation Generator Service.

Generates properly formatted citations in APA, MLA, Chicago,
and Harvard styles from plagiarism match source data.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger('apps')


class CitationGenerator:
    """
    Generates formatted citations from source metadata.

    Supports four major citation styles:
    - APA (7th Edition)
    - MLA (9th Edition)
    - Chicago (17th Edition, Notes-Bibliography)
    - Harvard

    Each method accepts a source dict and returns a formatted citation string.
    """

    SUPPORTED_STYLES = ('apa', 'mla', 'chicago', 'harvard')

    def generate(
        self,
        source: dict,
        style: str = 'apa',
    ) -> str:
        """
        Generate a citation in the specified style.

        Args:
            source: Dict containing source metadata with keys:
                - url (str): Source URL.
                - title (str): Page/article title.
                - author (str, optional): Author name(s).
                - published_date (str, optional): Publication date (ISO format).
                - site_name (str, optional): Website/publisher name.
                - accessed_date (str, optional): Date accessed (ISO format).
            style: Citation style ('apa', 'mla', 'chicago', 'harvard').

        Returns:
            Formatted citation string.

        Raises:
            ValueError: If an unsupported citation style is specified.
        """
        style = style.lower().strip()
        if style not in self.SUPPORTED_STYLES:
            raise ValueError(
                f'Unsupported citation style: {style}. '
                f'Supported styles: {", ".join(self.SUPPORTED_STYLES)}'
            )

        # Normalize source data
        normalized = self._normalize_source(source)

        generators = {
            'apa': self._format_apa,
            'mla': self._format_mla,
            'chicago': self._format_chicago,
            'harvard': self._format_harvard,
        }

        return generators[style](normalized)

    def generate_all(self, source: dict) -> dict[str, str]:
        """
        Generate citations in all supported styles.

        Args:
            source: Dict containing source metadata.

        Returns:
            Dict mapping style name to formatted citation string.
        """
        normalized = self._normalize_source(source)
        return {
            'apa': self._format_apa(normalized),
            'mla': self._format_mla(normalized),
            'chicago': self._format_chicago(normalized),
            'harvard': self._format_harvard(normalized),
        }

    def generate_batch(
        self,
        sources: list[dict],
        style: str = 'apa',
    ) -> list[str]:
        """
        Generate citations for multiple sources in the same style.

        Args:
            sources: List of source metadata dicts.
            style: Citation style to use.

        Returns:
            List of formatted citation strings.
        """
        return [self.generate(source, style) for source in sources]

    def _normalize_source(self, source: dict) -> dict:
        """
        Normalize and fill in missing source metadata.

        Args:
            source: Raw source dict.

        Returns:
            Normalized source dict with all required fields.
        """
        url = source.get('url', '')
        title = source.get('title', '')
        author = source.get('author', '')
        published_date = source.get('published_date', '')
        site_name = source.get('site_name', '')
        accessed_date = source.get('accessed_date', '')

        # Extract site name from URL if not provided
        if not site_name and url:
            parsed = urlparse(url)
            hostname = parsed.hostname or ''
            # Remove 'www.' prefix
            site_name = re.sub(r'^www\.', '', hostname)
            # Capitalize domain parts
            parts = site_name.split('.')
            if parts:
                site_name = parts[0].capitalize()
                if len(parts) > 1:
                    site_name = '.'.join(
                        [parts[0].capitalize()] + parts[1:]
                    )

        # Use current date for accessed_date if not provided
        if not accessed_date:
            accessed_date = datetime.now().strftime('%Y-%m-%d')

        # Parse dates
        pub_date_obj = self._parse_date(published_date)
        access_date_obj = self._parse_date(accessed_date)

        # Parse author name
        author_last, author_first, author_initials = self._parse_author(author)

        return {
            'url': url,
            'title': title or 'Untitled',
            'author': author,
            'author_last': author_last,
            'author_first': author_first,
            'author_initials': author_initials,
            'published_date': published_date,
            'pub_date_obj': pub_date_obj,
            'site_name': site_name,
            'accessed_date': accessed_date,
            'access_date_obj': access_date_obj,
        }

    def _parse_author(self, author: str) -> tuple[str, str, str]:
        """
        Parse an author name string into components.

        Args:
            author: Author name (e.g., "John Smith" or "Smith, J.").

        Returns:
            Tuple of (last_name, first_name, initials).
        """
        if not author:
            return '', '', ''

        author = author.strip()

        # Handle "Last, First" format
        if ',' in author:
            parts = [p.strip() for p in author.split(',', 1)]
            last_name = parts[0]
            first_name = parts[1] if len(parts) > 1 else ''
        else:
            # Handle "First Last" format
            parts = author.split()
            if len(parts) >= 2:
                last_name = parts[-1]
                first_name = ' '.join(parts[:-1])
            else:
                last_name = parts[0]
                first_name = ''

        # Generate initials
        initials = ''
        if first_name:
            initials = '. '.join(
                name[0].upper() for name in first_name.split() if name
            ) + '.'

        return last_name, first_name, initials

    def _parse_date(self, date_str: str) -> datetime | None:
        """
        Parse a date string into a datetime object.

        Args:
            date_str: Date string in various formats.

        Returns:
            datetime object, or None if parsing fails.
        """
        if not date_str:
            return None

        formats = [
            '%Y-%m-%d',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%d %H:%M:%S',
            '%B %d, %Y',
            '%b %d, %Y',
            '%d %B %Y',
            '%d %b %Y',
            '%Y',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue

        return None

    def _format_apa(self, source: dict) -> str:
        """
        Format citation in APA 7th Edition style.

        Format:
        Author, A. A. (Year, Month Day). Title of page. Site Name. URL

        Args:
            source: Normalized source dict.

        Returns:
            APA-formatted citation string.
        """
        parts = []

        # Author
        if source['author_last'] and source['author_initials']:
            parts.append(f"{source['author_last']}, {source['author_initials']}")
        elif source['author']:
            parts.append(source['author'])

        # Date
        if source['pub_date_obj']:
            date_str = source['pub_date_obj'].strftime('%Y, %B %d').rstrip('0').rstrip(' ')
            parts.append(f'({date_str}).')
        else:
            parts.append('(n.d.).')

        # Title (italicized in display, we use plain text)
        title = source['title']
        if not title.endswith('.'):
            title += '.'
        parts.append(title)

        # Site name
        if source['site_name']:
            parts.append(f"{source['site_name']}.")

        # URL
        if source['url']:
            parts.append(source['url'])

        return ' '.join(parts)

    def _format_mla(self, source: dict) -> str:
        """
        Format citation in MLA 9th Edition style.

        Format:
        Author. "Title of Page." Site Name, Day Month Year, URL. Accessed Day Month Year.

        Args:
            source: Normalized source dict.

        Returns:
            MLA-formatted citation string.
        """
        parts = []

        # Author
        if source['author_last'] and source['author_first']:
            parts.append(f"{source['author_last']}, {source['author_first']}.")
        elif source['author']:
            author = source['author']
            if not author.endswith('.'):
                author += '.'
            parts.append(author)

        # Title in quotes
        title = source['title'].rstrip('.')
        parts.append(f'"{title}."')

        # Site name (italicized, represented plain)
        if source['site_name']:
            site = source['site_name']
            if not site.endswith(','):
                site += ','
            parts.append(site)

        # Publication date
        if source['pub_date_obj']:
            date_str = source['pub_date_obj'].strftime('%d %b. %Y').lstrip('0')
            parts.append(f'{date_str},')

        # URL
        if source['url']:
            url = source['url']
            if not url.endswith('.'):
                url += '.'
            parts.append(url)

        # Accessed date
        if source['access_date_obj']:
            access_str = source['access_date_obj'].strftime('%d %b. %Y').lstrip('0')
            parts.append(f'Accessed {access_str}.')

        return ' '.join(parts)

    def _format_chicago(self, source: dict) -> str:
        """
        Format citation in Chicago 17th Edition (Notes-Bibliography) style.

        Format:
        Author. "Title of Page." Site Name. Last modified/Published Month Day, Year. URL.

        Args:
            source: Normalized source dict.

        Returns:
            Chicago-formatted citation string.
        """
        parts = []

        # Author
        if source['author_last'] and source['author_first']:
            parts.append(f"{source['author_last']}, {source['author_first']}.")
        elif source['author']:
            author = source['author']
            if not author.endswith('.'):
                author += '.'
            parts.append(author)

        # Title in quotes
        title = source['title'].rstrip('.')
        parts.append(f'"{title}."')

        # Site name
        if source['site_name']:
            site = source['site_name']
            if not site.endswith('.'):
                site += '.'
            parts.append(site)

        # Publication date
        if source['pub_date_obj']:
            date_str = source['pub_date_obj'].strftime('%B %d, %Y')
            parts.append(f'Published {date_str}.')

        # URL
        if source['url']:
            url = source['url']
            if not url.endswith('.'):
                url += '.'
            parts.append(url)

        return ' '.join(parts)

    def _format_harvard(self, source: dict) -> str:
        """
        Format citation in Harvard style.

        Format:
        Author (Year) Title of page. Available at: URL (Accessed: Day Month Year).

        Args:
            source: Normalized source dict.

        Returns:
            Harvard-formatted citation string.
        """
        parts = []

        # Author
        if source['author_last'] and source['author_initials']:
            parts.append(f"{source['author_last']}, {source['author_initials']}")
        elif source['author']:
            parts.append(source['author'])
        else:
            parts.append(source['site_name'] or 'Unknown')

        # Year
        if source['pub_date_obj']:
            parts.append(f"({source['pub_date_obj'].year})")
        else:
            parts.append('(n.d.)')

        # Title (italicized, represented plain)
        title = source['title']
        if not title.endswith('.'):
            title += '.'
        parts.append(title)

        # Available at URL
        if source['url']:
            parts.append(f"Available at: {source['url']}")

        # Accessed date
        if source['access_date_obj']:
            access_str = source['access_date_obj'].strftime('%d %B %Y').lstrip('0')
            parts.append(f'(Accessed: {access_str}).')
        else:
            parts.append('.')

        return ' '.join(parts)
