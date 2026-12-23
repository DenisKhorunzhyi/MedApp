from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from typing import Any, Iterable


DATE_RE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?:\s+(\d{1,2}):(\d{2}))?\b")
NUMBER_TOKEN_RE = re.compile(r"^\s*([<>]?\s*-?\d+(?:[.,]\d+)?)(?:\s*\*)?\s*$")
RANGE_RE = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?)\s*[–—-]\s*(-?\d+(?:[.,]\d+)?)\s*$")
LIMIT_RE = re.compile(r"^\s*([<>≤≥])\s*(-?\d+(?:[.,]\d+)?)\s*$")
PRESSURE_RE = re.compile(r"^\s*(\d{2,3})\s*/\s*(\d{2,3})\s*$")
INLINE_ROW_RE = re.compile(
    r"^(?P<name>.+?)\s+(?P<value>-?\d+(?:[.,]\d+)?)(?:\*)?\s+"
    r"(?P<unit>[^\d]{1,24}?)\s+(?P<ref>(?:-?\d+(?:[.,]\d+)?\s*[–—-]\s*-?\d+(?:[.,]\d+)?)|(?:[<>≤≥]\s*-?\d+(?:[.,]\d+)?))\s*$"
)

DOCUMENT_TYPES: list[tuple[str, str, tuple[str, ...]]] = [
    ("cbc", "Загальний аналіз крові", ("загальний аналіз крові", "розгорнутий аналіз крові", "гемограма", "complete blood count", "cbc")),
    ("urinalysis", "Загальний аналіз сечі", ("аналіз сечі", "аналіз мочі", "urinalysis", "urine analysis")),
    ("coagulation", "Коагулограма", ("коагулограма", "коагулограмма", "coagulation", "inr", "мно", "протромбін")),
    ("thyroid", "Тиреоїдний профіль", ("тиреотроп", "ттг", "tsh", "thyroid", "вільний т4", "free t4")),
    ("hormones", "Гормональне дослідження", ("гормон", "пролактин", "тестостерон", "естрадіол", "кортизол", "progesterone")),
    ("biochemistry", "Біохімічне дослідження", ("біохім", "биохим", "аланінамінотрансфера", "аспартатамінотрансфера", "креатинін", "creatinine", "bilirubin")),
    ("lipids", "Ліпідний профіль", ("ліпідограм", "липидограм", "холестерин", "ldl", "hdl", "тригліцер")),
    ("vitamins", "Вітаміни та мікроелементи", ("вітамін", "витамин", "феритин", "ferritin", "залізо", "iron", "магній", "magnesium")),
    ("ultrasound", "Ультразвукове дослідження", ("узд", "ультразвуков", "ultrasound", "сонограф")),
    ("ecg", "Електрокардіограма", ("електрокардіограм", "электрокардиограм", "екг", "ecg")),
    ("imaging", "Висновок візуалізаційного дослідження", ("мрт", "кт ", "комп'ютерна томограф", "компьютерная томограф", "рентген", "radiology", "x-ray", "mri")),
    ("discharge", "Медична виписка", ("виписка", "выписка", "епікриз", "эпикриз", "discharge summary")),
    ("doctor_note", "Висновок лікаря", ("висновок лікаря", "заключение врача", "консультація", "консультация")),
]

