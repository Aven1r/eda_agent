import base64
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from matplotlib import pyplot as plt

from src.schemas.states import ColumnType
from src.services.llm import llm
from src.utils.logging import logger

plt.switch_backend("Agg")


@dataclass
class ColumnInfo:
    name: str
    inferred_type: ColumnType
    sample_values: List[str]


def infer_column_type(series: pd.Series) -> ColumnType:
    if pd.api.types.is_numeric_dtype(series):
        return ColumnType.NUMBER
    if pd.api.types.is_datetime64_any_dtype(series):
        return ColumnType.DATE
    unique_ratio = series.nunique(dropna=True) / max(len(series), 1)
    if unique_ratio <= 0.2:
        return ColumnType.CATEGORY
    return ColumnType.TEXT


def describe_dataframe(df: pd.DataFrame, sample_size: int = 5) -> List[ColumnInfo]:
    columns: List[ColumnInfo] = []
    for column in df.columns:
        series = df[column]
        inferred = infer_column_type(series)
        sample_values = series.dropna().astype(str).unique().tolist()[:sample_size]
        columns.append(
            ColumnInfo(
                name=column,
                inferred_type=inferred,
                sample_values=sample_values,
            )
        )
    return columns


def generate_column_descriptions(
    columns: List[ColumnInfo], context: Optional[str]
) -> Dict[str, str]:
    payload = [
        {
            "name": column.name,
            "type": column.inferred_type.value,
            "sample_values": column.sample_values,
        }
        for column in columns
    ]
    prompt = (
        "You are a data analyst. Provide concise column descriptions.\n"
        'Return JSON only in the format: {"columns": [{"name": "...", "description": "..."}]}\n'
        f"Dataset context (may be empty): {context or ''}\n"
        f"Columns: {json.dumps(payload, ensure_ascii=False)}"
    )
    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
        data = json.loads(content)
        data = _parse_llm_json(content)
        return {item["name"]: item["description"] for item in data.get("columns", [])}
    except Exception as exc:
        logger.warning(f"Failed to generate column descriptions via LLM: {exc}")
        return {}


def summarize_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
    summary: Dict[str, Any] = {}
    for column in df.columns:
        series = df[column]
        if pd.api.types.is_numeric_dtype(series):
            summary[column] = {
                "type": "number",
                "count": int(series.count()),
                "mean": float(series.mean()) if series.count() else None,
                "min": float(series.min()) if series.count() else None,
                "max": float(series.max()) if series.count() else None,
            }
        else:
            value_counts = series.dropna().astype(str).value_counts().head(5).to_dict()
            summary[column] = {"type": "category", "top_values": value_counts}
    return summary


def request_query_analysis(
    question: str, columns: List[ColumnInfo], summary: Dict[str, Any]
) -> Dict[str, Any]:
    column_payload = [
        {
            "name": column.name,
            "type": column.inferred_type.value,
            "sample_values": column.sample_values,
        }
        for column in columns
    ]
    prompt = (
        "You are a strict data assistant. Only answer questions that can be answered from the dataset.\\n"
        "If the question is not about the dataset, respond with status 'decline' and a reason.\\n"
        "Return JSON only with keys: status, answer, plot_type, plot_columns, code, decline_reason.\\n"
        "plot_type must be one of: histogram, bar, scatter, line, none.\\n"
        f"Question: {question}\\n"
        f"Columns: {json.dumps(column_payload, ensure_ascii=False)}\\n"
        f"Summary: {json.dumps(summary, ensure_ascii=False)}"
    )
    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
        data = _parse_llm_json(content)
        return {
            "status": data.get("status", "decline"),
            "answer": data.get("answer"),
            "plot_type": data.get("plot_type", "none"),
            "plot_columns": data.get("plot_columns", []),
            "code": data.get("code"),
            "decline_reason": data.get("decline_reason"),
        }
    except Exception as exc:
        logger.warning(f"LLM query analysis failed: {exc}")
        return {
            "status": "decline",
            "decline_reason": "Unable to analyze the question at the moment.",
        }


def create_plot(
    df: pd.DataFrame,
    plot_type: str,
    plot_columns: List[str],
    output_dir: Path,
) -> Tuple[Optional[str], Optional[str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    if plot_type == "none":
        return None, None

    fig, ax = plt.subplots()
    try:
        if plot_type == "histogram" and plot_columns:
            col = plot_columns[0]
            if col not in df.columns:
                return None, None
            df[col].dropna().plot(kind="hist", ax=ax, title=f"Distribution of {col}")
        elif plot_type == "bar" and plot_columns:
            col = plot_columns[0]
            if col not in df.columns:
                return None, None
            df[col].astype(str).value_counts().head(10).plot(
                kind="bar", ax=ax, title=f"Top values for {col}"
            )
        elif plot_type == "scatter" and len(plot_columns) >= 2:
            x_col, y_col = plot_columns[:2]
            if x_col not in df.columns or y_col not in df.columns:
                return None, None
            ax.scatter(df[x_col], df[y_col])
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f"{y_col} vs {x_col}")
        elif plot_type == "line" and len(plot_columns) >= 2:
            x_col, y_col = plot_columns[:2]
            if x_col not in df.columns or y_col not in df.columns:
                return None, None
            df_sorted = df.sort_values(by=x_col)
            ax.plot(df_sorted[x_col], df_sorted[y_col])
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f"{y_col} over {x_col}")
        else:
            return None, None

        fig.tight_layout()
        filename = f"plot_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}.png"
        path = output_dir / filename
        fig.savefig(path)
        with path.open("rb") as handle:
            encoded = base64.b64encode(handle.read()).decode("utf-8")
        return str(path), encoded
    finally:
        plt.close(fig)


def generate_plot_code(plot_type: str, plot_columns: List[str]) -> str:
    if plot_type == "none":
        return "# No plot generated."
    if plot_type == "histogram" and plot_columns:
        col = plot_columns[0]
        return (
            "import matplotlib.pyplot as plt\\n"
            f"df['{col}'].dropna().plot(kind='hist')\\n"
            "plt.title('Distribution of " + col + "')\\n"
            "plt.show()\\n"
        )
    if plot_type == "bar" and plot_columns:
        col = plot_columns[0]
        return (
            "import matplotlib.pyplot as plt\\n"
            f"df['{col}'].astype(str).value_counts().head(10).plot(kind='bar')\\n"
            "plt.title('Top values for " + col + "')\\n"
            "plt.show()\\n"
        )
    if plot_type == "scatter" and len(plot_columns) >= 2:
        x_col, y_col = plot_columns[:2]
        return (
            "import matplotlib.pyplot as plt\\n"
            f"plt.scatter(df['{x_col}'], df['{y_col}'])\\n"
            f"plt.xlabel('{x_col}')\\n"
            f"plt.ylabel('{y_col}')\\n"
            "plt.show()\\n"
        )
    if plot_type == "line" and len(plot_columns) >= 2:
        x_col, y_col = plot_columns[:2]
        return (
            "import matplotlib.pyplot as plt\\n"
            f"df_sorted = df.sort_values(by='{x_col}')\\n"
            f"plt.plot(df_sorted['{x_col}'], df_sorted['{y_col}'])\\n"
            f"plt.xlabel('{x_col}')\\n"
            f"plt.ylabel('{y_col}')\\n"
            "plt.show()\\n"
        )
    return "# Plot could not be generated with the given inputs."


def _parse_llm_json(content: str) -> Dict[str, Any]:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise
