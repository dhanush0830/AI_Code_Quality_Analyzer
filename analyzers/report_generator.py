"""
Report Generator Module
Generates professional PDF reports with Grade A-F scoring.
Uses reportlab for pure-Python, dependency-free PDF creation.
"""

import os
import io
from datetime import datetime
from typing import List, Dict, Any, Tuple

# ─── ReportLab imports ───────────────────────────────────────────────────────
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.platypus.flowables import BalancedColumns
from reportlab.lib.colors import HexColor, Color

# ─── Brand Colours ────────────────────────────────────────────────────────────
C_BG        = HexColor("#0a0e1a")       # dark background (not used in PDF)
C_NAVY      = HexColor("#0f172a")
C_CARD      = HexColor("#1a2235")
C_BORDER    = HexColor("#1e293b")
C_ACCENT    = HexColor("#3b82f6")       # blue
C_ACCENT2   = HexColor("#8b5cf6")       # violet
C_GREEN     = HexColor("#22c55e")
C_RED       = HexColor("#ef4444")
C_ORANGE    = HexColor("#f97316")
C_YELLOW    = HexColor("#eab308")
C_CYAN      = HexColor("#06b6d4")
C_PURPLE    = HexColor("#a855f7")
C_WHITE     = HexColor("#ffffff")
C_LIGHT     = HexColor("#e2e8f0")
C_MID       = HexColor("#94a3b8")
C_DIM       = HexColor("#64748b")
C_DARK_ROW  = HexColor("#111827")
C_LIGHT_ROW = HexColor("#1e293b")

SEVERITY_COLORS = {
    "critical": (HexColor("#7f1d1d"), HexColor("#fca5a5")),
    "error":    (HexColor("#78350f"), HexColor("#fde68a")),
    "high":     (HexColor("#7c2d12"), HexColor("#fdba74")),
    "medium":   (HexColor("#713f12"), HexColor("#fcd34d")),
    "warning":  (HexColor("#1c1917"), HexColor("#fbbf24")),
    "performance": (HexColor("#1e3a5f"), HexColor("#93c5fd")),
    "unused":   (HexColor("#14532d"), HexColor("#86efac")),
    "low":      (HexColor("#1a2235"), HexColor("#94a3b8")),
    "security": (HexColor("#4c1d95"), HexColor("#c4b5fd")),
}

GRADE_COLORS = {
    "A": HexColor("#22c55e"),
    "B": HexColor("#84cc16"),
    "C": HexColor("#eab308"),
    "D": HexColor("#f97316"),
    "F": HexColor("#ef4444"),
}


# ─── Score / Grade ────────────────────────────────────────────────────────────

def calculate_score(errors, unused, perf, security) -> Tuple[int, str, str]:
    base = 100
    deduct = {"error": 5, "critical": 15, "high": 10, "medium": 5,
              "warning": 2, "performance": 3, "unused": 1, "security": 8}
    for issue in errors:
        base -= deduct.get(issue.get("severity", "warning"), 2)
    for issue in security:
        base -= deduct.get(issue.get("severity", "medium"), 5) * 1.5
    for _ in perf:
        base -= 2
    for _ in unused:
        base -= 0.5
    score = max(0, min(100, int(base)))
    if score >= 90:
        return score, "A", "Excellent code quality! Minor improvements possible."
    elif score >= 80:
        return score, "B", "Good quality with some areas for improvement."
    elif score >= 70:
        return score, "C", "Acceptable quality but significant improvements needed."
    elif score >= 60:
        return score, "D", "Below average — multiple issues need attention."
    else:
        return score, "F", "Critical issues found — immediate action required!"


# ─── Style Factory ────────────────────────────────────────────────────────────

