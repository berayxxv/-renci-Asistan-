# Azra - Sesli Komut Modulu
"""Turkce sesli ve metin tabanli komutlari yapilandirilmis eylemlere donusturur."""

from dataclasses import dataclass, field
from datetime import date, timedelta
import re
from typing import Optional

_UNITS = {
    "sıfır": 0, "sifir": 0,
    "bir": 1, "tek": 1,
    "iki": 2, "çift": 2, "cift": 2,
    "üç": 3, "uc": 3,
    "dört": 4, "dort": 4,
    "beş": 5, "bes": 5,
    "altı": 6, "alti": 6,
    "yedi": 7,
    "sekiz": 8,
    "dokuz": 9,
}

_TENS = {
    "on": 10,
    "yirmi": 20,
    "otuz": 30,
    "kırk": 40, "kirk": 40,
    "elli": 50,
    "altmış": 60, "altmis": 60,
    "yetmiş": 70, "yetmis": 70,
    "seksen": 80,
    "doksan": 90,
}

_ORDINALS = {
    "birinci": 1, "ilk": 1, "1.": 1,
    "ikinci": 2, "2.": 2,
    "üçüncü": 3, "ucuncu": 3, "3.": 3,
    "dördüncü": 4, "dorduncu": 4, "4.": 4,
    "beşinci": 5, "besinci": 5, "5.": 5,
}

_KIND_SYNONYMS = {
    "quiz": "quiz", "kuiz": "quiz", "kısa sınav": "quiz", "kisa sinav": "quiz",
    "vize": "vize", "arasinav": "vize", "ara sınav": "vize", "ara sinav": "vize",
    "ödev": "odev", "odev": "odev", "proje": "odev",
    "lab": "lab", "laboratuvar": "lab",
    "final": "final", "dönem sonu": "final", "donem sonu": "final",
}

_KIND_DISPLAY = {
    "quiz": "Quiz",
    "vize": "Vize",
    "odev": "Ödev",
    "lab": "Lab",
    "final": "Final",
}


@dataclass
class ParsedCommand:
    """Ayristirilmis sesli komut ciktisi."""

    intent: str  # "set_structure", "set_scores", "add_task", "unknown"
    raw_text: str
    course_name: Optional[str] = None
    components: list[dict] = field(default_factory=list)
    score_updates: list[dict] = field(default_factory=list)
    task_title: Optional[str] = None
    task_date: Optional[str] = None
    summary: str = ""


def tr_lower(text: str) -> str:
    """Turkce I/İ harflerini dogru kuculterek normalize eder."""
    return text.replace("İ", "i").replace("I", "ı").lower().strip()


