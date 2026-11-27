import os
import re
import threading
import json
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, field_validator
from backend.database.repositories import AnalysisRunRepository, DatasetRepository
from backend.database.connection import db_manager
from backend.security.jwt import get_current_user
from backend.ai.groq_service import GroqReasoningService
from backend.utils.config import settings
from backend.utils.logger import logger

router = APIRouter(prefix="/api/intelligence", tags=["Intelligence"])

_SAFE_QUERY_RE = re.compile(r'[^\w\s\?\.,\-\'"()]', re.UNICODE)

# Bounded LRU cache for per-run conversation history
_MAX_QA_RUNS = 100
_MAX_QA_MESSAGES_PER_RUN = 20
_qa_history: OrderedDict[str, List[Dict[str, str]]] = OrderedDict()
_qa_lock = threading.Lock()  # guards _qa_history for concurrent async tasks

# Per-run Parquet cache: avoids re-reading the same file on every QA request
_MAX_DF_CACHE = 20
_df_cache: OrderedDict[str, pd.DataFrame] = OrderedDict()
_df_lock = threading.Lock()

async def get_qa_history(run_id: str) -> List[Dict[str, str]]:
    with _qa_lock:
        if run_id in _qa_history:
            _qa_history.move_to_end(run_id)
            return list(_qa_history[run_id])
    if db_manager.is_connected and db_manager.db is not None:
        try:
            doc = await db_manager.db.qa_history.find_one({"run_id": run_id})
            if doc and "history" in doc:
                with _qa_lock:
                    _qa_history[run_id] = doc["history"]
                    if len(_qa_history) > _MAX_QA_RUNS:
                        _qa_history.popitem(last=False)
                return list(doc["history"])
        except Exception as e:
            logger.warning(f"Could not load QA history from DB for run {run_id}: {e}")
    return []

async def save_qa_history(run_id: str, user_question: str, groq_answer: str) -> List[Dict[str, str]]:
    with _qa_lock:
        history = list(_qa_history.get(run_id, []))
        history.append({"role": "user", "content": user_question})
        history.append({"role": "assistant", "content": groq_answer})
        if len(history) > _MAX_QA_MESSAGES_PER_RUN:
            history = history[-_MAX_QA_MESSAGES_PER_RUN:]
        _qa_history[run_id] = history
        _qa_history.move_to_end(run_id)
        if len(_qa_history) > _MAX_QA_RUNS:
            _qa_history.popitem(last=False)
    if db_manager.is_connected and db_manager.db is not None:
        try:
            await db_manager.db.qa_history.update_one(
                {"run_id": run_id},
                {"$set": {"run_id": run_id, "history": history, "updated_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True
            )
        except Exception as e:
            logger.warning(f"Could not persist QA history to DB for run {run_id}: {e}")
    return history

async def delete_qa_history(run_id: str) -> None:
    with _qa_lock:
        _qa_history.pop(run_id, None)
    if db_manager.is_connected and db_manager.db is not None:
        try:
            await db_manager.db.qa_history.delete_one({"run_id": run_id})
        except Exception as e:
            logger.warning(f"Could not delete QA history from DB for run {run_id}: {e}")


def _get_cached_df(cleaned_path: str) -> Optional[pd.DataFrame]:
    """Return a cached DataFrame or None; evicts LRU when full."""
    with _df_lock:
        if cleaned_path in _df_cache:
            _df_cache.move_to_end(cleaned_path)
            return _df_cache[cleaned_path]
    return None


def _cache_df(cleaned_path: str, df: pd.DataFrame) -> None:
    with _df_lock:
        _df_cache[cleaned_path] = df
        _df_cache.move_to_end(cleaned_path)
        if len(_df_cache) > _MAX_DF_CACHE:
            _df_cache.popitem(last=False)

# ── Semantic synonym groups for column mapping ──────────────────────────────
_SYNONYM_GROUPS: Dict[str, List[str]] = {
    "revenue": [
        "revenue", "sales", "income", "earnings", "gross", "proceeds",
        "receipts", "topline", "billing", "amount", "sales_revenue", "total_sales",
        "total_revenue", "order_amount", "gmv", "invoiced", "total_spend"
    ],
    "profit": [
        "profit", "margin", "net", "gain", "earnings", "profit_margin", "net_profit",
        "ebitda", "operating_income", "returns", "bottomline"
    ],
    "cost": [
        "cost", "expense", "spend", "expenditure", "spending", "cogs", "fees", "overhead"
    ],
    "price": [
        "price", "mrp", "sale_price", "unit_price", "cost_per_unit", "fare", "ticket"
    ],
    "quantity": [
        "quantity", "qty", "volume", "units", "items", "count", "sold", "units_sold",
        "orders", "transactions", "sales_count", "pieces", "shipments"
    ],
    "discount": [
        "discount", "rebate", "discount_rate", "discount_percentage", "markdown", "deduction", "promo"
    ],
    "product": [
        "product", "item", "model", "phone", "phone_model", "device", "sku", "article",
        "good", "title", "product_name", "model_name", "equipment", "gadget"
    ],
    "model": [
        "model", "phone_model", "device_model", "version", "edition", "product_name", "product"
    ],
    "brand": [
        "brand", "manufacturer", "make", "vendor", "company", "oem", "producer"
    ],
    "category": [
        "category", "dept", "department", "segment", "type", "class", "group", "genre",
        "sector", "product_category", "classification"
    ],
    "customer": [
        "customer", "client", "user", "buyer", "shopper", "consumer", "account",
        "subscriber", "member", "customer_segment", "customer_id", "patient"
    ],
    "rating": [
        "rating", "star_rating", "review", "satisfaction", "csat", "nps",
        "stars", "number_of_ratings", "number_of_reviews", "feedback", "ratings", "reviews"
    ],
    "date": [
        "date", "time", "timestamp", "datetime", "order_date", "transaction_date",
        "sale_date", "day", "month", "year", "quarter", "created_at", "period"
    ],
    "region": [
        "region", "location", "territory", "zone", "area", "city", "state", "country", "market"
    ],
    "churn": [
        "churn", "attrition", "retained", "retention", "status", "churn_rate", "active"
    ],
    "age": [
        "age", "tenure", "duration", "lifespan", "years", "months", "experience"
    ],
    "salary": [
        "salary", "wage", "pay", "compensation", "income", "stipend", "remuneration"
    ],
    "calories": [
        "calories", "cal", "energy", "kcal", "fat", "sugar", "carb", "carbohydrates"
    ],
    "employee": [
        "employee", "staff", "worker", "personnel", "headcount", "workforce", "turnover", "attrition"
    ],
}

_GENERIC_MODIFIERS = {
    "rate", "percentage", "pct", "ratio", "score", "value", "level", "index",
    "number", "total", "average", "avg", "mean", "min", "max", "sum", "count"
}

_STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "in", "for", "to", "and", "or", "by", "on", "with",
    "at", "from", "which", "how", "many", "much", "show", "tell", "me", "find", "get", "give"
}

_TOKEN_TO_CONCEPTS: Dict[str, List[str]] = {}
for concept, synonyms in _SYNONYM_GROUPS.items():
    for syn in synonyms:
        _TOKEN_TO_CONCEPTS.setdefault(syn.lower(), []).append(concept)
        for part in re.split(r'[^a-z0-9]+', syn.lower()):
            if part and part not in _GENERIC_MODIFIERS:
                _TOKEN_TO_CONCEPTS.setdefault(part, []).append(concept)

_MONTHS = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12
}

def _build_quarters(start_month: int = 1) -> Dict[str, List[int]]:
    start = max(1, min(12, int(start_month or 1)))
    all_months = [(start - 1 + i) % 12 + 1 for i in range(12)]
    q1 = all_months[0:3]
    q2 = all_months[3:6]
    q3 = all_months[6:9]
    q4 = all_months[9:12]
    return {
        "q1": q1, "quarter 1": q1, "first quarter": q1,
        "q2": q2, "quarter 2": q2, "second quarter": q2,
        "q3": q3, "quarter 3": q3, "third quarter": q3,
        "q4": q4, "quarter 4": q4, "fourth quarter": q4,
    }

