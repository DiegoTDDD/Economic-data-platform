"""Build manuscript/Economic_Platform_Case_Study.pdf (ReportLab).

Row counts come from the committed Gold snapshot, so the PDF matches what the dashboard shows.
Run: python scripts/build_case_study.py
"""

from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "manuscript" / "Economic_Platform_Case_Study.pdf"
SHOTS = ROOT / "assets"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("Sans", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Oblique", str(FONT_DIR / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("Mono", str(FONT_DIR / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Oblique")

INK = colors.HexColor("#1F2933")
MUTED = colors.HexColor("#5F6B7A")
ACCENT = colors.HexColor("#0B5CAD")
RULE = colors.HexColor("#D5DBE3")
TINT = colors.HexColor("#EEF3F9")

body = ParagraphStyle(
    "body", fontName="Sans", fontSize=9.6, leading=14, textColor=INK, spaceAfter=6
)
small = ParagraphStyle("small", parent=body, fontSize=8.2, leading=11.5, textColor=MUTED)
caption = ParagraphStyle("caption", parent=small, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10)
h1 = ParagraphStyle(
    "h1",
    parent=body,
    fontName="Sans-Bold",
    fontSize=13,
    leading=17,
    spaceBefore=10,
    spaceAfter=6,
    textColor=ACCENT,
    keepWithNext=1,
)
h2 = ParagraphStyle(
    "h2",
    parent=body,
    fontName="Sans-Bold",
    fontSize=10.5,
    leading=14,
    spaceBefore=6,
    spaceAfter=4,
    keepWithNext=1,
)
kicker = ParagraphStyle(
    "kicker", parent=small, fontName="Sans-Bold", textColor=ACCENT, fontSize=8.5
)
title = ParagraphStyle("title", parent=body, fontName="Sans-Bold", fontSize=26, leading=31)
subtitle = ParagraphStyle("subtitle", parent=body, fontSize=12, leading=17, textColor=MUTED)
mono = ParagraphStyle("mono", fontName="Mono", fontSize=7.6, leading=10, textColor=INK)
cell = ParagraphStyle("cell", parent=body, fontSize=8.4, leading=11.2, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName="Sans-Bold")
kpi_n = ParagraphStyle(
    "kpi_n",
    parent=body,
    fontName="Sans-Bold",
    fontSize=17,
    leading=21,
    alignment=TA_CENTER,
    textColor=ACCENT,
    spaceAfter=0,
)
kpi_l = ParagraphStyle("kpi_l", parent=small, alignment=TA_CENTER, spaceAfter=0)


def p(text, style=body):
    return Paragraph(text, style)


def pct(x):
    return f"{100 * x:.1f}%"


def table(rows, widths, header=True):
    data = [[p(c, cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), TINT),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ]
    t.setStyle(TableStyle(style))
    return t


def callout(head, text):
    t = Table([[p(f"<b>{head}</b>", cell)], [p(text, cell)]], colWidths=[170 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), TINT),
                ("LINEBEFORE", (0, 0), (0, -1), 2.5, ACCENT),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return KeepTogether([Spacer(1, 4), t, Spacer(1, 8)])


def image(path, width_mm, text):
    from PIL import Image as PILImage

    w, h = PILImage.open(path).size
    width = width_mm * mm
    return KeepTogether([Image(str(path), width=width, height=width * h / w), p(text, caption)])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Sans", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        20 * mm,
        12 * mm,
        "Diego L. A. de Andrade · Economic Intelligence & Financial Markets Platform",
    )
    canvas.drawRightString(190 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    btc = pd.read_parquet(ROOT / "data" / "gold_snapshot" / "gold_bitcoin_metrics.parquet")
    macro = pd.read_parquet(ROOT / "data" / "gold_snapshot" / "gold_economic_indicators.parquet")
    latest = max(pd.to_datetime(btc["date"]).max(), pd.to_datetime(macro["date"]).max())
    per_indicator = macro.groupby("indicator_name").size()
    s = []
    s += [Spacer(1, 40 * mm), p("DATA ENGINEERING CASE STUDY", kicker), Spacer(1, 6)]
    s += [
        p("Economic Intelligence &amp;", title),
        p("Financial Markets Platform", title),
        Spacer(1, 8),
    ]
    s += [
        p(
            "An ELT platform that pulls Brazilian macro indicators and market prices from public sources "
            "that fail in ordinary ways, checks every batch, replaces a PostgreSQL Gold layer atomically and "
            "serves it on a dashboard that is never blank and never silently wrong.",
            subtitle,
        )
    ]
    s += [
        Spacer(1, 18 * mm),
        p("Repository · github.com/DiegoTDDD/Economic-data-platform", small),
        p("Live dashboard · diegotddd-economic-data-platform.streamlit.app", small),
        Spacer(1, 30 * mm),
        p("<b>Diego Leonardo Alves de Andrade</b>", body),
        PageBreak(),
    ]

    s += [p("Executive summary", h1)]
    s += [
        p(
            "Public economic data sources fail in ordinary ways: rate limits, timeouts, empty answers, a format "
            "change. A dashboard fed straight from them goes blank or, worse, shows wrong numbers without anyone "
            "noticing. This platform pulls the IPCA inflation index and the unemployment rate from Banco Central "
            "do Brasil, and the USD/BRL rate and Bitcoin prices from Yahoo Finance, with retries; checks each batch "
            "before it may replace the PostgreSQL Gold layer; writes it in one transaction; and serves it on a "
            "Streamlit dashboard. A monthly CI run exercises the whole pipeline against the live sources and "
            "refreshes the public dashboard's snapshot."
        )
    ]
    kpis = [
        (f"{len(macro):,}", "indicator rows in Gold"),
        (f"{len(btc):,}", "Bitcoin daily rows"),
        ("23", "tests, four against a real PostgreSQL"),
        (f"{latest:%d %b %Y}", "latest observation in the snapshot"),
    ]
    kt = Table(
        [[p(n, kpi_n) for n, _ in kpis], [p(lbl, kpi_l) for _, lbl in kpis]],
        colWidths=[42.5 * mm] * 4,
    )
    kt.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.4, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    s += [Spacer(1, 4), kt, Spacer(1, 6)]
    s += [
        p(
            "<b>Stack:</b> Python (requests, pandas, yfinance) · PostgreSQL 15 · Docker Compose · Streamlit + "
            "Plotly · GitHub Actions",
            small,
        )
    ]

    s += [p("The problem", h1)]
    s += [
        p(
            "Analysts who compare macroeconomic trends with volatile assets need the data in one place, typed and "
            "on one calendar: monthly inflation and unemployment next to daily prices. The answers are public, "
            "but behind APIs with different formats and different failure modes. The engineering question is not "
            "how to download them once; it is how to keep a dashboard correct when one of them misbehaves."
        )
    ]
    s += [
        callout(
            "Guiding question",
            "Can a small platform ingest unreliable public APIs, reject bad data before anyone sees it, never "
            "leave its tables empty or half-written, and prove each of those properties with a test?",
        )
    ]

    s += [
        KeepTogether(
            [
                p("How the system is built", h1),
                Preformatted(
                    "BCB SGS + Yahoo Finance\n"
                    "      |  retries: 2/4/8 s per HTTP call (429, 5xx, timeouts), 3 attempts per step\n"
                    "      v\n"
                    "Python ingestion  -->  quality checks  --fail-->  QualityError: Gold unchanged\n"
                    "                            | pass\n"
                    "                            v\n"
                    "               PostgreSQL Gold (delete + insert in one transaction,\n"
                    "               unique keys on (date, indicator) and (date))\n"
                    "                    |                              |\n"
                    "            Streamlit (local, Docker)      monthly CI export -> data/gold_snapshot/\n"
                    "                                                   |\n"
                    "                                     public Streamlit dashboard",
                    mono,
                ),
            ]
        ),
        Spacer(1, 6),
    ]
    s += [
        table(
            [
                ["Property", "How it is guaranteed"],
                [
                    "Gold is never empty or half-written",
                    "Delete and insert in one transaction; a test shows a failed insert rolls back the delete on a real PostgreSQL",
                ],
                [
                    "Bad data never reaches the dashboard",
                    "Row count, nulls, duplicates, future dates and a plausible range per indicator (IPCA -5% to 10% a month, unemployment 0 to 40%, USD/BRL 0.5 to 20, positive BTC prices); a failing batch is rejected",
                ],
                [
                    "Brief outages recover by themselves",
                    "Exponential backoff per call, only for timeouts, connection errors and 429/5xx; 3 attempts per pipeline step",
                ],
                [
                    "One source down does not erase its history",
                    "The macro table is replaced per indicator: a missing indicator keeps its rows",
                ],
                [
                    "Duplicates are impossible",
                    "Unique indexes, so the database rejects a duplicate even if a bug slips past the checks",
                ],
            ],
            [55 * mm, 115 * mm],
        )
    ]

    s += [p("Decisions", h1)]
    for head, text in [
        (
            "PostgreSQL as the Gold layer.",
            "Typed NOT NULL columns and unique keys, created idempotently, with concurrent "
            "reads from the dashboard while the pipeline writes. A distributed lake would be architecture theater at a few "
            "thousand rows.",
        ),
        (
            "Validate, then replace atomically.",
            "The first version truncated in one transaction and inserted in another, "
            "so a failed insert left the dashboard empty, and nothing checked the data. Now readers always see the "
            "previous complete table or the new one.",
        ),
        (
            "Retries at two levels.",
            "Per HTTP call for transient errors, per step for a database still starting. Any "
            "other 4xx is a bug on our side and fails at once. The sleep function is injected, so tests check the exact "
            "waits without waiting.",
        ),
        (
            "A failing source keeps its history.",
            "Refusing the whole macro batch would hold back the healthy sources; a "
            "full replace would delete the missing one's history. Replacing per indicator does neither, and the "
            "dashboard shows the latest observation date so a stale series is visible.",
        ),
        (
            "A public dashboard from a CI snapshot.",
            "Streamlit Community Cloud has no PostgreSQL and should not call the "
            "sources on every visit. The monthly workflow runs the real pipeline on a fresh database, checks that the "
            "dashboard renders, and commits the snapshot only if every step passed.",
        ),
    ]:
        s += [p(f"<b>{head}</b> {text}")]

    s += [p("The pipeline in a real run", h1)]
    s += [
        image(
            SHOTS / "logs.png",
            165,
            "The monthly refresh-snapshot run of 2026-11-18 against the live sources: each "
            "step on its first attempt, each Gold table replaced in one transaction.",
        )
    ]
    s += [
        p(
            "Per indicator in the snapshot: "
            + ", ".join(f"{k} {v:,} rows" for k, v in per_indicator.items())
            + ".",
            small,
        )
    ]

    s += [p("The dashboard", h1)]
    s += [
        image(
            SHOTS / "macro.png",
            115,
            "Macroeconomic indicators from the Gold snapshot, with its date.",
        )
    ]
    s += [
        image(
            SHOTS / "bitcoin.png", 115, "Bitcoin daily close and volume from the same Gold layer."
        )
    ]

    s += [p("Proving it", h1)]
    s += [
        p(
            "23 tests: parsing recorded BCB and Yahoo payloads (including the MultiIndex columns of newer yfinance), "
            "the retry rules and their exact waits, every quality check, the orchestrator's step retries, and four "
            "tests against a real PostgreSQL: a replace, a rejected batch that leaves Gold unchanged, an insert that "
            "fails on a duplicate key and rolls back the delete, and a missing source that keeps its history."
        )
    ]
    s += [
        table(
            [
                ["Workflow", "What it does"],
                [
                    "CI (every push)",
                    "ruff with type hints required, the 23 tests against a PostgreSQL service, a dashboard render from the snapshot, a Docker build",
                ],
                [
                    "Refresh snapshot (monthly)",
                    "The real pipeline against the live sources on a fresh database; commits the snapshot only if every step and check passed",
                ],
                [
                    "App health (daily)",
                    "Opens the public dashboard in a real browser and fails on an error",
                ],
                [
                    "Security audit (weekly)",
                    "pip-audit on the requirements; fails only when a fix exists",
                ],
            ],
            [50 * mm, 120 * mm],
        )
    ]

    s += [p("Engineering friction", h1)]
    s += [
        table(
            [
                ["Issue", "Root cause", "Fix"],
                [
                    "Containers raced the database",
                    "The pipeline connected before PostgreSQL accepted connections",
                    "A pg_isready health check, with depends_on: service_healthy for the pipeline and dashboard",
                ],
                [
                    "An empty dashboard after a failed load",
                    "Truncate and insert ran in separate transactions",
                    "One transaction, and quality checks before it",
                ],
                [
                    "Newer yfinance broke parsing",
                    "It returns MultiIndex columns",
                    "Flattened, with a recorded payload in the tests",
                ],
                [
                    "Password errors on a second start",
                    "The database volume keeps its first password",
                    "Documented: reset once with docker compose down -v",
                ],
            ],
            [45 * mm, 60 * mm, 65 * mm],
        )
    ]

    s += [p("Limitations", h1)]
    s += [
        p(
            "Each run reloads the whole history, which suits a few thousand rows but not large series. Runs are "
            "time-based (Docker Compose or the monthly workflow), with no event triggers or backfills. Yahoo Finance "
            "is an unofficial API and the most likely source to break, which is why it has retries and why its failure "
            "does not erase history."
        )
    ]

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="Economic Intelligence & Financial Markets Platform",
        author="Diego Leonardo Alves de Andrade",
    )
    doc.build(s, onLaterPages=footer)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