def build_styles():
    """Return a dict of named ParagraphStyles for reuse."""
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title",
            fontName="Helvetica-Bold", fontSize=22, textColor=C_WHITE,
            alignment=TA_CENTER, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle",
            fontName="Helvetica", fontSize=10, textColor=C_MID,
            alignment=TA_CENTER, spaceAfter=2),
        "section": ParagraphStyle("section",
            fontName="Helvetica-Bold", fontSize=13, textColor=C_ACCENT,
            spaceBefore=18, spaceAfter=8, borderPad=0),
        "subsection": ParagraphStyle("subsection",
            fontName="Helvetica-Bold", fontSize=10, textColor=C_LIGHT,
            spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("body",
            fontName="Helvetica", fontSize=8, textColor=C_LIGHT,
            spaceAfter=3, leading=12),
        "body_mid": ParagraphStyle("body_mid",
            fontName="Helvetica", fontSize=8, textColor=C_MID,
            spaceAfter=2, leading=11),
        "code": ParagraphStyle("code",
            fontName="Courier", fontSize=7.5, textColor=HexColor("#a5f3fc"),
            backColor=HexColor("#0a0e1a"), spaceAfter=2, leading=10,
            leftIndent=4, rightIndent=4, borderPad=2),
        "fix": ParagraphStyle("fix",
            fontName="Courier", fontSize=7.5, textColor=HexColor("#86efac"),
            backColor=HexColor("#071a0f"), spaceAfter=2, leading=10,
            leftIndent=4, rightIndent=4, borderPad=2),
        "badge": ParagraphStyle("badge",
            fontName="Helvetica-Bold", fontSize=7, textColor=C_WHITE,
            alignment=TA_CENTER),
        "small": ParagraphStyle("small",
            fontName="Helvetica", fontSize=7, textColor=C_DIM, spaceAfter=1),
        "center": ParagraphStyle("center",
            fontName="Helvetica", fontSize=9, textColor=C_MID,
            alignment=TA_CENTER),
        "grade_label": ParagraphStyle("grade_label",
            fontName="Helvetica-Bold", fontSize=8, textColor=C_MID,
            alignment=TA_CENTER, spaceAfter=2),
        "feature_title": ParagraphStyle("feature_title",
            fontName="Helvetica-Bold", fontSize=10, textColor=C_ACCENT,
            spaceAfter=3),
        "feature_desc": ParagraphStyle("feature_desc",
            fontName="Helvetica", fontSize=8, textColor=C_MID,
            spaceAfter=4, leading=12),
    }


# ─── Helpers ─────────────────────────────────────────────────────────────────

def sev_label(sev: str) -> str:
    return sev.upper() if sev else "?"


def severity_bg(sev: str) -> HexColor:
    return SEVERITY_COLORS.get(sev, (C_CARD, C_MID))[0]


def severity_fg(sev: str) -> HexColor:
    return SEVERITY_COLORS.get(sev, (C_CARD, C_MID))[1]


def page_header_footer(canvas, doc):
    """Draws the dark header band and footer on every page."""
    width, height = A4
    canvas.saveState()

    # Top header band
    canvas.setFillColor(HexColor("#0d1b3e"))
    canvas.rect(0, height - 28, width, 28, fill=1, stroke=0)

    canvas.setFont("Helvetica-Bold", 9)
    canvas.setFillColor(HexColor("#60a5fa"))
    canvas.drawString(20, height - 19, "🔍 AI Code Quality Report")

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(C_MID)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    canvas.drawRightString(width - 20, height - 19, f"Page {doc.page}  |  {ts}")

    # Bottom footer band
    canvas.setFillColor(HexColor("#0a0e1a"))
    canvas.rect(0, 0, width, 18, fill=1, stroke=0)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(C_DIM)
    canvas.drawCentredString(width / 2, 5,
        "Generated by AI Code Quality Analyzer  •  Fully Offline  •  All findings are pattern-based static analysis")

    canvas.restoreState()


def section_header(text: str, icon: str, color: HexColor, styles: dict):
    """Returns a coloured section-header row as a 1-col Table."""
    tbl = Table([[Paragraph(f"{icon}  {text}", ParagraphStyle(
        "sh", fontName="Helvetica-Bold", fontSize=12,
        textColor=C_WHITE, spaceBefore=0, spaceAfter=0))]],
        colWidths=["100%"])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, -1), color),
        ("TOPPADDING",  (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("ROUNDEDCORNERS", [4, 4, 0, 0]),
    ]))
    return tbl


