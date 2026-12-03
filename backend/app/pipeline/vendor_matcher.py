from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID

from rapidfuzz import fuzz

from app.pipeline.normalizer import normalize_vendor_name


@dataclass(frozen=True)
class VendorRecord:
    id: UUID
    vendor_code: str
    legal_name: str
    normalized_name: str
    aliases: list[str]
    tax_id: Optional[str]
    status: str  # APPROVED | PENDING | BLOCKED
    allowed_currencies: list[str]


@dataclass(frozen=True)
class VendorCandidate:
    vendor: VendorRecord
    score: float
    matched_on: str


@dataclass(frozen=True)
class VendorMatchResult:
    matched: bool
    exact: bool
    match_type: str  # exact_tax_id | exact_name | exact_alias | fuzzy_only | unknown
    vendor: Optional[VendorRecord] = None
    candidates: list[VendorCandidate] = field(default_factory=list)


def match_vendor(
    extracted_name: Optional[str],
    extracted_tax_id: Optional[str],
    vendors: list[VendorRecord],
    fuzzy_threshold: float = 75.0,
) -> VendorMatchResult:
    norm_tax = extracted_tax_id.strip().upper() if extracted_tax_id else None
    norm_name = normalize_vendor_name(extracted_name)

    # 1. Exact tax ID match
    if norm_tax:
        for v in vendors:
            if v.tax_id and v.tax_id.strip().upper() == norm_tax:
                return VendorMatchResult(matched=True, exact=True, match_type="exact_tax_id", vendor=v)

    # 2. Exact normalized legal-name match
    if norm_name:
        for v in vendors:
            if v.normalized_name == norm_name:
                return VendorMatchResult(matched=True, exact=True, match_type="exact_name", vendor=v)

        # 3. Exact normalized alias match
        for v in vendors:
            for alias in v.aliases:
                if normalize_vendor_name(alias) == norm_name:
                    return VendorMatchResult(matched=True, exact=True, match_type="exact_alias", vendor=v)

        # 4. RapidFuzz candidate suggestions (never authoritative!)
        candidates: list[VendorCandidate] = []
        for v in vendors:
            best_score = fuzz.token_sort_ratio(norm_name, v.normalized_name)
            matched_on = v.legal_name
            for alias in v.aliases:
                norm_alias = normalize_vendor_name(alias)
                if norm_alias:
                    s = fuzz.token_sort_ratio(norm_name, norm_alias)
                    if s > best_score:
                        best_score = s
                        matched_on = alias
            if best_score >= fuzzy_threshold:
                candidates.append(VendorCandidate(vendor=v, score=round(float(best_score), 1), matched_on=matched_on))

        candidates.sort(key=lambda c: c.score, reverse=True)
        if candidates:
            return VendorMatchResult(
                matched=False,
                exact=False,
                match_type="fuzzy_only",
                candidates=candidates[:3],
            )

    return VendorMatchResult(matched=False, exact=False, match_type="unknown")
