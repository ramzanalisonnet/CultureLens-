"""
Advanced NER Engine for CultureLens
Uses BERT/RoBERTa Chinese models for Named Entity Recognition
Gracefully falls back to regex when transformer models are unavailable.
"""

import logging
import re
import threading
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

# ─── Model configuration ─────────────────────────────────────────────────────
# UER RoBERTa fine-tuned on CLUENER2020 — excellent for Chinese person/org/place
_DEFAULT_MODEL = "uer/roberta-base-finetuned-cluener2020-chinese"

# Entity types we care about for relationship extraction
_PERSON_ENTITY_TYPES = {"name", "PER", "PERSON"}
_LOCATION_ENTITY_TYPES = {"scene", "LOC", "address"}
_ORG_ENTITY_TYPES = {"organization", "company", "government", "ORG"}

# ─── Singleton NER instance ──────────────────────────────────────────────────
_ner_pipeline = None
_ner_available: Optional[bool] = None
_ner_init_lock = threading.Lock()


def _init_ner_pipeline():
    """Lazily initialize the NER pipeline. Called once on first use."""
    global _ner_pipeline, _ner_available
    if _ner_available is not None:
        return  # already attempted

    with _ner_init_lock:
        # Double-check after acquiring lock
        if _ner_available is not None:
            return

    try:
        from transformers import pipeline as hf_pipeline
        import torch  # noqa: F401 — needed by transformers

        logger.info("Loading Chinese NER model: %s", _DEFAULT_MODEL)
        _ner_pipeline = hf_pipeline(
            "ner",
            model=_DEFAULT_MODEL,
            aggregation_strategy="simple",
            device=-1,  # CPU only — safe for all machines
        )
        _ner_available = True
        logger.info("Chinese NER model loaded successfully")
    except Exception as exc:
        _ner_available = False
        logger.warning(
            "BERT NER unavailable (%s). Falling back to regex NER. "
            "Install transformers + torch for better accuracy.",
            exc,
        )


# ─── Public API ──────────────────────────────────────────────────────────────


def extract_entities(text: str) -> Dict[str, List[Dict]]:
    """
    Extract named entities from Chinese text using BERT/RoBERTa when available.

    Returns a dict with keys:
        persons   – list of {"name": str, "score": float}
        locations – list of {"name": str, "score": float}
        orgs      – list of {"name": str, "score": float}

    Persons are deduplicated and sorted by confidence (highest first).
    """
    _init_ner_pipeline()

    if _ner_available and _ner_pipeline is not None:
        return _extract_with_bert(text)
    return _extract_with_regex(text)


def extract_characters(text: str) -> List[str]:
    """
    Drop-in replacement for the original regex-based extract_characters().
    Returns a deduplicated list of person names found in *text*.
    """
    entities = extract_entities(text)
    return [p["name"] for p in entities["persons"]]


def is_bert_available() -> bool:
    """Check whether the BERT NER model is loaded."""
    _init_ner_pipeline()
    return bool(_ner_available)


# ─── BERT extraction ─────────────────────────────────────────────────────────


def _extract_with_bert(text: str) -> Dict[str, List[Dict]]:
    """Run the transformer NER pipeline and bucket results."""
    # The model has a 512-token limit; for longer texts, chunk and merge.
    chunks = _split_for_model(text, max_chars=450)

    raw_persons: Dict[str, float] = {}
    raw_locations: Dict[str, float] = {}
    raw_orgs: Dict[str, float] = {}

    for chunk in chunks:
        try:
            results = _ner_pipeline(chunk)
        except Exception as exc:
            logger.warning("NER inference error on chunk: %s", exc)
            continue

        for ent in results:
            label = ent["entity_group"]
            word = ent["word"].replace(" ", "")  # model inserts spaces
            score = float(ent["score"])

            if len(word) < 2:
                continue  # skip single-char noise

            if label in _PERSON_ENTITY_TYPES:
                raw_persons[word] = max(raw_persons.get(word, 0), score)
            elif label in _LOCATION_ENTITY_TYPES:
                raw_locations[word] = max(raw_locations.get(word, 0), score)
            elif label in _ORG_ENTITY_TYPES:
                raw_orgs[word] = max(raw_orgs.get(word, 0), score)

    # Also run the classical-literature regex supplement (catches titles like 秦二世)
    # Only add regex hits that don't conflict with higher-confidence BERT results
    bert_names = set(raw_persons.keys())
    regex_chars = _regex_character_names(text)
    for name in regex_chars:
        if name in raw_persons:
            continue
        # Skip if this regex name contains a BERT name or vice-versa (overlap)
        if any(name in bn or bn in name for bn in bert_names):
            continue
        raw_persons[name] = 0.5  # lower confidence for regex-only hits

    return {
        "persons": _dedupe_and_sort(raw_persons),
        "locations": _dedupe_and_sort(raw_locations),
        "orgs": _dedupe_and_sort(raw_orgs),
    }


def _split_for_model(text: str, max_chars: int = 450) -> List[str]:
    """Split text into chunks that fit inside the model token window."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    # Prefer splitting on sentence-ending punctuation
    sentences = [s for s in re.split(r"(?<=[。！？；\n])", text) if s]
    current = ""
    for sent in sentences:
        if len(current) + len(sent) > max_chars and current:
            chunks.append(current)
            current = sent
        else:
            current += sent
    if current:
        chunks.append(current)
    return chunks


# ─── Regex fallback ──────────────────────────────────────────────────────────


def _extract_with_regex(text: str) -> Dict[str, List[Dict]]:
    """Pure regex extraction — same logic as the original extract_characters,
    extended with location / org patterns for API parity."""
    persons = _regex_character_names(text)
    return {
        "persons": [{"name": n, "score": 0.5} for n in persons],
        "locations": [],
        "orgs": [],
    }


def _regex_character_names(text: str) -> List[str]:
    """
    Extract character names via regex heuristics.
    Covers common surnames, title-names (e.g. 秦二世), and action-verb patterns.
    """
    characters: set = set()

    # Pattern 1: 2-3 CJK characters before action verbs
    pattern1 = r"([\u4e00-\u9fff]{2,3})[曰说道见听想笑哭走来去问答叹怒叫骂跪拜]"
    characters.update(re.findall(pattern1, text))

    # Pattern 2: Common Chinese surnames + 1-2 given-name chars
    common_surnames = [
        "贾", "林", "薛", "王", "刘", "关", "张", "赵", "孙", "周",
        "吴", "李", "陈", "曹", "袁", "马", "黄", "杨", "朱", "宋",
        "诸葛", "司马", "欧阳", "上官", "公孙", "夏侯",
    ]
    for surname in common_surnames:
        pattern = f"{surname}[\\u4e00-\\u9fff]{{1,2}}"
        characters.update(re.findall(pattern, text))

    # Pattern 3: Imperial titles (秦二世, 汉武帝, 唐太宗 …)
    title_pattern = r"([\u4e00-\u9fff]{1,2}(?:二世|太宗|太祖|高祖|武帝|文帝|献帝|昭烈帝|后主))"
    characters.update(re.findall(title_pattern, text))

    # Pattern 4: Honourific + name (e.g. 孔明先生, 关公)
    honourific_pattern = r"([\u4e00-\u9fff]{2,3}(?:先生|公|侯|将军|丞相|军师|大人))"
    characters.update(re.findall(honourific_pattern, text))

    # Clean: remove strings that are too short or look like common words
    _stopwords = {
        "大人", "先生", "将军", "丞相", "军师", "天下", "今日", "之后",
        "如何", "不知", "不能", "已经", "然后", "于是", "因此", "所以",
    }

    cleaned = []
    for c in characters:
        c = c.strip()
        if len(c) >= 2 and c not in _stopwords:
            cleaned.append(c)
    return list(set(cleaned))


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _dedupe_and_sort(entity_map: Dict[str, float]) -> List[Dict]:
    """Remove substring duplicates and sort by score descending."""
    # Remove shorter names that are substrings of longer ones
    names = sorted(entity_map.keys(), key=len, reverse=True)
    filtered: Dict[str, float] = {}
    for name in names:
        # Keep if no existing longer name contains this one
        if not any(name in existing and name != existing for existing in filtered):
            filtered[name] = entity_map[name]

    return sorted(
        [{"name": n, "score": s} for n, s in filtered.items()],
        key=lambda x: x["score"],
        reverse=True,
    )
