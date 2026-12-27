from __future__ import annotations
from ..production_area import production_area

from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import unicodedata

DIRECTORY = Path(__file__).with_name("knowledge")


@lru_cache(maxsize=1)
def catalog() -> dict:
    return json.loads((DIRECTORY / "topics.json").read_text())


@lru_cache(maxsize=1)
def source_map() -> dict:
    return json.loads((DIRECTORY / "source-map.json").read_text())


@lru_cache(maxsize=1)
def version() -> str:
    return hashlib.sha256((DIRECTORY / "topics.json").read_bytes() + (DIRECTORY / "source-map.json").read_bytes()).hexdigest()[:16]


def normalize(value: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFKD", value.lower().replace("ı", "i")) if not unicodedata.combining(char))


@lru_cache(maxsize=1)
def _indexed_topics() -> tuple[tuple[dict, str, str], ...]:
    """Pre-normalize topic headings and bodies once instead of per query."""
    return tuple(
        (
            topic,
            normalize(" ".join([topic["id"], topic["title"], *topic["aliases"]])),
            normalize(topic["body"]),
        )
        for topic in catalog()["topics"]
    )


@lru_cache(maxsize=1)
def _indexed_source_modules() -> tuple[tuple[str, dict, str, tuple[tuple[dict, str], ...], str], ...]:
    """Pre-normalize module paths, symbol names, and full source for fast lookup."""
    entries = []
    for path, module in source_map()["modules"].items():
        norm_path = normalize(path)
        norm_symbols = tuple((symbol, normalize(symbol["name"])) for symbol in module["symbols"])
        norm_source = normalize(module["source"])
        entries.append((path, module, norm_path, norm_symbols, norm_source))
    return tuple(entries)


_NAV_EXACT_TOKENS = {
    "ac", "acar", "acarim", "acayim", "acmak", "acilir", "aciyorum", "acabilir", "acabilirim",
    "yer", "yeri", "yerde", "yere", "nerde",
    "gidelim", "gideyim", "giderim", "gidebilir", "gidebilirim",
}
_NAV_PREFIXES = (
    "git", "nered", "nerey", "gotur", "sekme", "dugme",
    "buton", "ekran", "alan", "ayar", "tatil", "bakim",
)


def _nav_cue_stems(tokens: list[str]) -> set[str]:
    stems: set[str] = set()
    for token in tokens:
        if token in _NAV_EXACT_TOKENS:
            stems.add(token)
        else:
            for prefix in _NAV_PREFIXES:
                if token.startswith(prefix):
                    stems.add(prefix)
                    break
    return stems


def search_topics(query: str, limit: int = 5) -> list[dict]:
    tokens = re.findall(r"\w+", normalize(query))
    nav_stems = _nav_cue_stems(tokens)
    words = {token for token in tokens if len(token) >= 3} | {stem for stem in nav_stems if len(stem) >= 3}
    ranked = []
    for topic, heading, body in _indexed_topics():
        score = sum(4 * (word in heading) + (word in body) for word in words)
        if topic["id"] == "app-navigation" and nav_stems:
            score += 4 + min(len(nav_stems), 3) * 2
        if score:
            ranked.append((score, topic))
    return [topic for _, topic in sorted(ranked, key=lambda pair: -pair[0])[:limit]]


def read_topic(topic_id: str) -> dict:
    topic = next((topic for topic in catalog()["topics"] if topic["id"] == topic_id), None)
    if topic is None:
        raise ValueError("Bilinmeyen bilgi başlığı")
    return topic


def relevant_topics(query: str, view: str, screens: dict) -> list[dict]:
    """Include visible plan guidance for short questions; keep the three-topic limit.

    Screen values select known explanations only. They do not supply instructions,
    identity, permission, or proof that a write succeeded.
    """
    card = screens.get("collaboration")
    card = card if isinstance(card, dict) else {}
    selected = []
    if card.get("needsRecovery") is True or card.get("cacheWarning") is True:
        selected.append(read_topic("save-recovery"))
    if view == "scenarios" or card.get("controlsOpen") is True or isinstance(screens.get("plan-publication"), dict):
        selected.append(read_topic("plan-workspaces"))
    seen = {topic["id"] for topic in selected}
    for topic in search_topics(query, 3):
        if topic["id"] not in seen:
            selected.append(topic)
            seen.add(topic["id"])
    return selected[:3]


def for_model(topic: dict) -> dict:
    """Teach in the user's vocabulary; implementation notes stay in the maintenance catalog."""
    return {key: topic[key] for key in ("id", "title", "body", "userSources") if key in topic}


def navigation_targets(is_admin: bool) -> list[dict]:
    area = production_area.get()
    return [
        ({**target, "label": "Üretim talebini yükle"} if target["id"] == "order-import" and area == "cubuk-filtre" else target)
        for target in catalog()["navigation"]
        if (is_admin or not target.get("adminOnly")) and (not target.get("productionArea") or target["productionArea"] == area)
    ]


def search_source(query: str) -> list[dict]:
    norm_query = normalize(query)
    words = set(re.findall(r"[\w-]{3,}", norm_query))
    can_scan_body = len(query.strip()) >= 4
    matches = []
    for path, module, norm_path, norm_symbols, norm_source in _indexed_source_modules():
        matched_pairs = [(symbol, norm_name) for symbol, norm_name in norm_symbols if any(word in norm_name for word in words)][:12]
        symbols = [symbol for symbol, _ in matched_pairs]
        score = sum(word in norm_path for word in words) * 8 + len(symbols) * 5
        if any(norm_name == norm_query for _, norm_name in matched_pairs):
            score += 20
        snippets = []
        if not score and can_scan_body and norm_query in norm_source:
            for index, line in enumerate(module["source"].splitlines()):
                if norm_query in normalize(line):
                    snippets.append({"line": index + 1, "text": line[:250]})
                    if len(snippets) >= 3:
                        break
            score = len(snippets)
        if score:
            matches.append((score, {"path": path, "lines": module["lines"], "symbols": symbols, "matches": snippets, "dependencies": module["dependencies"], "endpoints": module["endpoints"]}))
    return [match for _, match in sorted(matches, key=lambda pair: -pair[0])[:6]]


def read_source(path: str, start_line: int = 1, line_count: int = 80) -> dict:
    module = source_map()["modules"].get(path)
    if module is None:
        raise ValueError("Kaynak haritasında bu dosya yok")
    if not 1 <= start_line <= module["lines"] or not 1 <= line_count <= 120:
        raise ValueError("Geçerli satır aralığı seçin (en fazla 120 satır)")
    lines = module["source"].splitlines()
    selected = []
    size = 0
    for index in range(start_line - 1, min(len(lines), start_line - 1 + line_count)):
        line = lines[index]
        # A minified JSX line may be larger than the complete result budget.
        selected.append({"line": index + 1, "text": line[:12000], "truncated": len(line) > 12000})
        size += len(selected[-1]["text"])
        if size >= 12000:
            break
    return {"path": path, "sha256": module["sha256"], "totalLines": len(lines), "lines": selected,
            "nextLine": selected[-1]["line"] + 1 if selected and selected[-1]["line"] < len(lines) else None}
