"""
Detex — Constants.

Centralized constants used across the application: AI vocabulary databases,
supported languages, file types, detection weights, readability formulas.
"""

from __future__ import annotations

# ══════════════════════════════════════════
# AI VOCABULARY DATABASE
# Words and phrases that appear significantly more often in AI-generated text.
# Organized by language for multilingual detection support.
# ══════════════════════════════════════════
AI_VOCABULARY_DATABASE: dict[str, set[str]] = {
    'en': {
        # Transition words overused by AI
        'furthermore', 'moreover', 'additionally', 'consequently',
        'nevertheless', 'nonetheless', 'henceforth', 'thereby',
        'thus', 'hence', 'accordingly', 'subsequently',
        # AI-favorite adjectives/adverbs
        'delve', 'landscape', 'comprehensive', 'leverage',
        'facilitate', 'tapestry', 'multifaceted', 'nuanced',
        'pivotal', 'paramount', 'intricate', 'robust',
        'seamless', 'streamline', 'meticulous', 'burgeoning',
        'ubiquitous', 'paradigm', 'synergy', 'holistic',
        'underscores', 'underscored', 'showcases', 'showcased',
        'encompasses', 'revolutionize', 'groundbreaking',
        'cutting-edge', 'spearhead', 'noteworthy', 'elevate',
        # AI-favorite phrases (single words from common AI phrases)
        'crucial', 'essential', 'imperative', 'indispensable',
        'transformative', 'unprecedented', 'remarkable',
    },
    'ru': {
        'безусловно', 'следует отметить', 'в рамках данного',
        'необходимо подчеркнуть', 'представляется целесообразным',
        'в контексте', 'на сегодняшний день', 'вышеупомянутый',
        'нижеследующий', 'вышеизложенный', 'обусловлено',
        'способствует', 'целесообразно', 'комплексный',
        'всеобъемлющий', 'многогранный', 'ключевой',
        'системный', 'взаимосвязь', 'совокупность',
        'непосредственно', 'осуществление', 'реализация',
        'формирование', 'обеспечение', 'содействие',
    },
    'uz': {
        'shuni ta\'kidlash lozimki', 'yuqoridagilardan kelib chiqib',
        'bugungi kunda', 'muhim ahamiyatga ega', 'keng ko\'lamda',
        'ta\'kidlash joiz', 'qayd etish lozim', 'samarali',
        'rivojlantirish', 'takomillashtirish', 'joriy etish',
    },
}

# AI-specific phrases (multi-word)
AI_PHRASE_DATABASE: dict[str, list[str]] = {
    'en': [
        "it's important to note that",
        "it is worth noting that",
        "it should be noted that",
        "let's explore",
        "at its core",
        "in today's rapidly evolving",
        "in the realm of",
        "it's crucial to understand",
        "plays a crucial role",
        "serves as a testament",
        "in conclusion",
        "to sum up",
        "in summary",
        "overall",
        "this highlights the importance of",
        "one cannot underestimate",
        "this underscores",
    ],
    'ru': [
        'следует отметить, что',
        'необходимо подчеркнуть, что',
        'в рамках данного исследования',
        'представляется целесообразным',
        'в контексте вышеизложенного',
        'на основании вышесказанного',
        'таким образом, можно сделать вывод',
    ],
    'uz': [
        'shuni alohida ta\'kidlash lozimki',
        'yuqoridagilardan kelib chiqib aytish mumkinki',
    ],
}

# ══════════════════════════════════════════
# SUPPORTED LANGUAGES
# ══════════════════════════════════════════
SUPPORTED_LANGUAGES = {
    'en': 'English',
    'ru': 'Русский',
    'uz': "O'zbekcha",
}

LANGUAGE_CHOICES = [(code, name) for code, name in SUPPORTED_LANGUAGES.items()]

# ══════════════════════════════════════════
# DETECTION WEIGHTS
# ══════════════════════════════════════════
DEFAULT_DETECTION_WEIGHTS = {
    'statistical': 0.15,
    'binoculars': 0.25,
    'classifier': 0.35,
    'paraphrase': 0.20,
    'internet_search': 0.05,
}

# ══════════════════════════════════════════
# CLASSIFICATION THRESHOLDS
# ══════════════════════════════════════════
CLASSIFICATION_THRESHOLDS = {
    'human_max': 0.15,       # Below this → "human"
    'mixed_max': 0.40,       # Below this → "mixed", above → "ai"
    'confidence_high': 0.05,  # Variance below this → high confidence
    'confidence_medium': 0.15, # Variance below this → medium confidence
    'paraphrase_activation': 0.15,  # Layer 3 score above this → activate Layer 4
    'document_threshold': 0.15,  # Overall score below this → classify as "human"
}

# ══════════════════════════════════════════
# SCAN TYPES AND STATUSES
# ══════════════════════════════════════════
SCAN_TYPE_CHOICES = [
    ('text', 'Text'),
    ('file', 'File'),
    ('url', 'URL'),
    ('batch', 'Batch'),
]

SCAN_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('processing', 'Processing'),
    ('completed', 'Completed'),
    ('failed', 'Failed'),
]

CLASSIFICATION_CHOICES = [
    ('human', 'Human'),
    ('ai', 'AI'),
    ('mixed', 'Mixed'),
    ('ai_paraphrased', 'AI-Paraphrased'),
]

CONFIDENCE_CHOICES = [
    ('high', 'High'),
    ('medium', 'Medium'),
    ('low', 'Low'),
]

# ══════════════════════════════════════════
# PLAN NAMES
# ══════════════════════════════════════════
PLAN_NAMES = [
    ('free', 'Free'),
    ('pro', 'Pro'),
    ('team', 'Team'),
    ('education', 'Education'),
    ('enterprise', 'Enterprise'),
]

SUBSCRIPTION_STATUS_CHOICES = [
    ('active', 'Active'),
    ('canceled', 'Canceled'),
    ('past_due', 'Past Due'),
    ('expired', 'Expired'),
    ('trialing', 'Trialing'),
]

BILLING_PERIOD_CHOICES = [
    ('monthly', 'Monthly'),
    ('yearly', 'Yearly'),
]

# ══════════════════════════════════════════
# HUMANIZER SETTINGS
# ══════════════════════════════════════════
READABILITY_CHOICES = [
    ('high_school', 'High School'),
    ('university', 'University'),
    ('doctorate', 'Doctorate'),
    ('journalist', 'Journalist'),
    ('marketing', 'Marketing'),
]

PURPOSE_CHOICES = [
    ('general', 'General'),
    ('essay', 'Essay'),
    ('email', 'Email'),
    ('marketing', 'Marketing'),
    ('story', 'Story'),
    ('business', 'Business'),
    ('academic', 'Academic'),
]

INTENSITY_CHOICES = [
    ('light', 'Light'),
    ('balanced', 'Balanced'),
    ('deep', 'Deep'),
]