def no_issues_row(cols: int, msg: str, styles: dict) -> Table:
    tbl = Table([[Paragraph(f"✅  {msg}", styles["body_mid"])] + [""] * (cols - 1)],
                colWidths=["100%"] + ["0%"] * (cols - 1) if cols > 1 else ["100%"])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#071a0f")),
        ("SPAN", (0, 0), (-1, -1)),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
    ]))
    return tbl


# ─── Cover Page ───────────────────────────────────────────────────────────────

def build_cover(story, results, project_name, styles):
    errors   = results.get("errors", [])
    unused   = results.get("unused", [])
    perf     = results.get("performance", [])
    security = results.get("security", [])
    files    = results.get("files_analyzed", [])
    score, grade, comment = calculate_score(errors, unused, perf, security)
    grade_color = GRADE_COLORS.get(grade, C_RED)

    # ── Full-width dark cover banner ──────────────────────────────────────────
    banner_data = [[
        Paragraph("🔍", ParagraphStyle("ico", fontName="Helvetica-Bold",
            fontSize=36, textColor=C_ACCENT, alignment=TA_CENTER)),
        Paragraph("AI Code Quality Report",
            ParagraphStyle("hdr", fontName="Helvetica-Bold", fontSize=24,
                textColor=C_WHITE, spaceAfter=4)),
        "",
    ]]
    banner = Table([[
        Paragraph(
            f'<font size="28" color="#60a5fa"><b>AI Code Quality Report</b></font><br/>'
            f'<font size="10" color="#94a3b8">Project: <b>{project_name}</b></font><br/>'
            f'<font size="9" color="#64748b">Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
            f'  •  Files Analysed: {len(files)}</font>',
            ParagraphStyle("hdr", fontName="Helvetica-Bold",
                fontSize=10, textColor=C_WHITE, leading=20))
    ]], colWidths=["100%"])
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), HexColor("#0d1b3e")),
        ("TOPPADDING",    (0, 0), (-1, -1), 22),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 22),
        ("LEFTPADDING",   (0, 0), (-1, -1), 24),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 24),
    ]))
    story.append(banner)
    story.append(Spacer(1, 14))

    # ── Grade + Stats row ──────────────────────────────────────────────────────
    grade_cell = Table([[
        Paragraph(grade, ParagraphStyle("g", fontName="Helvetica-Bold",
            fontSize=64, textColor=grade_color, alignment=TA_CENTER,
            leading=70)),
        Paragraph(f"{score}/100", ParagraphStyle("sc", fontName="Helvetica-Bold",
            fontSize=20, textColor=C_MID, alignment=TA_CENTER)),
        Paragraph(comment, ParagraphStyle("cm", fontName="Helvetica",
            fontSize=9, textColor=C_MID, alignment=TA_CENTER, leading=13)),
    ]], colWidths=["33%", "33%", "34%"])
    grade_cell.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), HexColor("#0d1b3e")),
        ("TOPPADDING",    (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LINEAFTER",     (0, 0), (1, 0),   0.5, C_BORDER),
    ]))
    story.append(grade_cell)
    story.append(Spacer(1, 10))

    # ── 5 stat tiles ──────────────────────────────────────────────────────────
    def stat_tile(num, label, col):
        return [
            Paragraph(str(num), ParagraphStyle("n", fontName="Helvetica-Bold",
                fontSize=26, textColor=col, alignment=TA_CENTER)),
            Paragraph(label, ParagraphStyle("l", fontName="Helvetica",
                fontSize=8, textColor=C_MID, alignment=TA_CENTER)),
        ]

    stats = [
        stat_tile(len(errors),   "🐛 Errors",    C_RED),
        stat_tile(len(security), "🔐 Security",  C_PURPLE),
        stat_tile(len(unused),   "🗑️ Unused",    C_GREEN),
        stat_tile(len(perf),     "⚡ Perf",      C_CYAN),
        stat_tile(len(files),    "📁 Files",     C_ACCENT),
    ]
    tile_rows = [[item[0] for item in stats], [item[1] for item in stats]]
    tiles = Table(tile_rows, colWidths=["20%"] * 5)
    tiles.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_CARD),
        ("TOPPADDING",    (0, 0), (4, 0),   10),
        ("BOTTOMPADDING", (0, 1), (4, 1),   10),
        ("LINEAFTER",     (0, 0), (3, 1),   0.5, C_BORDER),
        ("LINEBELOW",     (0, 0), (4, 0),   0.5, C_BORDER),
    ]))
    story.append(tiles)
    story.append(Spacer(1, 14))

    # ── Critical security alert banner ────────────────────────────────────────
    crits = [s for s in security if s.get("severity") == "critical"]
    highs = [s for s in security if s.get("severity") == "high"]
    if crits:
        alert = Table([[Paragraph(
            f'🚨  <b>CRITICAL SECURITY ALERT:</b>  {len(crits)} critical + {len(highs)} high'
            f' severity vulnerabilities detected — fix before any deployment!',
            ParagraphStyle("al", fontName="Helvetica-Bold", fontSize=9,
                textColor=HexColor("#fca5a5")))
        ]], colWidths=["100%"])
        alert.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), HexColor("#450a0a")),
            ("TOPPADDING",    (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING",   (0, 0), (-1, -1), 14),
            ("BOX",           (0, 0), (-1, -1), 1.5, HexColor("#7f1d1d")),
        ]))
        story.append(alert)
        story.append(Spacer(1, 10))

    # ── What's inside this report ─────────────────────────────────────────────
    what_rows = [
        [Paragraph("<b>Section</b>", styles["body"]),
         Paragraph("<b>What You'll Find</b>", styles["body"]),
         Paragraph("<b>Count</b>", styles["body"])],
        [Paragraph("🐛  Errors & Code Issues", styles["body"]),
         Paragraph("Syntax errors, anti-patterns, root cause, and exact fix for each", styles["body_mid"]),
         Paragraph(str(len(errors)), ParagraphStyle("n2", fontName="Helvetica-Bold",
             fontSize=9, textColor=C_RED, alignment=TA_RIGHT))],
        [Paragraph("🔐  Security Vulnerabilities", styles["body"]),
         Paragraph("OWASP Top 10, CWE number, attack scenario, and ready-to-paste patch", styles["body_mid"]),
         Paragraph(str(len(security)), ParagraphStyle("n2", fontName="Helvetica-Bold",
             fontSize=9, textColor=C_PURPLE, alignment=TA_RIGHT))],
        [Paragraph("🗑️  Unused / Dead Code", styles["body"]),
         Paragraph("Unused imports, dead functions, variables, and duplicate blocks", styles["body_mid"]),
         Paragraph(str(len(unused)), ParagraphStyle("n2", fontName="Helvetica-Bold",
             fontSize=9, textColor=C_GREEN, alignment=TA_RIGHT))],
        [Paragraph("⚡  Performance Issues", styles["body"]),
         Paragraph("O(n²) loops, memory waste, before/after optimised version shown", styles["body_mid"]),
         Paragraph(str(len(perf)), ParagraphStyle("n2", fontName="Helvetica-Bold",
             fontSize=9, textColor=C_CYAN, alignment=TA_RIGHT))],
        [Paragraph("✨  New Feature Suggestions", styles["body"]),
         Paragraph("3–5 high-value features with scaffolding code ready to copy", styles["body_mid"]),
         Paragraph(str(len(results.get("features", []))), ParagraphStyle("n2",
             fontName="Helvetica-Bold", fontSize=9, textColor=C_ACCENT, alignment=TA_RIGHT))],
    ]
    what_tbl = Table(what_rows, colWidths=["30%", "58%", "12%"])
    what_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),   HexColor("#1e3a5f")),
        ("BACKGROUND",    (0, 1), (-1, 1),   C_CARD),
        ("BACKGROUND",    (0, 2), (-1, 2),   C_DARK_ROW),
        ("BACKGROUND",    (0, 3), (-1, 3),   C_CARD),
        ("BACKGROUND",    (0, 4), (-1, 4),   C_DARK_ROW),
        ("BACKGROUND",    (0, 5), (-1, 5),   C_CARD),
        ("TOPPADDING",    (0, 0), (-1, -1),  7),
        ("BOTTOMPADDING", (0, 0), (-1, -1),  7),
        ("LEFTPADDING",   (0, 0), (-1, -1),  10),
        ("RIGHTPADDING",  (0, 0), (-1, -1),  8),
        ("LINEBELOW",     (0, 0), (-1, -1),  0.5, C_BORDER),
        ("VALIGN",        (0, 0), (-1, -1),  "MIDDLE"),
    ]))
    story.append(Paragraph("📋  Report Contents", styles["section"]))
    story.append(what_tbl)
    story.append(Spacer(1, 6))

    # ── Files analysed list ───────────────────────────────────────────────────
    if files:
        story.append(Paragraph("📁  Files Analysed", styles["section"]))
        frows = []
        for i, fp in enumerate(files[:60]):
            bg = C_CARD if i % 2 == 0 else C_DARK_ROW
            frows.append([
                Paragraph(str(i + 1), styles["small"]),
                Paragraph(fp, styles["code"]),
            ])
        if len(files) > 60:
            frows.append([Paragraph("", styles["small"]),
                          Paragraph(f"… and {len(files) - 60} more files", styles["body_mid"])])
        ftbl = Table(frows, colWidths=["6%", "94%"])
        ftbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, i), (-1, i),
             C_CARD if i % 2 == 0 else C_DARK_ROW) for i in range(len(frows))
        ] + [
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
            ("LINEBELOW",     (0, 0), (-1, -1), 0.3, C_BORDER),
        ]))
        story.append(ftbl)

    story.append(PageBreak())


