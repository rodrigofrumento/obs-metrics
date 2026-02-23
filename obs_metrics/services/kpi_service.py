from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional, Iterable, Any

from obs_metrics.db.connection import connect


@dataclass(frozen=True)
class KPI:
    key: str
    title: str
    value: float | int | str
    unit: str
    delta: float | None = None           # variação vs período anterior
    delta_unit: str = ""                 # ex: "days", "pp", "%"
    direction_good: str = "down"         # "down" melhor (ex: lead time), "up" melhor (ex: throughput)
    note: str = ""                       # contexto curto para leitura executiva


def _parse_iso(s: str) -> datetime:
    # Aceita "Z" ou "+00:00"
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return datetime.fromisoformat(s)


def _percentile(values: list[float], p: float) -> Optional[float]:
    """
    Percentil linear simples (0..100). Ex: p=85.
    """
    if not values:
        return None
    xs = sorted(values)
    if len(xs) == 1:
        return float(xs[0])

    k = (len(xs) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    if f == c:
        return float(xs[f])
    d0 = xs[f] * (c - k)
    d1 = xs[c] * (k - f)
    return float(d0 + d1)


def _safe_div(a: float, b: float) -> Optional[float]:
    if b == 0:
        return None
    return a / b


def _load_issue_metrics(
    start_iso: str,
    end_iso: str,
    project_keys: Optional[list[str]] = None,
) -> list[dict[str, Any]]:
    """
    Busca linhas de issue_metrics para um período.
    Filtra por project_keys via join com jira_issues (opcional).
    """
    conn = connect()
    params: list[Any] = [start_iso, end_iso]

    project_filter_sql = ""
    if project_keys:
        placeholders = ",".join(["?"] * len(project_keys))
        project_filter_sql = f" AND ji.project_key IN ({placeholders}) "
        params.extend(project_keys)

    rows = conn.execute(
        f"""
        SELECT
          im.issue_key,
          im.lead_time_days,
          im.discovery_time_days,
          im.dev_time_days,
          im.qa_wait_time_days,
          im.qa_exec_time_days,
          im.homolog_time_days,
          im.rtd_wait_time_days,
          im.rework_count,
          im.blocked_time_days,
          im.calculated_at
        FROM issue_metrics im
        LEFT JOIN jira_issues ji ON ji.issue_key = im.issue_key
        WHERE im.calculated_at >= ?
          AND im.calculated_at < ?
          {project_filter_sql}
        """,
        params,
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _period_bounds(days: int = 14) -> tuple[str, str]:
    """
    Define janela padrão (últimos N dias) usando UTC.
    """
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    return start.isoformat(), end.isoformat()


def generate_kpis(
    period_days: int = 14,
    project_keys: Optional[list[str]] = None,
) -> list[KPI]:
    """
    Gera KPIs executivos do período e compara com período anterior.
    Retorna lista pronta para o dashboard.
    """
    cur_start, cur_end = _period_bounds(period_days)
    prev_start_dt = _parse_iso(cur_start) - timedelta(days=period_days)
    prev_end_dt = _parse_iso(cur_end) - timedelta(days=period_days)
    prev_start, prev_end = prev_start_dt.isoformat(), prev_end_dt.isoformat()

    cur = _load_issue_metrics(cur_start, cur_end, project_keys)
    prev = _load_issue_metrics(prev_start, prev_end, project_keys)

    def col(rows: list[dict], name: str) -> list[float]:
        out: list[float] = []
        for r in rows:
            v = r.get(name)
            if v is None:
                continue
            try:
                out.append(float(v))
            except Exception:
                continue
        return out

    # Valores atuais
    lead = col(cur, "lead_time_days")
    qa_wait = col(cur, "qa_wait_time_days")
    qa_exec = col(cur, "qa_exec_time_days")
    rework = col(cur, "rework_count")
    blocked = col(cur, "blocked_time_days")

    # Valores anteriores
    lead_prev = col(prev, "lead_time_days")
    qa_wait_prev = col(prev, "qa_wait_time_days")
    qa_exec_prev = col(prev, "qa_exec_time_days")
    rework_prev = col(prev, "rework_count")
    blocked_prev = col(prev, "blocked_time_days")

    # KPIs foco Tech PO (previsibilidade e variabilidade)
    lead_p85 = _percentile(lead, 85)
    lead_p85_prev = _percentile(lead_prev, 85)

    qa_wait_p85 = _percentile(qa_wait, 85)
    qa_wait_p85_prev = _percentile(qa_wait_prev, 85)

    qa_exec_p85 = _percentile(qa_exec, 85)
    qa_exec_p85_prev = _percentile(qa_exec_prev, 85)

    blocked_p85 = _percentile(blocked, 85)
    blocked_p85_prev = _percentile(blocked_prev, 85)

    # Rework rate (% issues com rework > 0)
    def rework_rate(rows: list[dict]) -> Optional[float]:
        if not rows:
            return None
        total = 0
        with_rework = 0
        for r in rows:
            total += 1
            try:
                if int(r.get("rework_count") or 0) > 0:
                    with_rework += 1
            except Exception:
                pass
        return (_safe_div(with_rework * 100.0, total))

    rr = rework_rate(cur)
    rr_prev = rework_rate(prev)

    # Throughput (quantidade de issues com lead_time calculado no período)
    throughput = len([1 for r in cur if r.get("lead_time_days") is not None])
    throughput_prev = len([1 for r in prev if r.get("lead_time_days") is not None])

    kpis: list[KPI] = []

    if lead_p85 is not None:
        kpis.append(
            KPI(
                key="lead_p85",
                title="Lead Time (P85)",
                value=round(lead_p85, 2),
                unit="days",
                delta=(round(lead_p85 - lead_p85_prev, 2) if lead_p85_prev is not None else None),
                delta_unit="days",
                direction_good="down",
                note="Prazo que cumprimos em 85% dos casos (previsibilidade).",
            )
        )

    if qa_wait_p85 is not None:
        kpis.append(
            KPI(
                key="qa_wait_p85",
                title="QA Queue (P85)",
                value=round(qa_wait_p85, 2),
                unit="days",
                delta=(round(qa_wait_p85 - qa_wait_p85_prev, 2) if qa_wait_p85_prev is not None else None),
                delta_unit="days",
                direction_good="down",
                note="Tempo parado antes do QA começar (fila).",
            )
        )

    if qa_exec_p85 is not None:
        kpis.append(
            KPI(
                key="qa_exec_p85",
                title="QA Execution (P85)",
                value=round(qa_exec_p85, 2),
                unit="days",
                delta=(round(qa_exec_p85 - qa_exec_p85_prev, 2) if qa_exec_p85_prev is not None else None),
                delta_unit="days",
                direction_good="down",
                note="Tempo efetivo de execução de testes (não fila).",
            )
        )

    if blocked_p85 is not None:
        kpis.append(
            KPI(
                key="blocked_p85",
                title="Blocked Time (P85)",
                value=round(blocked_p85, 2),
                unit="days",
                delta=(round(blocked_p85 - blocked_p85_prev, 2) if blocked_p85_prev is not None else None),
                delta_unit="days",
                direction_good="down",
                note="Tempo bloqueado que pressiona variabilidade.",
            )
        )

    if rr is not None:
        kpis.append(
            KPI(
                key="rework_rate",
                title="Rework Rate",
                value=round(rr, 2),
                unit="%",
                delta=(round(rr - rr_prev, 2) if rr_prev is not None else None),
                delta_unit="pp",
                direction_good="down",
                note="Percentual de itens que voltam de QA para Dev.",
            )
        )

    kpis.append(
        KPI(
            key="throughput",
            title="Throughput",
            value=int(throughput),
            unit="issues",
            delta=(float(throughput - throughput_prev) if throughput_prev is not None else None),
            delta_unit="issues",
            direction_good="up",
            note="Quantidade de itens processados no período (indicador de capacidade).",
        )
    )

    return kpis