_QUARTERS = _build_quarters(getattr(settings, "FISCAL_YEAR_START_MONTH", 1))


def _tokenize(text: str) -> List[str]:
    return [w for w in re.findall(r'[a-z0-9]+', text.lower()) if len(w) > 0]


def _column_score(col: str, query_tokens: List[str], query_str: str) -> float:
    col_clean = re.sub(r'[^a-zA-Z0-9]+', ' ', col).lower().strip()
    col_tokens = col_clean.split()
    if not col_tokens:
        return 0.0

    meaningful_q_tokens = [t for t in query_tokens if t not in _STOPWORDS]
    primary_q_tokens = [t for t in meaningful_q_tokens if t not in _GENERIC_MODIFIERS]
    col_primary_tokens = [t for t in col_tokens if t not in _GENERIC_MODIFIERS]

    if col_clean in query_str:
        return 5.0 + len(col_tokens)

    # Require at least one primary concept/token match if query has primary subjects
    if primary_q_tokens:
        has_primary_match = False
        q_prim_concepts = set()
        for t in primary_q_tokens:
            for c in _TOKEN_TO_CONCEPTS.get(t, []):
                q_prim_concepts.add(c)

        col_concepts = set()
        for t in col_tokens:
            for c in _TOKEN_TO_CONCEPTS.get(t, []):
                col_concepts.add(c)

        if set(primary_q_tokens) & set(col_tokens):
            has_primary_match = True
        elif q_prim_concepts & col_concepts:
            has_primary_match = True
        else:
            for pt in primary_q_tokens:
                if len(pt) >= 4 and any(pt in ct or ct in pt for ct in col_primary_tokens):
                    has_primary_match = True
                    break

        if not has_primary_match:
            return 0.0

    score = 0.0
    q_set = set(meaningful_q_tokens)
    col_set = set(col_tokens)
    overlap = q_set & col_set
    score += len(overlap) * 2.0

    q_concepts = set()
    for t in q_set:
        for c in _TOKEN_TO_CONCEPTS.get(t, []):
            q_concepts.add(c)
    col_concepts = set()
    for t in col_set:
        for c in _TOKEN_TO_CONCEPTS.get(t, []):
            col_concepts.add(c)
    concept_overlap = q_concepts & col_concepts
    score += len(concept_overlap) * 1.5

    return score


def _resolve_column(query_tokens: List[str], query_str: str, candidate_cols: List[str], threshold: float = 1.0) -> Optional[str]:
    if not candidate_cols:
        return None
    scored = [(col, _column_score(col, query_tokens, query_str)) for col in candidate_cols]
    scored.sort(key=lambda x: x[1], reverse=True)
    if scored and scored[0][1] >= threshold:
        return scored[0][0]
    return None


def _detect_date_column(df: pd.DataFrame, cols_meta: List[Dict[str, Any]]) -> Optional[str]:
    for c in cols_meta:
        if c.get("physical_type") == "datetime" or c.get("semantic_role") in ("datetime", "temporal"):
            if c.get("name") in df.columns:
                return c.get("name")

    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            return col

    date_keywords = ["order_date", "transaction_date", "sale_date", "invoice_date", "date", "created_at", "timestamp", "time"]
    for kw in date_keywords:
        for col in df.columns:
            if kw == col.lower() or kw in col.lower():
                try:
                    sample = pd.to_datetime(df[col].dropna().head(10), errors='coerce')
                    if sample.notna().sum() > 0:
                        return col
                # amazonq-ignore-next-line
                except Exception:
                    pass

    return None


def _find_categorical_value_filter(df: pd.DataFrame, cat_cols: List[str], query_tokens: List[str], query_str: str) -> Optional[Tuple[str, str, pd.DataFrame]]:
    q_lower = query_str.lower()
    for col in cat_cols:
        unique_vals = [v for v in df[col].dropna().unique() if isinstance(v, str) and len(v) >= 3]
        for val in unique_vals[:50]:
            val_clean = val.lower().strip()
            if re.search(r'\b' + re.escape(val_clean) + r'\b', q_lower):
                filtered_df = df[df[col].astype(str).str.lower() == val_clean]
                if len(filtered_df) > 0:
                    return col, val, filtered_df
    return None


def _find_volume_or_metric_column(df: pd.DataFrame, num_cols: List[str], query_tokens: List[str]) -> Optional[str]:
    priority_keywords = [
        ["sold", "units_sold", "sales_count"],
        ["quantity", "qty", "volume", "units"],
        ["sales_revenue", "sales", "revenue", "turnover"],
        ["ratings", "number_of_ratings", "reviews", "number_of_reviews"],
        ["count", "orders", "transactions"]
    ]
    for kw_group in priority_keywords:
        for kw in kw_group:
            for col in num_cols:
                col_clean = col.lower().replace(" ", "_")
                if col_clean == kw or kw in col_clean.split("_"):
                    return col

    for col in num_cols:
        col_lower = col.lower()
        if "rating" in col_lower or "sale" in col_lower:
            return col
    return num_cols[0] if num_cols else None


