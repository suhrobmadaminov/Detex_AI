#!/usr/bin/env python3
"""
Detex — Training Data Generator.

Generates a balanced dataset of AI-generated and human-written texts
for fine-tuning the AI detection model.

Usage:
    # Generate AI texts from all available APIs
    python scripts/training/generate_dataset.py --mode ai --count 10000

    # Collect human texts from public sources
    python scripts/training/generate_dataset.py --mode human --count 10000

    # Generate full balanced dataset
    python scripts/training/generate_dataset.py --mode full --count 50000

    # Build train/val/test splits
    python scripts/training/generate_dataset.py --mode split --input data/raw

Environment variables:
    OPENAI_API_KEY          — OpenAI API key (for GPT-4o)
    ANTHROPIC_API_KEY       — Anthropic API key (for Claude)
    GOOGLE_AI_API_KEY       — Google AI API key (for Gemini)

Output: data/raw/*.jsonl → data/splits/{train,val,test}.jsonl
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import random
import sys
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════
# PROMPTS & TOPICS
# ═══════════════════════════════════════════════════

DOMAINS = {
    'technology': [
        'artificial intelligence', 'blockchain technology', 'cloud computing',
        'cybersecurity threats', 'quantum computing', 'autonomous vehicles',
        'Internet of Things', 'virtual reality', '5G networks', 'robotics',
        'machine learning in healthcare', 'edge computing', 'digital twins',
    ],
    'science': [
        'climate change effects', 'gene editing CRISPR', 'dark matter research',
        'renewable energy sources', 'vaccine development', 'space exploration',
        'ocean acidification', 'neuroscience breakthroughs', 'stem cell therapy',
    ],
    'education': [
        'online learning effectiveness', 'student mental health', 'STEM education',
        'higher education reform', 'academic integrity', 'inclusive classrooms',
        'gamification in learning', 'teacher burnout', 'standardized testing',
    ],
    'business': [
        'startup ecosystem', 'remote work culture', 'sustainable business',
        'supply chain resilience', 'digital transformation', 'venture capital',
        'mergers and acquisitions', 'corporate governance', 'ESG investing',
    ],
    'politics': [
        'democratic institutions', 'election security', 'international diplomacy',
        'immigration policy', 'economic inequality', 'press freedom',
        'social media regulation', 'healthcare reform', 'housing crisis',
    ],
    'lifestyle': [
        'work-life balance', 'mental health awareness', 'sustainable living',
        'travel culture changes', 'fitness trends', 'food sustainability',
        'digital detox', 'minimalism movement', 'pet ownership trends',
    ],
    'culture': [
        'modern art movements', 'streaming music industry', 'film criticism',
        'social media influence on culture', 'literary fiction trends',
        'cultural heritage preservation', 'fashion sustainability',
    ],
}

PROMPT_TEMPLATES = [
    'Write a detailed article about {topic}.',
    'Explain the key aspects of {topic} and why it matters today.',
    'Discuss the pros and cons of {topic} with specific examples.',
    'Write an analytical essay on the impact of {topic} on society.',
    'Provide an in-depth overview of recent developments in {topic}.',
    'Write a persuasive argument about the importance of {topic}.',
    'Compare different perspectives on {topic}.',
    'Write a news-style report about recent events related to {topic}.',
    'Describe the future outlook for {topic} based on current trends.',
    'Write a blog post sharing thoughts on {topic}.',
]

LANGUAGE_INSTRUCTIONS = {
    'en': '',
    'ru': '\n\nВажно: напиши весь текст на русском языке.',
    'uz': "\n\nMuhim: butun matnni o'zbek tilida yozing.",
}

WORD_COUNTS = [
    (50, 100, 0.15),    # 15% short texts
    (100, 200, 0.25),   # 25% medium-short
    (200, 400, 0.30),   # 30% medium
    (400, 700, 0.20),   # 20% medium-long
    (700, 1200, 0.10),  # 10% long
]


def pick_word_count() -> int:
    """Pick a random target word count based on distribution."""
    r = random.random()
    cumulative = 0
    for min_w, max_w, prob in WORD_COUNTS:
        cumulative += prob
        if r <= cumulative:
            return random.randint(min_w, max_w)
    return random.randint(200, 400)


def build_prompt(topic: str, language: str) -> str:
    """Build a generation prompt for the given topic and language."""
    template = random.choice(PROMPT_TEMPLATES)
    word_count = pick_word_count()
    prompt = template.format(topic=topic)
    prompt += f'\n\nWrite approximately {word_count} words.'
    prompt += LANGUAGE_INSTRUCTIONS.get(language, '')
    return prompt


# ═══════════════════════════════════════════════════
# AI TEXT GENERATORS
# ═══════════════════════════════════════════════════

async def generate_openai(prompt: str, model: str = 'gpt-4o') -> str | None:
    """Generate text via OpenAI API."""
    try:
        import openai
        client = openai.AsyncOpenAI()
        response = await client.chat.completions.create(
            model=model,
            messages=[{'role': 'user', 'content': prompt}],
            max_tokens=2048,
            temperature=random.uniform(0.4, 1.0),
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.warning('OpenAI error: %s', e)
        return None


async def generate_anthropic(prompt: str, model: str = 'claude-sonnet-4-20250514') -> str | None:
    """Generate text via Anthropic API."""
    try:
        import anthropic
        client = anthropic.AsyncAnthropic()
        response = await client.messages.create(
            model=model,
            max_tokens=2048,
            messages=[{'role': 'user', 'content': prompt}],
        )
        return response.content[0].text
    except Exception as e:
        logger.warning('Anthropic error: %s', e)
        return None


async def generate_gemini(prompt: str, model: str = 'gemini-1.5-flash') -> str | None:
    """Generate text via Google Gemini API."""
    try:
        import google.generativeai as genai
        genai.configure(api_key=os.getenv('GOOGLE_AI_API_KEY'))
        gm = genai.GenerativeModel(model)
        response = await asyncio.to_thread(gm.generate_content, prompt)
        return response.text
    except Exception as e:
        logger.warning('Gemini error: %s', e)
        return None


# Model pool with weights (more capable models get higher weight)
AI_GENERATORS = []


def _init_generators():
    """Initialize available generators based on API keys."""
    global AI_GENERATORS
    AI_GENERATORS = []

    if os.getenv('OPENAI_API_KEY'):
        AI_GENERATORS.append(('gpt-4o', generate_openai, 0.35))
        AI_GENERATORS.append(('gpt-4o-mini', lambda p: generate_openai(p, 'gpt-4o-mini'), 0.15))
        logger.info('OpenAI API available (gpt-4o, gpt-4o-mini)')

    if os.getenv('ANTHROPIC_API_KEY'):
        AI_GENERATORS.append(('claude-sonnet', generate_anthropic, 0.30))
        logger.info('Anthropic API available (claude-sonnet)')

    if os.getenv('GOOGLE_AI_API_KEY'):
        AI_GENERATORS.append(('gemini-flash', generate_gemini, 0.20))
        logger.info('Google Gemini API available (gemini-flash)')

    if not AI_GENERATORS:
        logger.error('No AI API keys found. Set OPENAI_API_KEY, ANTHROPIC_API_KEY, or GOOGLE_AI_API_KEY.')
        sys.exit(1)

    # Normalize weights
    total = sum(w for _, _, w in AI_GENERATORS)
    AI_GENERATORS = [(n, g, w / total) for n, g, w in AI_GENERATORS]


def pick_generator() -> tuple[str, callable]:
    """Pick a random AI generator based on weights."""
    r = random.random()
    cumulative = 0
    for name, gen_fn, weight in AI_GENERATORS:
        cumulative += weight
        if r <= cumulative:
            return name, gen_fn
    return AI_GENERATORS[-1][0], AI_GENERATORS[-1][1]


async def generate_ai_sample(domain: str, topic: str, language: str) -> dict | None:
    """Generate one AI text sample."""
    model_name, gen_fn = pick_generator()
    prompt = build_prompt(topic, language)

    text = await gen_fn(prompt)
    if not text or len(text.split()) < 30:
        return None

    return {
        'text': text.strip(),
        'label': 'ai',
        'source_model': model_name,
        'language': language,
        'domain': domain,
        'word_count': len(text.split()),
        'timestamp': int(time.time()),
    }


# ═══════════════════════════════════════════════════
# HUMAN TEXT COLLECTORS
# ═══════════════════════════════════════════════════

async def collect_wikipedia(language: str, count: int) -> list[dict]:
    """Collect human-written text from Wikipedia."""
    samples = []
    try:
        import wikipediaapi
        wiki_lang = {'en': 'en', 'ru': 'ru', 'uz': 'uz'}.get(language, 'en')
        wiki = wikipediaapi.Wikipedia(
            user_agent='DetexTrainingBot/1.0 (https://detex.ai)',
            language=wiki_lang,
        )

        # Get random pages via special page
        import requests
        for _ in range(count * 3):  # Over-sample, then filter
            try:
                resp = await asyncio.to_thread(
                    requests.get,
                    f'https://{wiki_lang}.wikipedia.org/api/rest_v1/page/random/summary',
                    headers={'User-Agent': 'DetexTrainingBot/1.0'},
                    timeout=10,
                )
                if resp.status_code != 200:
                    continue

                data = resp.json()
                title = data.get('title', '')
                page = await asyncio.to_thread(lambda t=title: wiki.page(t))

                if not page.exists() or len(page.text.split()) < 50:
                    continue

                # Take first 200-800 words
                words = page.text.split()
                end = min(len(words), random.randint(200, 800))
                text = ' '.join(words[:end])

                samples.append({
                    'text': text,
                    'label': 'human',
                    'source': f'wikipedia_{wiki_lang}',
                    'language': language,
                    'domain': 'encyclopedia',
                    'word_count': len(text.split()),
                    'timestamp': int(time.time()),
                })

                if len(samples) >= count:
                    break

            except Exception as e:
                logger.debug('Wikipedia fetch error: %s', e)
                continue

    except ImportError:
        logger.warning('wikipedia-api not installed, skipping Wikipedia collection')

    logger.info('Collected %d Wikipedia samples (%s)', len(samples), language)
    return samples


async def collect_news_rss(language: str, count: int) -> list[dict]:
    """Collect human-written news articles from RSS feeds."""
    RSS_FEEDS = {
        'en': [
            'http://feeds.bbci.co.uk/news/rss.xml',
            'https://rss.nytimes.com/services/xml/rss/nyt/World.xml',
            'https://feeds.reuters.com/reuters/topNews',
        ],
        'ru': [
            'https://lenta.ru/rss',
            'https://meduza.io/rss/all',
            'https://habr.com/ru/rss/articles/',
        ],
        'uz': [
            'https://daryo.uz/rss',
            'https://kun.uz/rss',
        ],
    }

    samples = []
    try:
        import feedparser
        from bs4 import BeautifulSoup

        feeds = RSS_FEEDS.get(language, RSS_FEEDS['en'])
        for feed_url in feeds:
            try:
                feed = await asyncio.to_thread(feedparser.parse, feed_url)
                for entry in feed.entries[:50]:
                    # Get full text or summary
                    content = ''
                    if hasattr(entry, 'content'):
                        content = entry.content[0].value
                    elif hasattr(entry, 'summary'):
                        content = entry.summary

                    # Strip HTML
                    text = BeautifulSoup(content, 'html.parser').get_text(separator=' ')
                    text = ' '.join(text.split())  # Normalize whitespace

                    if len(text.split()) < 50:
                        continue

                    samples.append({
                        'text': text[:3000],  # Limit size
                        'label': 'human',
                        'source': f'news_{feed_url.split("/")[2]}',
                        'language': language,
                        'domain': 'news',
                        'word_count': len(text.split()),
                        'timestamp': int(time.time()),
                    })

                    if len(samples) >= count:
                        break
            except Exception as e:
                logger.debug('RSS feed error (%s): %s', feed_url, e)

            if len(samples) >= count:
                break

    except ImportError:
        logger.warning('feedparser/beautifulsoup4 not installed, skipping RSS collection')

    logger.info('Collected %d news samples (%s)', len(samples), language)
    return samples


# ═══════════════════════════════════════════════════
# DATASET BUILDER
# ═══════════════════════════════════════════════════

async def generate_ai_dataset(output_dir: Path, total_count: int):
    """Generate AI text samples from multiple LLMs."""
    _init_generators()
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'ai_samples.jsonl'

    # Language distribution: 40% EN, 35% RU, 25% UZ
    lang_distribution = [('en', 0.40), ('ru', 0.35), ('uz', 0.25)]

    samples = []
    semaphore = asyncio.Semaphore(5)  # Max 5 concurrent API calls

    async def bounded_generate(domain, topic, language):
        async with semaphore:
            return await generate_ai_sample(domain, topic, language)

    tasks = []
    generated = 0

    while generated < total_count:
        # Pick language
        r = random.random()
        cumulative = 0
        language = 'en'
        for lang, prob in lang_distribution:
            cumulative += prob
            if r <= cumulative:
                language = lang
                break

        # Pick domain and topic
        domain = random.choice(list(DOMAINS.keys()))
        topic = random.choice(DOMAINS[domain])

        tasks.append(bounded_generate(domain, topic, language))
        generated += 1

        # Process in batches of 20
        if len(tasks) >= 20 or generated >= total_count:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, dict) and result is not None:
                    samples.append(result)
            tasks = []

            logger.info('Progress: %d/%d AI samples generated (%d successful)',
                        generated, total_count, len(samples))

            # Rate limiting
            await asyncio.sleep(1)

    # Save
    with open(output_file, 'w', encoding='utf-8') as f:
        for sample in samples:
            f.write(json.dumps(sample, ensure_ascii=False) + '\n')

    logger.info('Saved %d AI samples to %s', len(samples), output_file)
    return samples


async def collect_human_dataset(output_dir: Path, total_count: int):
    """Collect human-written text from public sources."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'human_samples.jsonl'

    per_source_per_lang = total_count // 6  # 3 languages × 2 sources

    all_samples = []

    for lang in ['en', 'ru', 'uz']:
        wiki_samples = await collect_wikipedia(lang, per_source_per_lang)
        news_samples = await collect_news_rss(lang, per_source_per_lang)
        all_samples.extend(wiki_samples)
        all_samples.extend(news_samples)

    random.shuffle(all_samples)
    all_samples = all_samples[:total_count]

    with open(output_file, 'w', encoding='utf-8') as f:
        for sample in all_samples:
            f.write(json.dumps(sample, ensure_ascii=False) + '\n')

    logger.info('Saved %d human samples to %s', len(all_samples), output_file)
    return all_samples


def split_dataset(input_dir: Path, output_dir: Path):
    """Split raw samples into train/val/test sets (80/10/10)."""
    output_dir.mkdir(parents=True, exist_ok=True)

    all_samples = []
    for jsonl_file in input_dir.glob('*.jsonl'):
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    all_samples.append(json.loads(line))

    random.shuffle(all_samples)

    n = len(all_samples)
    train_end = int(n * 0.80)
    val_end = int(n * 0.90)

    splits = {
        'train': all_samples[:train_end],
        'val': all_samples[train_end:val_end],
        'test': all_samples[val_end:],
    }

    stats = {}
    for split_name, samples in splits.items():
        output_file = output_dir / f'{split_name}.jsonl'
        with open(output_file, 'w', encoding='utf-8') as f:
            for sample in samples:
                f.write(json.dumps(sample, ensure_ascii=False) + '\n')

        ai_count = sum(1 for s in samples if s['label'] == 'ai')
        human_count = sum(1 for s in samples if s['label'] == 'human')
        langs = {}
        for s in samples:
            langs[s.get('language', 'unknown')] = langs.get(s.get('language', 'unknown'), 0) + 1

        stats[split_name] = {
            'total': len(samples),
            'ai': ai_count,
            'human': human_count,
            'languages': langs,
        }

        logger.info('%s: %d samples (AI=%d, Human=%d)', split_name, len(samples), ai_count, human_count)

    # Save metadata
    metadata = {
        'total_samples': n,
        'splits': stats,
        'generation_date': time.strftime('%Y-%m-%d'),
    }
    with open(output_dir / 'metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)

    logger.info('Dataset split complete: %d total samples', n)


# ═══════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════

async def main():
    parser = argparse.ArgumentParser(description='Detex Training Data Generator')
    parser.add_argument('--mode', choices=['ai', 'human', 'full', 'split'], required=True,
                        help='Generation mode: ai (AI texts), human (human texts), full (both), split (create splits)')
    parser.add_argument('--count', type=int, default=10000, help='Number of samples to generate')
    parser.add_argument('--output', type=str, default='data/raw', help='Output directory')
    parser.add_argument('--input', type=str, default='data/raw', help='Input directory (for split mode)')
    parser.add_argument('--splits-dir', type=str, default='data/splits', help='Splits output directory')
    args = parser.parse_args()

    output_dir = Path(args.output)
    splits_dir = Path(args.splits_dir)

    if args.mode == 'ai':
        await generate_ai_dataset(output_dir, args.count)

    elif args.mode == 'human':
        await collect_human_dataset(output_dir, args.count)

    elif args.mode == 'full':
        half = args.count // 2
        logger.info('Generating balanced dataset: %d AI + %d Human', half, half)
        await generate_ai_dataset(output_dir, half)
        await collect_human_dataset(output_dir, half)
        split_dataset(output_dir, splits_dir)

    elif args.mode == 'split':
        split_dataset(Path(args.input), splits_dir)


if __name__ == '__main__':
    asyncio.run(main())
