"""Real archive files (HR5 TZ §4.2): monthly xlsx and yearly ZIP built on demand from stored data."""

from __future__ import annotations

import zipfile
from io import BytesIO

from . import payroll_calc as calc
from .models import PayrollPeriod, PayrollRow
from .payroll import MONTH_NAMES_UZ, live_years
from .payroll_excel import build_full_workbook


def first_month() -> tuple[int, int] | None:
    """First month with real payroll data (earliest saved input / approved month); None when there is none."""
    candidates = []
    row = PayrollRow.objects.order_by('year', 'month').values_list('year', 'month').first()
    if row:
        candidates.append(tuple(row))
    period = PayrollPeriod.objects.filter(approved=True).order_by('year', 'month').values_list('year', 'month').first()
    if period:
        candidates.append(tuple(period))
    return min(candidates) if candidates else None

def archive_months(year: int) -> list[tuple[int, int]]:
    """Months of ``year`` that exist in the archive (from the company's first data month)."""
    first = first_month()
    if first is None or year >= min(live_years()) or year < first[0]:
        return []
    start = first[1] if year == first[0] else 1
    return [(year, m) for m in range(start, 13)]


def archive_listing() -> list[tuple[int, dict]]:
    first = first_month()
    if first is None:
        return []
    out = []
    for year in range(min(live_years()) - 1, first[0] - 1, -1):
        months = archive_months(year)
        if not months:
            continue
        out.append(
            (
                year,
                {
                    'zip': f'FinAccount_{year}.zip',
                    'months': [(m, MONTH_NAMES_UZ[m], f'FinAccount_{year}_{MONTH_NAMES_UZ[m]}.xlsx') for _, m in months],
                },
            )
        )
    return out


def _series(year: int, month: int):
    return calc.compute_series(year, month)


def _prepared(series, year: int, month: int):
    results = series.get((year, month), {})
    ordered = sorted(results.values(), key=lambda r: ((r['info']['tabel_number'] or 10**9), r['snap'].full_name))
    return ordered, calc.load_manual(year, month)


def build_month_xlsx(year: int, month: int) -> bytes:
    series = _series(year, month)
    return build_full_workbook(year, month, with_data=True, prepared=_prepared(series, year, month))


def build_year_zip(year: int) -> bytes | None:
    months = archive_months(year)
    if not months:
        return None
    series = _series(year, months[-1][1])
    buf = BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for y, m in months:
            content = build_full_workbook(y, m, with_data=True, prepared=_prepared(series, y, m))
            zf.writestr(f'FinAccount_{y}_{MONTH_NAMES_UZ[m]}.xlsx', content)
    return buf.getvalue()