# ─── Errors Section ──────────────────────────────────────────────────────────

def build_errors_section(story, errors, styles):
    story.append(section_header("Errors & Code Issues", "🐛", HexColor("#7f1d1d"), styles))
    story.append(Spacer(1, 6))

    if not errors:
        story.append(no_issues_row(1, "No errors detected — code looks clean!", styles))
        story.append(Spacer(1, 12))
        return

    header_row = [
        Paragraph("Location", styles["body"]),
        Paragraph("Severity", styles["body"]),
        Paragraph("Type / Message", styles["body"]),
        Paragraph("Root Cause", styles["body"]),
        Paragraph("Recommended Fix", styles["body"]),
    ]

    rows = [header_row]
    for issue in errors[:80]:
        sev = issue.get("severity", "warning")
        fg  = severity_fg(sev)
        bg  = severity_bg(sev)
        snippet = issue.get("code_snippet", "")

        msg_content = f'<b>{issue.get("type","")}</b><br/><font color="#94a3b8" size="7">{issue.get("message","")[:120]}</font>'
        if snippet:
            msg_content += f'<br/><font face="Courier" size="7" color="#a5f3fc">{snippet[:80]}</font>'

        sev_para = Table([[Paragraph(sev_label(sev),
            ParagraphStyle("sv", fontName="Helvetica-Bold", fontSize=6.5,
                textColor=fg, alignment=TA_CENTER))]],
            colWidths=["100%"])
        sev_para.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), bg),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ROUNDEDCORNERS", [3, 3, 3, 3]),
        ]))

        rows.append([
            Paragraph(f'<font face="Courier" size="7">{issue.get("file","")}:{issue.get("line","")}</font>',
                      styles["body_mid"]),
            sev_para,
            Paragraph(msg_content, styles["body"]),
            Paragraph(f'<font color="#fca5a5" size="7">{issue.get("cause","")[:150]}</font>', styles["body"]),
            Paragraph(f'<font face="Courier" color="#86efac" size="7">{issue.get("fix","")[:180]}</font>', styles["code"]),
        ])

    tbl = Table(rows, colWidths=["14%", "9%", "25%", "26%", "26%"])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  HexColor("#1e3a5f")),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  C_ACCENT),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  8),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 7),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.4, C_BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_CARD, C_DARK_ROW]),
    ]))
    story.append(tbl)
    if len(errors) > 80:
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"  … showing 80 of {len(errors)} issues.", styles["small"]))
    story.append(Spacer(1, 14))