def _parse_number_words(text: str) -> str:
    """Turkce sayi kelimelerini (or. 'iki', 'otuz beş') rakama cevirir."""
    tokens = text.split()
    out: list[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        clean = tok.strip(",.;:!?")
        if clean in _ORDINALS:
            out.append(f"__ORD_{_ORDINALS[clean]}__")
            i += 1
            continue

        # "yüz" (100) veya "yüzde" ayrimi: "yüzde" oran belirtir, sayi olarak cevirme
        if clean == "yüz" or clean == "yuz":
            out.append("100")
            i += 1
            continue

        if clean in _TENS:
            val = _TENS[clean]
            if i + 1 < len(tokens):
                nxt = tokens[i + 1].strip(",.;:!?")
                if nxt in _UNITS:
                    val += _UNITS[nxt]
                    i += 2
                    out.append(str(val))
                    continue
            out.append(str(val))
            i += 1
            continue

        if clean in _UNITS:
            out.append(str(_UNITS[clean]))
            i += 1
            continue

        out.append(tok)
        i += 1
    return " ".join(out)


def _extract_course_prefix(raw_text: str, norm_text: str) -> tuple[Optional[str], str]:
    """'Veri Yapilari dersinde ...' veya 'Matematik vize 65' gibi ders adini ayirir."""
    match = re.match(
        r"^(?P<course>.+?)\s+ders(?:inde|inin|ine|i|te)\b[:,\s]*(?P<rest>.*)$",
        norm_text,
    )
    if match:
        course_raw = match.group("course").strip(" ,.-")
        rest = match.group("rest").strip()
        # Orijinal buyuk/kucuk harfi koru
        prefix_len = len(course_raw)
        orig_course = raw_text.strip()[:prefix_len].strip(" ,.-")
        return (orig_course or course_raw.title(), rest)

    # Eger cumle bir ders adiyla baslayip ardindan sinav turu geliyorsa (orn. "Matematik vize 65")
    kinds_pattern = r"\b(?:quiz|kuiz|vize|ara\s+sınav|ara\s+sinav|ödev|odev|proje|lab|laboratuvar|final)\b"
    kind_match = re.search(kinds_pattern, norm_text)
    if kind_match and kind_match.start() > 0:
        before = norm_text[: kind_match.start()].strip(" ,.-")
        # Sadece rakam veya baglac yoksa ders adi kabul et
        if before and not re.search(r"\d", before) and before not in {"kaç", "kac", "toplam", "bu", "derste"}:
            orig_course = raw_text.strip()[: kind_match.start()].strip(" ,.-")
            return (orig_course or before.title(), norm_text[kind_match.start():].strip())

    return None, norm_text


def _parse_task_command(raw_text: str, norm_text: str) -> Optional[ParsedCommand]:
    """'bugune fizik odevini ekle' veya 'yarina algoritma quiz calis ekle' gibi gorev komutlari."""
    has_add = any(word in norm_text for word in ("ekle", "hatırlat", "hatirlat", "planla", "yaz"))
    has_day = any(word in norm_text for word in ("bugün", "bugun", "yarın", "yarin", "öbür gün", "obur gun", "planlayıcı", "planlayici"))
    if not (has_add and (has_day or "görev" in norm_text or "gorev" in norm_text or "ödevini" in norm_text or "odevini" in norm_text)):
        return None

    target_date = date.today()
    cleaned = norm_text
    if re.search(r"\byarın[aeıi]?\b|\byarin[aei]?\b", cleaned):
        target_date = date.today() + timedelta(days=1)
        cleaned = re.sub(r"\byarın[aeıi]?\b|\byarin[aei]?\b", " ", cleaned)
    elif re.search(r"\böbür\s+gün[e]?\b|\bobur\s+gun[e]?\b", cleaned):
        target_date = date.today() + timedelta(days=2)
        cleaned = re.sub(r"\böbür\s+gün[e]?\b|\bobur\s+gun[e]?\b", " ", cleaned)
    else:
        cleaned = re.sub(r"\bbugün[eü]?\b|\bbugun[eu]?\b", " ", cleaned)

    cleaned = re.sub(
        r"\b(planlayıcıya|planlayiciya|listeye|görev|gorev|olarak|ekle|hatırlat|hatirlat|planla|yaz)\b",
        " ",
        cleaned,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.-")
    if not cleaned:
        return None

    title = cleaned[0].upper() + cleaned[1:]
    return ParsedCommand(
        intent="add_task",
        raw_text=raw_text,
        task_title=title,
        task_date=target_date.isoformat(),
        summary=f"{target_date.isoformat()} tarihine görev eklendi: {title}",
    )


def _balance_weights(items: list[dict]) -> list[dict]:
    """Belirtilmeyen sinav agirliklarini toplami tam 100 olacak sekilde dengeler."""
    if not items:
        return items

    # Final hic gecmediyse otomatik 1 final ekle
    if not any(item["kind"] == "final" for item in items):
        items.append({"kind": "final", "title": "Final", "weight": None})

    fixed_sum = sum(item["weight"] for item in items if item["weight"] is not None)
    unassigned = [item for item in items if item["weight"] is None]

    if not unassigned:
        return items

    remaining = max(0.0, 100.0 - fixed_sum)
    if remaining == 0.0:
        for item in unassigned:
            item["weight"] = 0.0
        return items

    # Tercih edilen varsayilan agirlik oranlari
    defaults = {"final": 50.0, "vize": 30.0, "quiz": 10.0, "odev": 15.0, "lab": 15.0}

    # Eger hic sabit agirlik yoksa ve kalan 100 ise sezgisel dagit
    raw_shares = [defaults.get(item["kind"], 10.0) for item in unassigned]
    share_sum = sum(raw_shares)
    assigned_sum = 0.0
    for idx, item in enumerate(unassigned):
        if idx == len(unassigned) - 1:
            item["weight"] = round(remaining - assigned_sum, 2)
        else:
            val = round((raw_shares[idx] / share_sum) * remaining, 2)
            # Tam sayiya yakinsa tam sayi yap
            if abs(val - round(val)) < 0.05:
                val = float(round(val))
            item["weight"] = val
            assigned_sum += val

    return items


def _parse_structure_command(
    raw_text: str,
    norm_text: str,
    course_name: Optional[str],
) -> Optional[ParsedCommand]:
    """'2 quiz 1 vize 1 final var' veya 'vize yuzde 30 iki quiz yuzde 20 final yuzde 50'."""
    # Yapi belirtecleri: 'var', 'olacak', 'yüzde', '%', veya adet+sinav kalibi
    norm_text = norm_text.replace("kısa sınav", "quiz").replace("kisa sinav", "quiz")
    norm_text = norm_text.replace("ara sınav", "vize").replace("ara sinav", "vize")
    norm_text = norm_text.replace("arasinav", "vize").replace("kuiz", "quiz")
    norm_text = norm_text.replace("laboratuvar", "lab").replace("proje", "ödev")

    pattern = re.compile(
        r"(?:(?P<count>\d+)\s*(?:tane|adet)?\s*)?"
        r"(?P<kind>quiz|vize|ödev|odev|lab|final)\b"
        r"(?:\s*(?:yüzde|yuzde|%)\s*(?P<pct>\d+(?:[.,]\d+)?))?",
        re.IGNORECASE,
    )

    matches = list(pattern.finditer(norm_text))
    if not matches:
        return None

    has_structure_clue = (
        "var" in norm_text
        or "olacak" in norm_text
        or "yüzde" in norm_text
        or "yuzde" in norm_text
        or "%" in norm_text
        or any(m.group("count") is not None for m in matches)
    )
    if not has_structure_clue:
        return None

    # Ayni tur icin tekrar sayaci
    type_counters: dict[str, int] = {}
    parsed_groups: list[tuple[int, str, Optional[float]]] = []
    for m in matches:
        count = int(m.group("count")) if m.group("count") else 1
        count = max(1, min(count, 10))
        kind_raw = m.group("kind")
        kind = _KIND_SYNONYMS.get(kind_raw, kind_raw)
        pct = float(m.group("pct").replace(",", ".")) if m.group("pct") else None
        parsed_groups.append((count, kind, pct))

    items: list[dict] = []
    for count, kind, pct in parsed_groups:
        per_item_weight: Optional[float] = None
        if pct is not None:
            per_item_weight = round(pct / count, 2)
        for _ in range(count):
            type_counters[kind] = type_counters.get(kind, 0) + 1
            idx = type_counters[kind]
            base_label = _KIND_DISPLAY.get(kind, kind.title())
            items.append({
                "kind": kind,
                "title": f"{base_label} {idx}" if count > 1 or idx > 1 else base_label,
                "weight": per_item_weight,
            })

    # Eger ayni turden birden fazla varsa ilk elemana da "1" etiketi ver (Quiz 1, Quiz 2)
    final_counts: dict[str, int] = {}
    for item in items:
        final_counts[item["kind"]] = final_counts.get(item["kind"], 0) + 1
    running: dict[str, int] = {}
    for item in items:
        k = item["kind"]
        running[k] = running.get(k, 0) + 1
        if final_counts[k] > 1:
            item["title"] = f"{_KIND_DISPLAY[k]} {running[k]}"

    balanced = _balance_weights(items)
    parts_summary = ", ".join(f"{c['title']} (%{int(c['weight']) if c['weight'].is_integer() else c['weight']})" for c in balanced)
    prefix = f"{course_name}: " if course_name else ""
    return ParsedCommand(
        intent="set_structure",
        raw_text=raw_text,
        course_name=course_name,
        components=balanced,
        summary=f"{prefix}{parts_summary}",
    )


def _parse_scores_command(
    raw_text: str,
    norm_text: str,
    course_name: Optional[str],
) -> Optional[ParsedCommand]:
    """'vize 70 quiz 1 85' veya 'birinci quiz 80 vize 65' gibi not girislerini ayristirir."""
    text = norm_text.replace("kısa sınav", "quiz").replace("kisa sinav", "quiz")
    text = text.replace("ara sınav", "vize").replace("ara sinav", "vize")
    text = text.replace("kuiz", "quiz").replace("laboratuvar", "lab")

    # __ORD_1__ quiz 80 -> quiz __ORD_1__ 80 seklinde normalize et
    text = re.sub(
        r"__ORD_(\d+)__\s+(quiz|vize|ödev|odev|lab|final)\b",
        lambda m: f"{m.group(2)} {m.group(1)}",
        text,
    )

    score_pattern = re.compile(
        r"\b(?P<kind>quiz|vize|ödev|odev|lab|final)\b"
        r"(?:\s+(?P<idx>\d{1,2})(?:\s*(?:\.|inci|nci|uncu|üncü))?\b)?"
        r"(?:\s*(?:notu|puanı|puani|:|=)\s*|\s+)"
        r"(?P<score>\d{1,3}(?:[.,]\d+)?)\b"
    )

    updates: list[dict] = []
    for m in score_pattern.finditer(text):
        kind_raw = m.group("kind")
        kind = _KIND_SYNONYMS.get(kind_raw, kind_raw)
        idx = int(m.group("idx")) if m.group("idx") else 1
        score_val = float(m.group("score").replace(",", "."))
        rest = text[m.end():].strip()
        if score_val <= 10 and re.match(
            r"^(?:tane|adet\s+)?(?:quiz|vize|ödev|odev|lab|final)\b(?!\s*(?:notu|puanı|puani|:|=)?\s*\d)",
            rest,
        ):
            continue
        if 0.0 <= score_val <= 100.0:
            updates.append({"kind": kind, "index": idx, "score": score_val})

    if not updates:
        return None

    desc = ", ".join(f"{_KIND_DISPLAY[u['kind']]} {u['index']}: {u['score']}" for u in updates)
    prefix = f"{course_name} - " if course_name else ""
    return ParsedCommand(
        intent="set_scores",
        raw_text=raw_text,
        course_name=course_name,
        score_updates=updates,
        summary=f"{prefix}Not güncellendi ({desc})",
    )


def parse_voice_command(raw_text: str) -> ParsedCommand:
    """Kullanicinin soyledigi veya yazdigi Turkce komutu cozumler."""
    text = (raw_text or "").strip()
    if not text:
        return ParsedCommand(
            intent="unknown",
            raw_text="",
            summary="Boş komut algılandı.",
        )

    norm = _parse_number_words(tr_lower(text))

    # 1. Planlayici gorev komutu mu?
    task_cmd = _parse_task_command(text, norm)
    if task_cmd is not None:
        return task_cmd

    # 2. Ders adini (varsa) ayir
    course_name, body_norm = _extract_course_prefix(text, norm)

    # 3. Acik yapi belirteci varsa once yapi, yoksa once not girisi kontrol et
    has_structure_marker = any(
        w in body_norm for w in ("var", "olacak", "yüzde", "yuzde", "%", "tane", "adet")
    )
    if has_structure_marker:
        struct_cmd = _parse_structure_command(text, body_norm, course_name)
        if struct_cmd is not None:
            return struct_cmd
        score_cmd = _parse_scores_command(text, body_norm, course_name)
        if score_cmd is not None:
            return score_cmd
    else:
        score_cmd = _parse_scores_command(text, body_norm, course_name)
        if score_cmd is not None:
            return score_cmd
        struct_cmd = _parse_structure_command(text, body_norm, course_name)
        if struct_cmd is not None:
            return struct_cmd

    return ParsedCommand(
        intent="unknown",
        raw_text=text,
        summary="Komut anlaşılamadı. Örnek: '2 quiz 1 vize 1 final var' veya 'vize 70 quiz 1 85'.",
    )
