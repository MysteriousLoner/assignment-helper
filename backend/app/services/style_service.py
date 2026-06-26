import re
from collections import Counter

from app.models import Profile


def extract_style(profile: Profile) -> None:
    """Extract lexical features and style analysis from a profile's samples."""
    samples = profile.style_samples
    if not samples:
        return

    all_text = "\n".join(s.passage_text for s in samples)
    sentences = [s.strip() for s in re.split(r'[.!?]+', all_text) if s.strip()]
    words = [w.lower() for w in re.findall(r'\b\w+\b', all_text)]

    if not sentences or not words:
        return

    # Lexical features
    avg_sentence_length = len(words) / len(sentences) if sentences else 0
    vocab_diversity = len(set(words)) / len(words) if words else 0
    word_freq = Counter(words).most_common(20)
    bigrams = Counter(zip(words, words[1:])).most_common(10)

    # Passage clustering: pick 3 representative paragraphs
    paragraphs = [p.strip() for p in all_text.split("\n\n") if len(p.strip()) > 100]
    representative = paragraphs[:3] if len(paragraphs) >= 3 else paragraphs

    lexical_features = {
        "total_words": len(words),
        "total_sentences": len(sentences),
        "avg_sentence_length": round(avg_sentence_length, 1),
        "vocab_diversity": round(vocab_diversity, 3),
        "common_words": [{"word": w, "count": c} for w, c in word_freq],
        "common_bigrams": [{"phrase": f"{a} {b}", "count": c} for (a, b), c in bigrams],
    }

    profile.lexical_features = lexical_features
    profile.style_analysis = {
        "representative_passages": representative,
        "status": "extracted",
    }