# ─── Security Section ─────────────────────────────────────────────────────────

def build_security_section(story, security, styles):
    story.append(section_header("Security Vulnerabilities", "🔐", HexColor("#4c1d95"), styles))
    story.append(Spacer(1, 6))

    if not security:
        story.append(no_issues_row(1, "No security vulnerabilities found!", styles))
        story.append(Spacer(1, 12))
        return

    header_row = [
        Paragraph("Location", styles["body"]),
        Paragraph("Severity", styles["body"]),
        Paragraph("Vulnerability", styles["body"]),
        Paragraph("OWASP / CWE", styles["body"]),
        Paragraph("Attack Scenario", styles["body"]),
        Paragraph("Patch", styles["body"]),
    ]
    rows = [header_row]
    for s in security[:60]:
        sev = s.get("severity", "medium")
        fg  = severity_fg(sev)
        bg  = severity_bg(sev)

        sev_tbl = Table([[Paragraph(sev_label(sev),
            ParagraphStyle("sv", fontName="Helvetica-Bold", fontSize=6.5,
                textColor=fg, alignment=TA_CENTER))]],
            colWidths=["100%"])
        sev_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), bg),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))

        rows.append([
            Paragraph(f'<font face="Courier" size="7">{s.get("file","")}:{s.get("line","")}</font>',
                      styles["body_mid"]),
            sev_tbl,
            Paragraph(f'<b><font color="#c4b5fd">{s.get("title","")}</font></b><br/>'
                      f'<font size="7" color="#94a3b8">{s.get("description","")[:100]}</font>',
                      styles["body"]),
            Paragraph(f'<font color="#f97316" size="7">{s.get("owasp","")}</font><br/>'
                      f'<font color="#64748b" size="6.5">{s.get("cwe","")}</font>',
                      styles["body"]),
            Paragraph(f'<font color="#fca5a5" size="7">{s.get("attack_scenario","")[:120]}</font>',
                      styles["body"]),
            Paragraph(f'<font face="Courier" color="#86efac" size="7">{s.get("patch","")[:180]}</font>',
                      styles["code"]),
        ])

    tbl = Table(rows, colWidths=["12%", "9%", "22%", "14%", "20%", "23%"])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  HexColor("#2d1b69")),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  HexColor("#c4b5fd")),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  8),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 7),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.4, C_BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_CARD, C_DARK_ROW]),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 14))