def compute_analytical_answer(
    df: pd.DataFrame,
    user_question: str,
    cols_meta: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Executes authoritative Python/Pandas calculation on the real dataset.
    Never invents numbers. Formats proof-backed response with source columns,
    calculation method, record count, and validation status.
    """
    query_str = user_question.lower().strip()
    query_tokens = _tokenize(query_str)
    total_records = len(df)
    all_cols = list(df.columns)

    num_cols = [c for c in all_cols if pd.api.types.is_numeric_dtype(df[c]) and c.lower() != 'index']
    cat_cols = [c for c in all_cols if not pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_datetime64_any_dtype(df[c])]
    date_col = _detect_date_column(df, cols_meta)

    # 1. Date filter detection
    matched_month = None
    matched_month_name = None
    for m_name, m_num in _MONTHS.items():
        if re.search(r'\b' + re.escape(m_name) + r'\b', query_str):
            matched_month = m_num
            matched_month_name = m_name.capitalize()
            break

    matched_quarter = None
    matched_quarter_name = None
    for q_name, q_months in _QUARTERS.items():
        if q_name in query_str:
            matched_quarter = q_months
            matched_quarter_name = q_name.upper()
            break

    matched_year = None
    year_match = re.search(r'\b(19\d{2}|20\d{2})\b', query_str)
    if year_match:
        matched_year = int(year_match.group(1))

    df_eval = df
    filter_label_parts = []
    if date_col and (matched_month or matched_quarter or matched_year):
        s_date = pd.to_datetime(df[date_col], errors='coerce')
        mask = pd.Series(True, index=df.index)
        if matched_month:
            mask &= (s_date.dt.month == matched_month)
            filter_label_parts.append(matched_month_name)
        elif matched_quarter:
            mask &= (s_date.dt.month.isin(matched_quarter))
            filter_label_parts.append(matched_quarter_name)
        if matched_year:
            mask &= (s_date.dt.year == matched_year)
            filter_label_parts.append(str(matched_year))

        filtered_subset = df[mask]
        if len(filtered_subset) > 0:
            df_eval = filtered_subset

    # 2. Check for value-level categorical filter
    val_filter = _find_categorical_value_filter(df_eval, cat_cols, query_tokens, query_str)
    if val_filter:
        f_col, f_val, f_df = val_filter
        df_eval = f_df
        filter_label_parts.append(f"{f_col}='{f_val}'")

    filter_desc = " (" + ", ".join(filter_label_parts) + ")" if filter_label_parts else ""
    eval_count = len(df_eval)

    # 3. Identify intent
    is_avg = any(k in query_tokens for k in ["average", "mean", "avg"])
    _ranking_tokens = {"which", "who", "top", "most", "highest", "lowest", "best", "worst", "rank", "compare", "breakdown"}
    is_sum = any(k in query_tokens for k in ["total", "sum", "overall", "aggregate"]) or (
        any(k in query_tokens for k in ["revenue", "sales"]) and not is_avg
        and not any(k in query_tokens for k in _ranking_tokens)
        and not any(k in query_tokens for k in ["by", "per", "each", "group"])
    )
    is_median = any(k in query_tokens for k in ["median", "midpoint", "p50"])
    is_min = any(k in query_tokens for k in ["minimum", "lowest", "least", "bottom", "min", "worst"])
    is_max = any(k in query_tokens for k in ["highest", "maximum", "peak", "max", "top", "most", "best"])
    is_count = ("how many" in query_str) or any(k in query_tokens for k in ["count", "number", "quantity", "rows", "records"])
    is_compare = any(k in query_tokens for k in ["compare", "versus", "vs", "difference", "comparison"])

    # 4. Resolve columns
    matched_num = _resolve_column(query_tokens, query_str, num_cols)
    matched_cat = _resolve_column(query_tokens, query_str, cat_cols)

    # CASE A: Date-filtered or value-filtered aggregation
    if filter_label_parts:
        target_metric = matched_num or next((c for c in num_cols if any(k in c.lower() for k in ["revenue", "sales", "amount", "price"])), num_cols[0] if num_cols else None)
        if target_metric:
            s_metric = pd.to_numeric(df_eval[target_metric], errors='coerce').dropna()
            val = float(s_metric.sum() if not is_avg else s_metric.mean())
            calc_name = "MEAN" if is_avg else "SUM"
            source_cols = [date_col, target_metric] if (date_col and any(p in filter_label_parts for p in [matched_month_name, matched_quarter_name, str(matched_year)] if p)) else [target_metric]
            calc_str = f"{calc_name}({target_metric}) WHERE {' AND '.join(filter_label_parts)}"
            ans_text = (
                f"The {calc_name.lower()} {target_metric}{filter_desc} is {val:,.2f}.\n\n"
                f"• Actual Result: {val:,.2f}\n"
                f"• Source Column(s): {', '.join(source_cols)}\n"
                f"• Calculation: {calc_str}\n"
                f"• Record Count: {eval_count:,} records (out of {total_records:,} total)\n"
                f"• Validation Status: PANDAS_VERIFIED"
            )
            return {
                "query": user_question,
                "answer": ans_text,
                "result": round(val, 2),
                "value": round(val, 2),
                "metric": target_metric,
                "source_columns": source_cols,
                "calculation": calc_str,
                "record_count": eval_count,
                "validation_status": "PANDAS_VERIFIED",
                "chart_type": "kpi"
            }

    # CASE B: Grouping and Ranking ("Which phone model sold the most?")
    if (is_max or is_min or "which" in query_tokens) and matched_cat:
        sort_metric = matched_num or _find_volume_or_metric_column(df_eval, num_cols, query_tokens)
        ascending = is_min

        if sort_metric:
            grouped = df_eval.groupby(matched_cat)[sort_metric].sum().sort_values(ascending=ascending)
            calc_str = f"{'MIN' if is_min else 'MAX'}(SUM({sort_metric})) GROUP BY {matched_cat}"
            source_cols = [matched_cat, sort_metric]
        else:
            grouped = df_eval[matched_cat].value_counts(ascending=ascending)
            calc_str = f"COUNT(*) GROUP BY {matched_cat} ORDER BY count {'ASC' if is_min else 'DESC'} LIMIT 1"
            source_cols = [matched_cat]

        if not grouped.empty:
            lead_entity = str(grouped.index[0])
            lead_val = float(grouped.iloc[0])
            top_items = [{"category": str(k), "value": round(float(v), 2)} for k, v in grouped.head(5).items()]
            rank_word = "lowest" if is_min else "highest-selling / top"
            ans_text = (
                f"The {rank_word} {matched_cat} is '{lead_entity}' with {lead_val:,.2f} ({calc_str}).\n\n"
                f"• Actual Result: {lead_entity} ({lead_val:,.2f})\n"
                f"• Source Column(s): {', '.join(source_cols)}\n"
                f"• Calculation: {calc_str}\n"
                f"• Record Count: {eval_count:,} records\n"
                f"• Validation Status: PANDAS_VERIFIED"
            )
            return {
                "query": user_question,
                "answer": ans_text,
                "result": lead_entity,
                "value": round(lead_val, 2),
                "metric": matched_cat,
                "items": top_items,
                "source_columns": source_cols,
                "calculation": calc_str,
                "record_count": eval_count,
                "validation_status": "PANDAS_VERIFIED",
                "chart_type": "bar",
                "x_axis": matched_cat,
                "y_axis": sort_metric or "count"
            }

    # CASE C: Aggregations on Numeric Column ("What is the average revenue?")
    if matched_num:
        s = pd.to_numeric(df_eval[matched_num], errors='coerce').dropna()
        if is_avg:
            val = float(s.mean())
            calc_str = f"MEAN({matched_num})"
            desc = f"The average {matched_num} across {len(s):,} verified records is {val:,.2f}."
        elif is_median:
            val = float(s.median())
            calc_str = f"MEDIAN({matched_num})"
            desc = f"The median {matched_num} across {len(s):,} verified records is {val:,.2f}."
        elif is_min:
            val = float(s.min())
            calc_str = f"MIN({matched_num})"
            desc = f"The minimum {matched_num} across {len(s):,} verified records is {val:,.2f}."
        elif is_max:
            val = float(s.max())
            calc_str = f"MAX({matched_num})"
            desc = f"The maximum {matched_num} across {len(s):,} verified records is {val:,.2f}."
        elif is_sum or "total" in query_tokens:
            val = float(s.sum())
            calc_str = f"SUM({matched_num})"
            desc = f"The total {matched_num} across {len(s):,} verified records is {val:,.2f}."
        else:
            val = float(s.mean())
            calc_str = f"DISTRIBUTION({matched_num})"
            desc = (
                f"Statistics for '{matched_num}' ({len(s):,} records): "
                f"Mean={float(s.mean()):,.2f}, Median={float(s.median()):,.2f}, "
                f"Min={float(s.min()):,.2f}, Max={float(s.max()):,.2f}, Std={float(s.std()):,.2f}."
            )

        ans_text = (
            f"{desc}\n\n"
            f"• Actual Result: {val:,.2f}\n"
            f"• Source Column(s): {matched_num}\n"
            f"• Calculation: {calc_str}\n"
            f"• Record Count: {len(s):,} records\n"
            f"• Validation Status: PANDAS_VERIFIED"
        )
        return {
            "query": user_question,
            "answer": ans_text,
            "result": round(val, 2),
            "value": round(val, 2),
            "metric": matched_num,
            "source_columns": [matched_num],
            "calculation": calc_str,
            "record_count": len(s),
            "validation_status": "PANDAS_VERIFIED",
            "chart_type": "kpi"
        }

    # CASE D: Categorical Frequency / Breakdown
    if matched_cat and (is_count or "breakdown" in query_tokens or "unique" in query_tokens):
        counts = df_eval[matched_cat].value_counts().head(5)
        top_items = [{"category": str(k), "value": int(v)} for k, v in counts.items()]
        top_str = ", ".join([f"{i['category']} ({i['value']:,})" for i in top_items[:3]])
        nunique = df_eval[matched_cat].nunique()
        calc_str = f"COUNT_DISTINCT({matched_cat}) & VALUE_COUNTS({matched_cat})"
        ans_text = (
            f"Column '{matched_cat}' contains {nunique:,} unique values across {eval_count:,} records. Top: {top_str}.\n\n"
            f"• Actual Result: {nunique:,} unique values (Top: {top_items[0]['category']})\n"
            f"• Source Column(s): {matched_cat}\n"
            f"• Calculation: {calc_str}\n"
            f"• Record Count: {eval_count:,} records\n"
            f"• Validation Status: PANDAS_VERIFIED"
        )
        return {
            "query": user_question,
            "answer": ans_text,
            "result": nunique,
            "value": nunique,
            "metric": matched_cat,
            "items": top_items,
            "source_columns": [matched_cat],
            "calculation": calc_str,
            "record_count": eval_count,
            "validation_status": "PANDAS_VERIFIED",
            "chart_type": "bar"
        }

    # CASE E: Row count / Dataset Overview query
    if is_count or "how many rows" in query_str or "how many records" in query_str or "overview" in query_str:
        calc_str = "COUNT(*)"
        ans_text = (
            f"The dataset contains {total_records:,} verified records and {len(all_cols)} attributes.\n\n"
            f"• Actual Result: {total_records:,} records\n"
            f"• Source Column(s): ALL ({len(all_cols)} attributes)\n"
            f"• Calculation: {calc_str}\n"
            f"• Record Count: {total_records:,} records\n"
            f"• Validation Status: PANDAS_VERIFIED"
        )
        return {
            "query": user_question,
            "answer": ans_text,
            "result": total_records,
            "value": total_records,
            "source_columns": all_cols[:5],
            "calculation": calc_str,
            "record_count": total_records,
            "validation_status": "PANDAS_VERIFIED",
            "chart_type": "kpi"
        }

    # CASE F: Missing / Unmatched Column
    available_cols_str = ", ".join(all_cols[:10]) + (f" (+{len(all_cols)-10} more)" if len(all_cols) > 10 else "")
    missing_explanation = (
        f"Unable to calculate answer: The requested attribute was not found after inspecting all {len(all_cols)} dataset columns. "
        f"Available attributes are: {available_cols_str}. "
        f"Please rephrase your query using one of the available columns or metrics."
    )
    ans_text = (
        f"{missing_explanation}\n\n"
        f"• Actual Result: Attribute Not Found\n"
        f"• Source Column(s): None (Inspected {len(all_cols)} columns)\n"
        f"• Calculation: SCHEMA_INSPECTION\n"
        f"• Record Count: {total_records:,} records inspected\n"
        f"• Validation Status: MISSING_COLUMNS"
    )
    return {
        "query": user_question,
        "answer": ans_text,
        "result": None,
        "source_columns": [],
        "available_columns": all_cols,
        "calculation": "SCHEMA_INSPECTION",
        "record_count": total_records,
        "validation_status": "MISSING_COLUMNS",
        "chart_type": "info"
    }


class NaturalLanguageQuery(BaseModel):
    query: str

    @field_validator('query')
    @classmethod
    def sanitize_query(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('Query cannot be empty.')
        if len(v) > 500:
            raise ValueError('Query must be 500 characters or fewer.')
        sanitized = _SAFE_QUERY_RE.sub('', v)
        return sanitized.strip() or v[:500]


@router.get("/{run_id}")
async def get_intelligence_payload(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")
    result = run.get("result")
    if not result:
        raise HTTPException(status_code=400, detail="Intelligence payload is not ready yet.")
    return result


@router.post("/{run_id}/qa")
async def answer_natural_language_query(
    run_id: str,
    payload: NaturalLanguageQuery,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    dataset_id = run.get("dataset_id")
    dataset = await DatasetRepository.get_by_id(dataset_id)
    cleaned_path = dataset.get("cleaned_path", "") if dataset else ""
    if not dataset or not os.path.exists(cleaned_path):
        raise HTTPException(status_code=400, detail="Underlying dataset not available.")

    df = _get_cached_df(cleaned_path)
    if df is None:
        try:
            df = pd.read_parquet(cleaned_path)
        except Exception as e:
            logger.error(f"Failed to read Parquet for QA run {run_id}: {e}")
            raise HTTPException(status_code=500, detail="Dataset file could not be read.")
        _cache_df(cleaned_path, df)
    user_question = payload.query
    cols_meta = dataset.get("columns", [])

    # ── Authoritative Python/Pandas calculation ──────────────────────────────
    python_answer = compute_analytical_answer(df, user_question, cols_meta)

    # ── Build dataset stats context for Groq ─────────────────────────────────
    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    dataset_stats = {
        "rows": len(df),
        "columns": len(df.columns),
        "numeric_columns": num_cols[:15],
        "categorical_columns": cat_cols[:15],
        "column_stats": {}
    }
    for col_meta in cols_meta[:20]:
        col_name = col_meta.get("name")
        if not col_name:
            continue
        stats = col_meta.get("statistics") or {}
        dataset_stats["column_stats"][col_name] = {
            "type": col_meta.get("physical_type"),
            "null_pct": col_meta.get("null_percentage"),
            "unique": col_meta.get("unique_count"),
            **{k: stats[k] for k in ["mean", "std", "min", "max", "median"] if k in stats}
        }

    # ── Gather ML & analyst results from the run ──────────────────────────────
    run_result = run.get("result") or {}
    ml_result_raw = run_result.get("data_science") or {}
    analyst_result_raw = run_result.get("data_analyst") or {}

    ml_result_for_groq = {
        "problem_type": ml_result_raw.get("problem_type", "None"),
        "best_model_name": ml_result_raw.get("best_model_name"),
        "evaluation_metrics": ml_result_raw.get("evaluation_metrics", {}),
        "feature_importances": ml_result_raw.get("feature_importances", [])[:8],
        "prescriptive_actions": [
            {"title": a.get("title"), "expected_delta_pct": a.get("expected_delta_pct")}
            for a in (ml_result_raw.get("prescriptive_actions") or [])[:5]
        ]
    }
    analyst_result_for_groq = {
        "kpi_cards": analyst_result_raw.get("kpi_cards", [])[:8],
        "diagnostic_drivers": analyst_result_raw.get("diagnostic_drivers", [])[:5],
        "correlations": analyst_result_raw.get("correlations", [])[:5],
    }

    # ── Call Groq with full context ───────────────────────────────────────────
    conversation_history = await get_qa_history(run_id)

    groq_answer = GroqReasoningService.answer_dataset_qa(
        run_id=run_id,
        user_question=user_question,
        dataset_name=dataset.get("filename", "Dataset"),
        dataset_stats=dataset_stats,
        ml_result=ml_result_for_groq,
        analyst_result=analyst_result_for_groq,
        python_answer=python_answer,
        conversation_history=conversation_history
    )

    # ── Update conversation history ───────────────────────────────────────────
    await save_qa_history(run_id, user_question, groq_answer)

    # ── Build verified response ───────────────────────────────────────────────
    evidence_block = (
        f"\n\n• Source Column(s): {', '.join(python_answer.get('source_columns', [])) or 'None'}\n"
        f"• Calculation: {python_answer.get('calculation')}\n"
        f"• Records Analyzed: {python_answer.get('record_count', len(df)):,}\n"
        f"• Validation Status: {python_answer.get('validation_status', 'PANDAS_VERIFIED')}"
    )
    final_answer = groq_answer
    if "Validation Status:" not in final_answer and "PANDAS_VERIFIED" not in final_answer:
        final_answer = f"{groq_answer.strip()}{evidence_block}"

    response = {
        "query": user_question,
        "answer": final_answer,
        "result": python_answer.get("result"),
        "value": python_answer.get("value"),
        "metric": python_answer.get("metric"),
        "source_columns": python_answer.get("source_columns", []),
        "calculation": python_answer.get("calculation", "N/A"),
        "record_count": python_answer.get("record_count", len(df)),
        "validation_status": python_answer.get("validation_status", "PANDAS_VERIFIED"),
        "chart_type": python_answer.get("chart_type", "kpi"),
    }
    for key in ["items", "x_axis", "y_axis"]:
        if key in python_answer:
            response[key] = python_answer[key]

    return response