HEADER_NORMALIZED = {
    "назва дослідження", "результат", "одиниці вимірювання", "референтні значення", "коментарi", "коментарі",
    "результати досліджень", "первинна проба венозна кров", "відповідальна особа",
}
META_PREFIXES = (
    "пацієнт", "пациент", "дата народж", "дата рождения", "date of birth", "birth date", "dob",
    "дата замовлення", "дата заказа", "код замовлення", "лаб №", "лаб. №", "стать", "sex", "коментар",
    "відділення", "дата друку", "print date", "№ зам", "номер зам", "c.", "с.", "сторін",
)
CONTINUATION_PREFIXES = ("та ", "і ", "по ", "в ", "у ", "з ", "на ", "еритроцит", "тромбоцит")


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "")
    value = value.casefold().replace("ё", "е")
    value = value.replace("₂", "2").replace("₁", "1").replace("₀", "0")
    value = value.replace("`", "'").replace("’", "'")
    value = re.sub(r"[^\w%+./' -]+", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def _to_float(raw: str) -> float | None:
    raw = raw.strip().replace("*", "")
    raw = re.sub(r"^[<>≤≥]\s*", "", raw)
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        return None


def _result_number(raw: str) -> float | None:
    m = NUMBER_TOKEN_RE.match(raw or "")
    return _to_float(m.group(1)) if m else None


def _reference(raw: str) -> tuple[float | None, float | None] | None:
    raw = (raw or "").strip().replace("*", "")
    m = RANGE_RE.match(raw)
    if m:
        return float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
    m = LIMIT_RE.match(raw)
    if m:
        value = float(m.group(2).replace(",", "."))
        if m.group(1) in ("<", "≤"):
            return None, value
        return value, None
    return None


def _status(value: float, low: float | None, high: float | None) -> str:
    if low is not None and value < low:
        return "low"
    if high is not None and value > high:
        return "high"
    return "normal"


def _unit_key(raw: str | None) -> str:
    raw = (raw or "").strip()
    # Case is semantically meaningful for common Ukrainian CBC units.
    if "Г/л" in raw or "10^9" in raw or "10⁹" in raw:
        return "10^9/l"
    if "Т/л" in raw or "10^12" in raw or "10¹²" in raw:
        return "10^12/l"
    low = _norm(raw)
    replacements = {
        "g/l": "g/l", "г/л": "g/l", "%": "%", "fl": "fl", "фл": "fl", "пг": "pg", "pg": "pg",
        "ммоль/л": "mmol/l", "mmol/l": "mmol/l", "мкмоль/л": "umol/l", "µmol/l": "umol/l",
        "мг/л": "mg/l", "mg/l": "mg/l", "мг/дл": "mg/dl", "mg/dl": "mg/dl",
        "од/л": "u/l", "u/l": "u/l", "ме/л": "iu/l", "iu/l": "iu/l", "ммо/л": "miu/l", "miu/l": "miu/l",
        "мм/год": "mm/h", "мм/ч": "mm/h", "mm/h": "mm/h",
        "нг/мл": "ng/ml", "ng/ml": "ng/ml", "пг/мл": "pg/ml", "pg/ml": "pg/ml",
    }
    return replacements.get(low, low.replace(" ", ""))


def _indicator_aliases(indicator: Any) -> list[str]:
    raw: Iterable[str] = getattr(indicator, "aliases", None) or []
    values = [str(getattr(indicator, "code", "")), str(getattr(indicator, "name", "")), *[str(x) for x in raw]]
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        n = _norm(item)
        if len(n) >= 2 and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def _is_metadata_or_header(raw: str) -> bool:
    n = _norm(raw)
    if not n:
        return True
    if n in HEADER_NORMALIZED:
        return True
    return any(n.startswith(_norm(prefix)) for prefix in META_PREFIXES)


def _likely_unit(raw: str) -> bool:
    if not raw or _reference(raw) is not None or _result_number(raw) is not None:
        return False
    n = _norm(raw)
    exact_units = {
        "с", "сек", "sec", "ratio", "ph", "відн. од.", "відн од", "в п/з", "в п.з.", "в полі зору",
    }
    tokens = (
        "/л", "%", "fl", "фл", "пг", "pg", "ммоль", "мкмоль", "мг/", "нг/", "мкг/", "од/", "ме/",
        "мо/", "ммо/", "мкод/", "пмоль/", "нмоль/", "mmol", "mg/", "u/l", "iu/", "mm/h", "мм/год",
        "мм/ч", "мл/хв", "г/дл", "10^", "10⁹", "10¹²",
    )
    return (n in exact_units or any(t in n for t in tokens)) and len(raw) <= 40


def _candidate_name(lines: list[str], value_idx: int) -> str | None:
    if value_idx <= 0:
        return None
    nearest = lines[value_idx - 1].strip()
    if _is_metadata_or_header(nearest) or _result_number(nearest) is not None or _reference(nearest) is not None or _likely_unit(nearest):
        return None
    name_parts = [nearest]
    # PDF extraction frequently splits a long analyte name over two lines.
    if value_idx >= 2:
        prev = lines[value_idx - 2].strip()
        nearest_norm = _norm(nearest)
        prev_norm = _norm(prev)
        continuation = nearest_norm.startswith(CONTINUATION_PREFIXES) or prev_norm.endswith((" в", " у", " по", " та", " і", " з", " на"))
        if continuation and not _is_metadata_or_header(prev) and _result_number(prev) is None and _reference(prev) is None:
            name_parts.insert(0, prev)
    name = " ".join(x.strip() for x in name_parts)
    if len(name) < 2 or len(name) > 220:
        return None
    return name


def _generic_rows(lines: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    # First handle compact one-line table/OCR rows.
    for line in lines:
        m = INLINE_ROW_RE.match(line.replace("\t", " ").strip())
        if not m:
            continue
        name = m.group("name").strip()
        if _is_metadata_or_header(name):
            continue
        value = _to_float(m.group("value"))
        ref = _reference(m.group("ref"))
        if value is None or ref is None:
            continue
        low, high = ref
        rows.append({"name": name, "value": value, "unit": m.group("unit").strip(), "ref_min": low, "ref_max": high, "source_line": line})

    # Then handle vertically extracted PDF tables.
    for i, raw in enumerate(lines):
        value = _result_number(raw)
        if value is None:
            continue
        name = _candidate_name(lines, i)
        if not name:
            continue
        unit = ""
        ref: tuple[float | None, float | None] | None = None
        cursor = i + 1
        if cursor < len(lines) and _likely_unit(lines[cursor]):
            unit = lines[cursor].strip()
            cursor += 1
        if cursor < len(lines):
            ref = _reference(lines[cursor])
        if ref is None and cursor + 1 < len(lines):
            ref = _reference(lines[cursor + 1])
        if ref is None:
            # Without a reference interval this is too risky for generic unknown-row recognition.
            # Known catalog rows may still be recovered later from inline/simple layouts.
            continue
        low, high = ref
        row = {"name": name, "value": value, "unit": unit, "ref_min": low, "ref_max": high, "source_line": f"{name} {raw} {unit}".strip()}
        # Avoid duplicate compact/vertical extraction of the same visible row.
        signature = (_norm(name), value, _unit_key(unit), low, high)
        if not any((_norm(x["name"]), x["value"], _unit_key(x["unit"]), x["ref_min"], x["ref_max"]) == signature for x in rows):
            rows.append(row)
    return rows


def _name_matches(row_name: str, indicator: Any) -> bool:
    n = _norm(row_name)
    aliases = _indicator_aliases(indicator)
    for alias in aliases:
        if n == alias or n.startswith(alias + " ") or alias.startswith(n + " "):
            return True
    return False


def _map_row(row: dict[str, Any], indicators: list[Any]) -> Any | None:
    matches = [ind for ind in indicators if _name_matches(row["name"], ind)]
    if not matches:
        return None
    if len(matches) == 1:
        return matches[0]

    # Prefer an exact name/alias match before broad prefix matching. This matters for
    # names such as "Лейкоцити" vs "Лейкоцити у сечі".
    row_name = _norm(row["name"])
    exact_name = [ind for ind in matches if row_name in _indicator_aliases(ind)]
    if len(exact_name) == 1:
        return exact_name[0]
    if exact_name:
        matches = exact_name

    row_unit = _unit_key(row.get("unit"))
    if row_unit:
        exact = [ind for ind in matches if _unit_key(getattr(ind, "unit", "")) == row_unit]
        if len(exact) == 1:
            return exact[0]
    # Deterministic fallback; exact aliases and unit-specific catalog entries normally disambiguate.
    return matches[0]


def _date_from_match(m: re.Match[str]) -> str | None:
    day, month, year = map(int, m.group(1, 2, 3))
    hour = int(m.group(4) or 0)
    minute = int(m.group(5) or 0)
    try:
        return datetime(year, month, day, hour, minute).isoformat()
    except ValueError:
        return None


def _find_labeled_date(lines: list[str], labels: tuple[str, ...]) -> str | None:
    norm_labels = tuple(_norm(x) for x in labels)
    for i, line in enumerate(lines):
        n = _norm(line)
        if not any(n.startswith(label) for label in norm_labels):
            continue
        # Same-line date (e.g. "Дата дослідження: 16.09.2026").
        m = DATE_RE.search(line)
        if m:
            parsed = _date_from_match(m)
            if parsed:
                return parsed
        for probe in lines[i + 1:i + 4]:
            # Stop at another metadata label before accidentally taking an unrelated date.
            pn = _norm(probe)
            if any(pn.startswith(x) for x in (_norm("дата народж"), _norm("date of birth"), _norm("birth date"))):
                break
            m = DATE_RE.search(probe)
            if m:
                parsed = _date_from_match(m)
                if parsed:
                    return parsed
    return None


def _find_date(lines: list[str]) -> str | None:
    priority_groups = [
        ("дата забору", "дата взяття", "дата дослідження", "дата исследования", "collection date", "sample date", "study date"),
        ("дата замовлення", "дата заказа", "order date"),
        ("дата друку", "дата печати", "print date", "report date"),
    ]
    for labels in priority_groups:
        found = _find_labeled_date(lines, labels)
        if found:
            return found
    # Last-resort scan explicitly skips birth-date neighborhoods.
    for i, line in enumerate(lines):
        if any(_norm(line).startswith(_norm(x)) for x in ("дата народж", "дата рождения", "date of birth", "birth date", "dob")):
            continue
        if i > 0 and any(_norm(lines[i - 1]).startswith(_norm(x)) for x in ("дата народж", "дата рождения", "date of birth", "birth date", "dob")):
            continue
        m = DATE_RE.search(line)
        if m:
            parsed = _date_from_match(m)
            if parsed:
                return parsed
    return None


def _classify_document(text: str, rows: list[dict[str, Any]]) -> tuple[str, str]:
    n = _norm(text)
    for code, label, keywords in DOCUMENT_TYPES:
        if any(_norm(k) in n for k in keywords):
            return code, label
    if rows:
        return "lab_report", "Лабораторний звіт"
    return "other_medical", "Інший медичний документ"


def _extract_vitals(lines: list[str]) -> dict[str, float | int]:
    aliases = {
        "blood_pressure": ["артеріальний тиск", "артериальное давление", "blood pressure", "bp"],
        "pulse": ["пульс", "pulse", "heart rate"],
        "spo2": ["spo2", "spo 2", "сатурація", "сатурация", "oxygen saturation"],
        "temperature": ["температура", "temperature"],
        "weight_kg": ["вага", "вес", "weight"],
    }
    out: dict[str, float | int] = {}
    for i, line in enumerate(lines):
        n = _norm(line)
        for key, names in aliases.items():
            matched_name = next((_norm(name) for name in names if n == _norm(name) or n.startswith(_norm(name) + " ")), None)
            if not matched_name:
                continue
            probes = [line[len(line.split()[0]):]] if " " in line else []
            probes += lines[i + 1:i + 4]
            if key == "blood_pressure":
                for probe in probes:
                    m = PRESSURE_RE.search(probe.strip())
                    if m:
                        out["systolic"] = int(m.group(1)); out["diastolic"] = int(m.group(2)); break
            else:
                for probe in probes:
                    m = re.search(r"-?\d+(?:[.,]\d+)?", probe)
                    if not m:
                        continue
                    value = float(m.group(0).replace(",", "."))
                    out[key] = int(round(value)) if key in {"pulse", "spo2"} else value
                    break
    return out


def parse_medical_document(text: str, indicators: Iterable[Any]) -> dict[str, Any]:
    """Extract reviewable medical facts without diagnosing the patient.

    Parsing is row-first: table rows are recognized even if an analyte is not yet in
    the catalog. Known rows are then mapped to catalog definitions by name/alias and
    unit; unknown rows stay reviewable for explicit user confirmation/import.
    """
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    indicator_list = list(indicators)
    rows = _generic_rows(lines)
    lab_candidates: list[dict[str, Any]] = []
    unknown_candidates: list[dict[str, Any]] = []

    for row in rows:
        indicator = _map_row(row, indicator_list)
        low, high = row.get("ref_min"), row.get("ref_max")
        value = float(row["value"])
        payload = {
            "value": value,
            "unit": row.get("unit") or (getattr(indicator, "unit", "") if indicator else ""),
            "ref_min": low,
            "ref_max": high,
            "status": _status(value, low, high),
            "source_line": row.get("source_line", "")[:255],
            "confidence": 0.96 if indicator else 0.78,
        }
        if indicator:
            payload.update({
                "indicator_id": int(getattr(indicator, "id")),
                "code": str(getattr(indicator, "code", "")),
                "name": str(getattr(indicator, "name", row["name"])),
            })
            lab_candidates.append(payload)
        else:
            payload.update({
                "indicator_id": None,
                "code": None,
                "name": row["name"],
                "raw_name": row["name"],
                "suggested_code": re.sub(r"[^A-Z0-9]+", "_", unicodedata.normalize("NFKD", row["name"]).encode("ascii", "ignore").decode().upper()).strip("_")[:40] or "AUTO",
            })
            unknown_candidates.append(payload)

    doc_type, doc_label = _classify_document(text, rows)
    all_rows = lab_candidates + unknown_candidates
    return {
        "collected_at": _find_date(lines),
        "document_type": doc_type,
        "document_type_label": doc_label,
        "lab_candidates": lab_candidates,
        "unknown_candidates": unknown_candidates,
        "vital_candidates": _extract_vitals(lines),
        "detected_count": len(all_rows),
        "warnings_count": sum(1 for x in all_rows if x["status"] != "normal"),
    }