# ─── Unused Code Section ──────────────────────────────────────────────────────

def build_unused_section(story, unused, styles):
    story.append(section_header("Unused / Dead Code", "🗑️", HexColor("#14532d"), styles))
    story.append(Spacer(1, 6))

    if not unused:
        story.append(no_issues_row(1, "No unused code detected — zero dead code!", styles))
        story.append(Spacer(1, 12))
        return

    header_row = [
        Paragraph("Location", styles["body"]),
        Paragraph("Type", styles["body"]),
        Paragraph("Name", styles["body"]),
        Paragraph("Why It's Dead", styles["body"]),
        Paragraph("Action", styles["body"]),
        Paragraph("Savings", styles["body"]),
    ]
    rows = [header_row]
    for u in unused[:80]:
        rows.append([
            Paragraph(f'<font face="Courier" size="7">{u.get("file","")}:{u.get("line","")}</font>',
                      styles["body_mid"]),
            Paragraph(f'<font color="#86efac" size="7">{u.get("type","")}</font>', styles["body"]),
            Paragraph(f'<font face="Courier" color="#a5f3fc" size="7">{u.get("name","")}</font>',
                      styles["body"]),
            Paragraph(f'<font size="7" color="#94a3b8">{u.get("message","")[:120]}</font>', styles["body"]),
            Paragraph(f'<font size="7" color="#fca5a5">{u.get("fix","")[:120] or u.get("cause","")[:120]}</font>',
                      styles["body"]),
            Paragraph(f'<font color="#4ade80" size="7">{u.get("savings","")}</font>', styles["body"]),
        ])

    tbl = Table(rows, colWidths=["13%", "10%", "14%", "24%", "24%", "15%"])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  HexColor("#052e16")),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  C_GREEN),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  8),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 7),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.4, C_BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_CARD, C_DARK_ROW]),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 14))


# ─── Performance Section ──────────────────────────────────────────────────────

def build_performance_section(story, perf, styles):
    story.append(section_header("Performance Issues", "⚡", HexColor("#1e3a5f"), styles))
    story.append(Spacer(1, 6))

    if not perf:
        story.append(no_issues_row(1, "No major performance issues detected!", styles))
        story.append(Spacer(1, 12))
        return

    for p in perf[:30]:
        orig   = (p.get("original_code") or "").strip()
        optim  = (p.get("optimized_code") or "").strip()
        impact = p.get("impact", "")

        # Issue card
        card_data = [[
            Paragraph(
                f'<b><font color="#67e8f9">{p.get("title","")[:90]}</font></b><br/>'
                f'<font size="7" color="#94a3b8">{p.get("cause","")[:160]}</font>',
                styles["body"]),
            Paragraph(
                f'<font color="#67e8f9" size="7">{impact[:50]}</font><br/>'
                f'<font color="#4ade80" size="7"><b>Speedup:</b> {p.get("speedup","")[:60]}</font>',
                styles["body"]),
        ]]
        loc = f'{p.get("file","")}:{p.get("line","")}'
        card_data.insert(0, [
            Paragraph(f'<font face="Courier" size="7" color="#94a3b8">📍 {loc}</font>', styles["small"]),
            Paragraph("", styles["small"]),
        ])

        card = Table(card_data, colWidths=["65%", "35%"])
        card.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), C_CARD),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
            ("LINEAFTER",     (0, 1), (0, -1),  0.5, C_BORDER),
            ("SPAN",          (0, 0), (1, 0)),
        ]))
        story.append(card)

        if orig or optim:
            diff_data = []
            if orig:
                diff_data.append([
                    Paragraph('<font color="#fca5a5" size="7.5"><b>❌  Before (slow):</b></font>',
                               styles["body"]),
                    Paragraph(f'<font face="Courier" size="7" color="#fca5a5">{orig[:300]}</font>',
                               styles["code"]),
                ])
            if optim:
                diff_data.append([
                    Paragraph('<font color="#86efac" size="7.5"><b>✅  After (fast):</b></font>',
                               styles["body"]),
                    Paragraph(f'<font face="Courier" size="7" color="#86efac">{optim[:300]}</font>',
                               styles["fix"]),
                ])
            if diff_data:
                diff_tbl = Table(diff_data, colWidths=["20%", "80%"])
                diff_tbl.setStyle(TableStyle([
                    ("BACKGROUND",    (0, 0), (0, -1), HexColor("#0a0e1a")),
                    ("BACKGROUND",    (1, 0), (1, -1), HexColor("#1a0a0a") if orig else HexColor("#0a1a0a")),
                    ("BACKGROUND",    (1, 1), (1, 1),  HexColor("#0a1a0a")),
                    ("TOPPADDING",    (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING",   (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
                    ("LINEBELOW",     (0, 0), (-1, -1), 0.3, C_BORDER),
                    ("VALIGN",        (0, 0), (-1, -1), "TOP"),
                ]))
                story.append(diff_tbl)

        story.append(Spacer(1, 8))

    story.append(Spacer(1, 6))


# ─── Features Section ─────────────────────────────────────────────────────────

def build_features_section(story, features, styles):
    story.append(section_header("Suggested New Features", "✨", HexColor("#1e3a5f"), styles))
    story.append(Spacer(1, 6))

    if not features:
        story.append(no_issues_row(1, "No feature suggestions available.", styles))
        return

    priority_colors = {"HIGH": C_RED, "MEDIUM": C_YELLOW, "LOW": C_GREEN}

    for i, f in enumerate(features):
        pcolor = priority_colors.get(f.get("priority", "MEDIUM"), C_YELLOW)
        scaffold = (f.get("code_scaffold") or "")[:600]
        benefits = "  •  ".join(f.get("benefits", []))

        # Header row
        hdr = Table([[
            Paragraph(f'<b><font color="#60a5fa">{f.get("title","")}</font></b>', styles["feature_title"]),
            Paragraph(
                f'Priority: <b><font color="#{pcolor.hexval()[2:]}">{f.get("priority","")}</font></b>'
                f'  |  Effort: {f.get("effort","")}  |  Impact: {f.get("impact","")}',
                ParagraphStyle("fm", fontName="Helvetica", fontSize=8, textColor=C_MID,
                    alignment=TA_RIGHT)),
        ]], colWidths=["55%", "45%"])
        hdr.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), HexColor("#0d1b3e")),
            ("TOPPADDING",    (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LEFTPADDING",   (0, 0), (-1, -1), 12),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(hdr)

        # Description
        desc_data = []
        desc_data.append([Paragraph(f.get("description", ""), styles["feature_desc"])])
        rationale = f.get("rationale", "")
        if rationale:
            desc_data.append([Paragraph(f'💡 <i>Why now:</i> {rationale}',
                ParagraphStyle("rt", fontName="Helvetica-Oblique", fontSize=8,
                    textColor=HexColor("#fcd34d"), spaceAfter=4))])
        if benefits:
            desc_data.append([Paragraph(f'✅  {benefits}', styles["body_mid"])])

        desc_tbl = Table(desc_data, colWidths=["100%"])
        desc_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), C_CARD),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING",   (0, 0), (-1, -1), 14),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
        ]))
        story.append(desc_tbl)

        # Code scaffold
        if scaffold:
            code_rows = [[Paragraph('<font color="#64748b" size="7">📄  Implementation starter — copy and adapt:</font>',
                                    styles["small"])]]
            for ln in scaffold.split("\n")[:30]:
                code_rows.append([Paragraph(
                    f'<font face="Courier" size="7" color="#a5f3fc">{ln or " "}</font>',
                    styles["code"])])
            code_tbl = Table(code_rows, colWidths=["100%"])
            code_tbl.setStyle(TableStyle([
                ("BACKGROUND",    (0, 0), (-1, -1), HexColor("#0a0e1a")),
                ("TOPPADDING",    (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING",   (0, 0), (-1, -1), 12),
                ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
                ("BOX",           (0, 0), (-1, -1), 0.8, HexColor("#1e3a5f")),
            ]))
            story.append(code_tbl)

        story.append(Spacer(1, 12))


# ─── Main Entry Point ─────────────────────────────────────────────────────────

def generate_pdf_report(analysis_results: dict, project_name: str = "Code Analysis",
                        output_path: str = None) -> str:
    """
    Generate a full PDF quality report.
    Returns the path to the saved PDF file.
    """
    if output_path is None:
        import tempfile
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        import re
        safe = re.sub(r"[^\w\-]", "_", project_name)[:30]
        output_path = os.path.join(tempfile.gettempdir(), f"CodeQuality_{safe}_{ts}.pdf")

    styles = build_styles()
    story  = []

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.5 * cm,
        title=f"Code Quality Report – {project_name}",
        author="AI Code Quality Analyzer",
        subject="Static Analysis PDF Report",
        creator="AI Code Quality Analyzer",
    )

    # Build each section
    build_cover(story,      analysis_results, project_name, styles)
    build_errors_section(story,   analysis_results.get("errors", []),      styles)
    build_security_section(story, analysis_results.get("security", []),    styles)
    build_unused_section(story,   analysis_results.get("unused", []),      styles)
    build_performance_section(story, analysis_results.get("performance",[]),styles)
    build_features_section(story, analysis_results.get("features", []),    styles)

    doc.build(story, onFirstPage=page_header_footer, onLaterPages=page_header_footer)
    return output_path


# ─── Legacy HTML shim (kept for compatibility) ────────────────────────────────

def generate_html_report(analysis_results: dict, project_name: str = "Code Analysis") -> str:
    """Kept for backward compat — returns minimal HTML pointing to PDF."""
    return f"<html><body><p>PDF report generated for {project_name}</p></body></html>"


def generate_text_summary(analysis_results: dict, project_name: str) -> str:
    errors   = analysis_results.get("errors", [])
    unused   = analysis_results.get("unused", [])
    perf     = analysis_results.get("performance", [])
    security = analysis_results.get("security", [])
    score, grade, comment = calculate_score(errors, unused, perf, security)
    return (
        f"Project: {project_name}\n"
        f"Grade: {grade}  ({score}/100)\n"
        f"Errors: {len(errors)}  Security: {len(security)}  "
        f"Unused: {len(unused)}  Perf: {len(perf)}\n"
        f"{comment}"
    )
