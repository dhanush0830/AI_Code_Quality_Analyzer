"""
AI Code Quality Analyzer & Optimizer
Main Gradio Application

Run: python app.py
"""

import gradio as gr
import os
import re
import sys
import json
import zipfile
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from core_analyzer import (
    analyze_zip_file, analyze_text_snippet, analyze_folder,
    detect_language, load_files, extract_zip
)
from analyzers.report_generator import (
    generate_pdf_report, generate_text_summary, calculate_score
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────

CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;900&family=JetBrains+Mono:wght@400;600&display=swap');

:root {
    --bg-primary: #0a0e1a;
    --bg-secondary: #0f172a;
    --bg-card: #1a2235;
    --bg-card-hover: #1e2a3f;
    --accent: #3b82f6;
    --accent-bright: #60a5fa;
    --accent-glow: rgba(59, 130, 246, 0.3);
    --error: #ef4444;
    --warning: #f59e0b;
    --success: #22c55e;
    --security: #a855f7;
    --perf: #06b6d4;
    --text-primary: #e2e8f0;
    --text-secondary: #94a3b8;
    --border: #1e293b;
    --border-bright: rgba(59, 130, 246, 0.4);
    --radius: 12px;
    --font: 'Inter', system-ui, sans-serif;
    --mono: 'JetBrains Mono', monospace;
}

* { box-sizing: border-box; }

body, .gradio-container {
    background: var(--bg-primary) !important;
    font-family: var(--font) !important;
    color: var(--text-primary) !important;
}

/* App header */
.app-header {
    background: linear-gradient(135deg, #0d1b3e 0%, #0a0e1a 50%, #0d1b3e 100%);
    border-bottom: 1px solid rgba(59,130,246,0.3);
    padding: 32px 40px 28px;
    text-align: center;
    position: relative;
    overflow: hidden;
}
.app-header::before {
    content: '';
    position: absolute;
    top: -50%;
    left: 50%;
    transform: translateX(-50%);
    width: 600px;
    height: 200px;
    background: radial-gradient(ellipse, rgba(59,130,246,0.15) 0%, transparent 70%);
    pointer-events: none;
}
.app-title {
    font-size: 2.5rem;
    font-weight: 900;
    background: linear-gradient(135deg, #60a5fa, #a78bfa, #34d399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.02em;
    margin: 0;
}
.app-subtitle {
    color: var(--text-secondary);
    font-size: 1rem;
    margin-top: 8px;
    font-weight: 400;
}
.badge-row {
    display: flex;
    justify-content: center;
    gap: 10px;
    margin-top: 16px;
    flex-wrap: wrap;
}
.badge {
    background: rgba(59,130,246,0.15);
    border: 1px solid rgba(59,130,246,0.3);
    color: #93c5fd;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 500;
}

/* Cards */
.card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    transition: border-color 0.2s;
}
.card:hover { border-color: var(--border-bright); }

/* Score display */
.score-display {
    background: linear-gradient(135deg, #0d1b3e, #1a2235);
    border: 2px solid var(--border-bright);
    border-radius: 16px;
    padding: 24px;
    text-align: center;
}
.grade-letter {
    font-size: 5rem;
    font-weight: 900;
    line-height: 1;
    font-family: var(--font);
}
.grade-A { color: #22c55e; text-shadow: 0 0 30px rgba(34,197,94,0.5); }
.grade-B { color: #84cc16; text-shadow: 0 0 30px rgba(132,204,22,0.5); }
.grade-C { color: #eab308; text-shadow: 0 0 30px rgba(234,179,8,0.5); }
.grade-D { color: #f97316; text-shadow: 0 0 30px rgba(249,115,22,0.5); }
.grade-F { color: #ef4444; text-shadow: 0 0 30px rgba(239,68,68,0.5); }

/* Stat cards */
.stat-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 12px;
    margin: 16px 0;
}
.stat-card {
    background: var(--bg-card);
    border-radius: 10px;
    padding: 16px;
    text-align: center;
    border: 1px solid var(--border);
    transition: transform 0.2s, border-color 0.2s;
}
.stat-card:hover { transform: translateY(-2px); border-color: var(--border-bright); }
.stat-num { font-size: 2rem; font-weight: 700; line-height: 1; }
.stat-label { font-size: 0.75rem; color: var(--text-secondary); margin-top: 4px; }
.stat-err .stat-num  { color: var(--error); }
.stat-sec .stat-num  { color: var(--security); }
.stat-unused .stat-num { color: var(--success); }
.stat-perf .stat-num { color: var(--perf); }

/* Issue tables */
.issue-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
}
.issue-table th {
    background: rgba(15,23,42,0.8);
    color: var(--accent-bright);
    padding: 10px 14px;
    text-align: left;
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    border-bottom: 1px solid var(--border);
}
.issue-table td {
    padding: 10px 14px;
    border-bottom: 1px solid rgba(30,41,59,0.5);
    vertical-align: top;
    color: var(--text-primary);
}
.issue-table tr:hover td { background: rgba(255,255,255,0.02); }

/* Severity badges */
.sev-critical { background: #7f1d1d; color: #fca5a5; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
.sev-error    { background: #92400e; color: #fde68a; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
.sev-high     { background: #7c2d12; color: #fdba74; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
.sev-medium   { background: #78350f; color: #fcd34d; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
.sev-warning  { background: #713f12; color: #fde68a; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
.sev-perf     { background: #1e3a5f; color: #93c5fd; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
.sev-unused   { background: #14532d; color: #86efac; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }

/* Code snippets */
.code-mono { font-family: var(--mono); font-size: 0.82rem; color: #a5f3fc; background: rgba(0,0,0,0.4); padding: 2px 6px; border-radius: 4px; white-space: pre-wrap; word-break: break-all; }

/* Tabs */
.gr-tab-nav { background: var(--bg-secondary) !important; border-bottom: 1px solid var(--border) !important; }
.gr-tab-nav button { color: var(--text-secondary) !important; font-family: var(--font) !important; }
.gr-tab-nav button.selected { color: var(--accent-bright) !important; border-bottom-color: var(--accent) !important; }

/* Gradio overrides */
.gr-box, .gr-form { background: var(--bg-card) !important; border: 1px solid var(--border) !important; border-radius: var(--radius) !important; }
label { color: var(--text-secondary) !important; font-size: 0.85rem !important; }
.gr-button { font-family: var(--font) !important; border-radius: 8px !important; font-weight: 600 !important; }
.gr-button.primary { background: linear-gradient(135deg, #2563eb, #7c3aed) !important; border: none !important; }
.gr-button.secondary { background: var(--bg-card) !important; border: 1px solid var(--border-bright) !important; color: var(--accent-bright) !important; }
textarea, input { background: var(--bg-secondary) !important; color: var(--text-primary) !important; border: 1px solid var(--border) !important; font-family: var(--mono) !important; border-radius: 8px !important; }
.gr-samples { background: var(--bg-card) !important; }

/* Feature cards */
.feature-card {
    background: linear-gradient(135deg, #0d1b3e, #1a2235);
    border: 1px solid rgba(59,130,246,0.3);
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
}
.feature-title { color: #60a5fa; font-size: 1.1rem; font-weight: 700; margin-bottom: 8px; }
.feature-meta { display: flex; gap: 16px; font-size: 0.8rem; color: var(--text-secondary); margin-bottom: 12px; }
.feature-code { background: #0a0e1a; border: 1px solid rgba(59,130,246,0.2); border-radius: 8px; padding: 12px; font-family: var(--mono); font-size: 0.8rem; color: #a5f3fc; white-space: pre-wrap; overflow-x: auto; margin-top: 12px; }

/* Upload area */
.upload-zone { border: 2px dashed rgba(59,130,246,0.3) !important; border-radius: 12px !important; background: rgba(59,130,246,0.03) !important; }
.upload-zone:hover { border-color: rgba(59,130,246,0.6) !important; background: rgba(59,130,246,0.06) !important; }

/* Alert boxes */
.alert-critical { background: rgba(127,29,29,0.3); border: 1px solid #7f1d1d; border-radius: 8px; padding: 12px 16px; color: #fca5a5; margin-bottom: 16px; }
.alert-success  { background: rgba(20,83,45,0.3); border: 1px solid #14532d; border-radius: 8px; padding: 12px 16px; color: #86efac; margin-bottom: 16px; }

/* Progress bar */
.progress-container { background: rgba(59,130,246,0.1); border-radius: 999px; overflow: hidden; height: 6px; margin: 8px 0; }
.progress-bar { height: 100%; background: linear-gradient(90deg, #3b82f6, #8b5cf6); border-radius: 999px; transition: width 0.3s; }

/* Syntax highlight in results */
.hljs, pre { background: #0a0e1a !important; border-radius: 8px; border: 1px solid var(--border); }

/* Scrollbar */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #475569; }

/* Animations */
@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 20px rgba(59,130,246,0.1); }
    50% { box-shadow: 0 0 40px rgba(59,130,246,0.3); }
}
.analyzing { animation: pulse-glow 2s infinite; }

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}
.fade-in { animation: fadeIn 0.4s ease-out; }
"""

# ─── HTML Builders ────────────────────────────────────────────────────────────

def severity_badge(sev: str) -> str:
    cls_map = {
        "critical": "sev-critical", "error": "sev-error",
        "high": "sev-high", "medium": "sev-medium",
        "warning": "sev-warning", "performance": "sev-perf",
        "unused": "sev-unused", "low": "sev-unused"
    }
    cls = cls_map.get(sev, "sev-medium")
    return f'<span class="{cls}">{sev.upper()}</span>'


def build_errors_html(errors: list) -> str:
    if not errors:
        return '<div class="alert-success">✅ No errors detected! Your code looks clean.</div>'

    rows = ""
    for e in errors[:100]:
        sev = e.get("severity", "warning")
        snippet = e.get("code_snippet", "")
        snippet_html = f'<div class="code-mono" style="margin-top:4px">{snippet[:80]}</div>' if snippet else ""
        rows += f"""
        <tr>
          <td><code class="code-mono">{e.get('file','')}:{e.get('line','')}</code></td>
          <td>{severity_badge(sev)}</td>
          <td><strong style="color:#e2e8f0">{e.get('type','')}</strong><br>
              <span style="color:#94a3b8;font-size:0.82rem">{e.get('message','')}</span>
              {snippet_html}
          </td>
          <td style="color:#fca5a5;font-size:0.82rem">{e.get('cause','')[:150]}</td>
          <td style="color:#86efac;font-size:0.82rem">{e.get('fix','')[:200]}</td>
        </tr>"""

    return f"""
    <div style="overflow-x:auto">
      <table class="issue-table">
        <thead>
          <tr>
            <th>📍 Location</th>
            <th>Severity</th>
            <th>Issue</th>
            <th>Root Cause</th>
            <th>Recommended Fix</th>
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
      {f'<p style="color:#64748b;font-size:0.8rem;margin-top:8px">Showing {min(100,len(errors))} of {len(errors)} issues</p>' if len(errors)>100 else ''}
    </div>"""


def build_security_html(security: list) -> str:
    if not security:
        return '<div class="alert-success">✅ No security vulnerabilities found!</div>'

    critical = [s for s in security if s.get("severity") == "critical"]
    alert = ""
    if critical:
        alert = f'<div class="alert-critical">🚨 <strong>{len(critical)} CRITICAL</strong> security vulnerabilities found — fix these immediately before deployment!</div>'

    rows = ""
    for s in security[:50]:
        sev = s.get("severity", "medium")
        rows += f"""
        <tr>
          <td><code class="code-mono">{s.get('file','')}:{s.get('line','')}</code></td>
          <td>{severity_badge(sev)}</td>
          <td>
            <strong style="color:#c4b5fd">{s.get('title','')}</strong><br>
            <span style="color:#94a3b8;font-size:0.8rem">{s.get('description','')[:120]}</span>
          </td>
          <td><span style="color:#f97316;font-size:0.8rem">{s.get('owasp','')}</span><br>
              <span style="color:#64748b;font-size:0.75rem">{s.get('cwe','')}</span>
          </td>
          <td style="color:#fca5a5;font-size:0.8rem">{s.get('attack_scenario','')[:120]}</td>
          <td style="color:#86efac;font-size:0.8rem"><pre style="margin:0;padding:0;background:transparent;border:none;white-space:pre-wrap;font-size:0.78rem">{s.get('patch','')[:200]}</pre></td>
        </tr>"""

    return f"""
    {alert}
    <div style="overflow-x:auto">
      <table class="issue-table">
        <thead>
          <tr>
            <th>📍 Location</th>
            <th>Severity</th>
            <th>Vulnerability</th>
            <th>OWASP / CWE</th>
            <th>Attack Scenario</th>
            <th>Patch</th>
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
    </div>"""


def build_unused_html(unused: list) -> str:
    if not unused:
        return '<div class="alert-success">✅ No unused code detected! Zero dead code.</div>'

    rows = ""
    for u in unused[:80]:
        rows += f"""
        <tr>
          <td><code class="code-mono">{u.get('file','')}:{u.get('line','')}</code></td>
          <td>{severity_badge('unused')}<br><span style="color:#64748b;font-size:0.75rem">{u.get('type','')}</span></td>
          <td><code style="color:#a5f3fc;font-family:var(--mono)">{u.get('name','')}</code></td>
          <td style="color:#94a3b8;font-size:0.82rem">{u.get('message','')[:150]}</td>
          <td style="color:#fca5a5;font-size:0.82rem">{u.get('cause','')[:100]}</td>
          <td style="color:#4ade80;font-size:0.82rem">{u.get('savings','')}</td>
        </tr>"""

    return f"""
    <div style="overflow-x:auto">
      <table class="issue-table">
        <thead>
          <tr>
            <th>📍 Location</th>
            <th>Type</th>
            <th>Name</th>
            <th>Description</th>
            <th>Why Remove</th>
            <th>Savings</th>
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
    </div>"""


def build_performance_html(perf: list) -> str:
    if not perf:
        return '<div class="alert-success">✅ No major performance issues detected!</div>'

    rows = ""
    for p in perf[:50]:
        orig = p.get('original_code', '').strip()
        optim = p.get('optimized_code', '').strip()
        code_diff = ""
        if orig or optim:
            code_diff = f"""
            <td style="vertical-align:top">
              <div style="color:#fca5a5;font-size:0.75rem;margin-bottom:3px">❌ Before:</div>
              <pre style="background:#1a0a0a;border:1px solid #7f1d1d;border-radius:6px;padding:8px;font-size:0.75rem;color:#fca5a5;margin:0;overflow-x:auto">{orig[:200]}</pre>
              <div style="color:#86efac;font-size:0.75rem;margin:6px 0 3px">✅ After:</div>
              <pre style="background:#0a1a0a;border:1px solid #14532d;border-radius:6px;padding:8px;font-size:0.75rem;color:#86efac;margin:0;overflow-x:auto">{optim[:200]}</pre>
            </td>"""

        rows += f"""
        <tr>
          <td><code class="code-mono">{p.get('file','')}:{p.get('line','')}</code></td>
          <td>
            <strong style="color:#67e8f9">{p.get('title','')[:70]}</strong><br>
            <span class="sev-perf" style="font-size:0.7rem">{p.get('impact','')[:50]}</span>
          </td>
          <td style="color:#94a3b8;font-size:0.82rem">{p.get('cause','')[:150]}</td>
          {code_diff}
          <td style="color:#4ade80;font-weight:600;font-size:0.82rem">{p.get('speedup','')[:80]}</td>
        </tr>"""

    headers = '<th>📍 Location</th><th>Issue</th><th>Root Cause</th>'
    if any(p.get('original_code') for p in perf[:5]):
        headers += '<th>Before → After</th>'
    headers += '<th>⚡ Speedup</th>'

    return f"""
    <div style="overflow-x:auto">
      <table class="issue-table">
        <thead><tr>{headers}</tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>"""


def build_features_html(features: list) -> str:
    if not features:
        return '<div style="color:#94a3b8">No feature suggestions available</div>'

    priority_colors = {"HIGH": "#ef4444", "MEDIUM": "#f59e0b", "LOW": "#22c55e"}
    cards = ""
    for feature in features:
        pcolor = priority_colors.get(feature.get("priority", "MEDIUM"), "#f59e0b")
        benefits = ''.join(
            f'<span style="background:rgba(59,130,246,0.15);border:1px solid rgba(59,130,246,0.3);color:#93c5fd;padding:2px 10px;border-radius:999px;font-size:0.75rem;font-weight:500">{b}</span>'
            for b in feature.get("benefits", [])
        )
        scaffold = feature.get("code_scaffold", "")
        code_block = f'<div class="feature-code">{scaffold[:800]}</div>' if scaffold else ""
        rationale = feature.get("rationale", "")

        cards += f"""
        <div class="feature-card fade-in">
          <div class="feature-title">{feature.get('title','')}</div>
          <div class="feature-meta">
            <span>🎯 Priority: <strong style="color:{pcolor}">{feature.get('priority','')}</strong></span>
            <span>⏱️ Effort: {feature.get('effort','')}</span>
            <span>📈 Impact: {feature.get('impact','')}</span>
          </div>
          <p style="color:#94a3b8;font-size:0.9rem">{feature.get('description','')}</p>
          {f'<p style="color:#fcd34d;font-size:0.82rem;margin-top:8px">💡 Why: {rationale}</p>' if rationale else ''}
          {code_block}
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px">{benefits}</div>
        </div>"""

    return cards


def build_summary_html(results: dict, project_name: str) -> str:
    errors = results.get("errors", [])
    unused = results.get("unused", [])
    perf = results.get("performance", [])
    security = results.get("security", [])
    files_analyzed = results.get("files_analyzed", [])

    score, grade, comment = calculate_score(errors, unused, perf, security)
    grade_class = f"grade-{grade}"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Top issues
    critical_issues = [e for e in (errors + security) if e.get("severity") in ("critical", "error")]
    top_issues_html = ""
    for issue in critical_issues[:5]:
        top_issues_html += f"""
        <div style="background:rgba(239,68,68,0.07);border:1px solid rgba(239,68,68,0.2);border-radius:8px;padding:12px;margin-bottom:8px">
          <span class="code-mono">{issue.get('file','')}:{issue.get('line','')}</span>
          <span style="color:#fca5a5;margin-left:8px">→ {issue.get('message','') or issue.get('title','')}</span>
        </div>"""
    if not critical_issues:
        top_issues_html = '<div class="alert-success">✅ No critical issues found!</div>'

    # File list
    file_items = ''.join(
        f'<div style="color:#94a3b8;font-size:0.82rem;padding:3px 0"><code class="code-mono">📄 {f}</code></div>'
        for f in files_analyzed[:20]
    )
    extra = f'<div style="color:#64748b;font-size:0.8rem">... and {len(files_analyzed)-20} more files</div>' if len(files_analyzed) > 20 else ""

    return f"""
    <div style="display:grid;grid-template-columns:auto 1fr;gap:24px;align-items:start;margin-bottom:24px">
      <div class="score-display">
        <div class="{grade_class} grade-letter">{grade}</div>
        <div style="font-size:1.8rem;font-weight:700;color:#94a3b8;margin-top:4px">{score}/100</div>
        <div style="color:#64748b;font-size:0.85rem;margin-top:8px">{comment}</div>
        <div style="color:#475569;font-size:0.75rem;margin-top:8px">{timestamp}</div>
      </div>
      <div>
        <div class="stat-grid">
          <div class="stat-card stat-err">
            <div class="stat-num">{len(errors)}</div>
            <div class="stat-label">🐛 Errors</div>
          </div>
          <div class="stat-card stat-sec">
            <div class="stat-num">{len(security)}</div>
            <div class="stat-label">🔐 Security</div>
          </div>
          <div class="stat-card stat-unused">
            <div class="stat-num">{len(unused)}</div>
            <div class="stat-label">🗑️ Unused</div>
          </div>
          <div class="stat-card stat-perf">
            <div class="stat-num">{len(perf)}</div>
            <div class="stat-label">⚡ Perf</div>
          </div>
          <div class="stat-card" style="border-color:rgba(168,85,247,0.3)">
            <div class="stat-num" style="color:#a78bfa">{len(files_analyzed)}</div>
            <div class="stat-label">📁 Files</div>
          </div>
        </div>
        <div style="margin-top:8px">
          <div style="color:#94a3b8;font-size:0.8rem">Project: <strong style="color:#e2e8f0">{project_name}</strong></div>
          <div style="color:#475569;font-size:0.75rem;margin-top:4px">
            Critical Security: <span style="color:#ef4444">{sum(1 for s in security if s.get('severity')=='critical')}</span> 
            &nbsp;|&nbsp; High: <span style="color:#f97316">{sum(1 for s in security if s.get('severity')=='high')}</span>
          </div>
        </div>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">
      <div>
        <h3 style="color:#60a5fa;margin-bottom:12px;font-size:0.95rem">🚨 Top Critical Issues</h3>
        {top_issues_html}
      </div>
      <div>
        <h3 style="color:#60a5fa;margin-bottom:12px;font-size:0.95rem">📁 Files Analyzed</h3>
        <div style="max-height:250px;overflow-y:auto;background:rgba(0,0,0,0.2);border-radius:8px;padding:12px">
          {file_items}{extra}
        </div>
      </div>
    </div>"""


# ─── Analysis Function ────────────────────────────────────────────────────────

def run_analysis_ui(
    zip_file,
    folder_path_input,
    code_snippet,
    language_choice,
    project_name_input,
    progress=gr.Progress(track_tqdm=True)
):
    """Main analysis function — handles ZIP, folder path, or code snippet"""

    folder_path = (folder_path_input or "").strip()
    snippet     = (code_snippet or "").strip()

    if not zip_file and not folder_path and not snippet:
        gr.Warning("Please upload a ZIP, enter a folder path, or paste code")
        empty = '<div style="color:#64748b;padding:40px;text-align:center">Upload a ZIP / enter a folder path / paste code, then click <strong style="color:#60a5fa">Analyze Code</strong></div>'
        return empty, empty, empty, empty, empty, empty, None

    project_name = project_name_input.strip() or "My Project"

    def prog_callback(pct, msg):
        progress(pct / 100, desc=msg)

    try:
        progress(0.05, desc="Starting analysis...")
        results = None

        # ── Priority: ZIP > Folder > Snippet ──────────────────────────────────
        if zip_file:
            progress(0.08, desc="Reading ZIP archive...")
            results = analyze_zip_file(zip_file.name, progress_callback=prog_callback)

        elif folder_path:
            if not os.path.isdir(folder_path):
                error_html = f'<div class="alert-critical">❌ Folder not found: <code>{folder_path}</code><br>Make sure the path exists and is a directory.</div>'
                return error_html, error_html, error_html, error_html, error_html, error_html, None
            progress(0.08, desc=f"Scanning folder: {folder_path}...")
            results = analyze_folder(folder_path, progress_callback=prog_callback)
            if not project_name or project_name == "My Project":
                project_name = os.path.basename(folder_path.rstrip("/\\")) or "My Project"

        elif snippet:
            progress(0.30, desc="Analyzing code snippet...")
            ext_map = {
                "python": "py", "javascript": "js", "typescript": "ts",
                "java": "java", "c++": "cpp", "go": "go",
                "rust": "rs", "php": "php", "ruby": "rb"
            }
            lang = (language_choice or "python").lower()
            ext  = ext_map.get(lang, lang[:2])
            results = analyze_text_snippet(snippet, lang, f"snippet.{ext}")
            progress(0.90, desc="Generating report...")

        if not results or results.get("error"):
            err_msg = results.get("error", "Unknown error") if results else "Analysis failed"
            error_html = f'<div class="alert-critical">❌ {err_msg}</div>'
            return error_html, error_html, error_html, error_html, error_html, error_html, None

        progress(0.95, desc="Building report...")

        summary_html  = build_summary_html(results, project_name)
        errors_html   = build_errors_html(results.get("errors", []))
        security_html = build_security_html(results.get("security", []))
        unused_html   = build_unused_html(results.get("unused", []))
        perf_html     = build_performance_html(results.get("performance", []))
        features_html = build_features_html(results.get("features", []))

        # ── Generate downloadable PDF report ──────────────────────────────────
        safe_name  = re.sub(r'[^\w\-]', '_', project_name)[:30]
        timestamp  = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_path = os.path.join(
            tempfile.gettempdir(),
            f"CodeQuality_{safe_name}_{timestamp}.pdf"
        )
        generate_pdf_report(results, project_name, output_path=report_path)

        progress(1.0, desc="Done! Report ready to download ↓")
        return summary_html, errors_html, security_html, unused_html, perf_html, features_html, report_path

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        error_html = (
            f'<div class="alert-critical">❌ Analysis error: {str(e)}'
            f'<details><summary style="cursor:pointer;margin-top:8px">Show traceback</summary>'
            f'<pre style="font-size:0.75rem;color:#94a3b8;margin-top:8px">{tb}</pre></details></div>'
        )
        return error_html, error_html, error_html, error_html, error_html, error_html, None


def load_sample_demo(progress=gr.Progress()):
    """Load and analyze the built-in sample files"""
    sample_dir = os.path.join(os.path.dirname(__file__), "sample_code")

    if not os.path.exists(sample_dir):
        return (
            '<div class="alert-critical">Sample code directory not found</div>',
            "", "", "", "", "", None
        )

    # Run folder analysis directly on sample_code dir
    return run_analysis_ui(
        None,                    # zip_file
        sample_dir,              # folder_path  ← uses folder route
        "",                      # code_snippet
        "Python",                # language
        "Demo - Sample Code",   # project_name
        progress
    )


# ─── Gradio UI ────────────────────────────────────────────────────────────────

def create_ui():
    with gr.Blocks(
        css=CUSTOM_CSS,
        title="AI Code Quality Analyzer",
        theme=gr.themes.Base(
            primary_hue="blue",
            secondary_hue="violet",
            neutral_hue="slate",
            font=gr.themes.GoogleFont("Inter"),
            font_mono=gr.themes.GoogleFont("JetBrains Mono"),
        ).set(
            body_background_fill="#0a0e1a",
            body_text_color="#e2e8f0",
            block_background_fill="#1a2235",
            block_border_color="#1e293b",
            input_background_fill="#0f172a",
        )
    ) as demo:

        # ── Header ──
        gr.HTML("""
        <div class="app-header">
          <h1 class="app-title">🔍 AI Code Quality Analyzer</h1>
          <p class="app-subtitle">Upload any codebase → Get instant AI-powered analysis for Errors, Security, Performance & More</p>
          <div class="badge-row">
            <span class="badge">🐍 Python</span>
            <span class="badge">☕ Java</span>
            <span class="badge">⚡ JavaScript</span>
            <span class="badge">🦀 Rust</span>
            <span class="badge">🐹 Go</span>
            <span class="badge">🐘 PHP</span>
            <span class="badge">➕ C/C++</span>
            <span class="badge">💻 TypeScript</span>
            <span class="badge">+ More</span>
          </div>
        </div>
        """)

        # ── Input Section ──
        with gr.Row(equal_height=False):
            with gr.Column(scale=1):

                gr.HTML("""
                <div style="background:linear-gradient(135deg,#0d1b3e,#1a2235);border:1px solid rgba(59,130,246,0.3);border-radius:12px;padding:18px 20px 8px;margin-bottom:16px">
                  <h3 style="color:#60a5fa;margin:0 0 4px;font-size:1.05rem">📤 Input Your Code</h3>
                  <p style="color:#64748b;font-size:0.82rem;margin:0">Choose any one of the three options below — ZIP, folder, or paste</p>
                </div>
                """)

                project_name = gr.Textbox(
                    label="📝 Project Name  (used in the report title)",
                    value="",
                    max_lines=1
                )

                # ── Option 1: ZIP ──────────────────────────────────────────────
                gr.HTML("""
                <div style="display:flex;align-items:center;gap:10px;margin:14px 0 6px">
                  <div style="background:#1e3a8a;color:#93c5fd;font-weight:700;font-size:0.75rem;padding:3px 10px;border-radius:999px">OPTION 1</div>
                  <span style="color:#e2e8f0;font-weight:600">Upload a ZIP Archive</span>
                  <span style="color:#475569;font-size:0.8rem">— ZIP your entire project folder and upload here</span>
                </div>
                """)
                zip_upload = gr.File(
                    label="Drop ZIP file here or click to browse",
                    file_types=[".zip"],
                    file_count="single",
                    elem_classes=["upload-zone"]
                )

                # ── Option 2: Folder Path ──────────────────────────────────────
                gr.HTML("""
                <div style="display:flex;align-items:center;gap:10px;margin:16px 0 6px">
                  <div style="background:#4c1d95;color:#c4b5fd;font-weight:700;font-size:0.75rem;padding:3px 10px;border-radius:999px">OPTION 2</div>
                  <span style="color:#e2e8f0;font-weight:600">Enter a Project Folder Path</span>
                  <span style="color:#475569;font-size:0.8rem">— paste any local folder path directly</span>
                </div>
                """)
                folder_path_input = gr.Textbox(
                    label="📁 Project Folder Path  (e.g. C:\\Users\\you\\my_project  or  /home/you/project)",
                    value="",
                    max_lines=1,
                    elem_id="folder-path-box"
                )

                # ── Option 3: Paste Code ───────────────────────────────────────
                gr.HTML("""
                <div style="display:flex;align-items:center;gap:10px;margin:16px 0 6px">
                  <div style="background:#064e3b;color:#6ee7b7;font-weight:700;font-size:0.75rem;padding:3px 10px;border-radius:999px">OPTION 3</div>
                  <span style="color:#e2e8f0;font-weight:600">Paste a Code Snippet</span>
                  <span style="color:#475569;font-size:0.8rem">— for quick single-file checks</span>
                </div>
                """)
                language_select = gr.Dropdown(
                    choices=["Python", "JavaScript", "TypeScript", "Java", "C++", "Go", "Rust", "PHP", "Ruby"],
                    value="Python",
                    label="Language",
                )
                code_input = gr.Code(
                    label="Code",
                    language="python",
                    lines=10,
                    value="# Paste your code here...\n\nimport hashlib, requests\n\npassword = 'hunter2'  # Hardcoded!\n\ndef hash_password(pwd):\n    return hashlib.md5(pwd.encode()).hexdigest()  # MD5 is insecure!",
                )

                with gr.Row():
                    analyze_btn = gr.Button(
                        "🚀 Analyze Code",
                        variant="primary",
                        size="lg",
                    )
                    demo_btn = gr.Button(
                        "🎯 Run Demo",
                        variant="secondary",
                        size="lg",
                    )

                gr.HTML("""
                <div style="border:1px dashed #334155;border-radius:8px;padding:10px 14px;margin-top:10px;font-size:0.8rem;color:#64748b">
                  ℹ️ <strong style="color:#94a3b8">Priority:</strong> If multiple inputs are filled, 
                  <strong style="color:#93c5fd">ZIP</strong> takes priority over 
                  <strong style="color:#c4b5fd">Folder Path</strong> over 
                  <strong style="color:#6ee7b7">Code Snippet</strong>.
                </div>
                """)

        # ── Results Section ──
        gr.HTML('<hr style="border:1px solid #1e293b;margin:8px 0">')
        gr.HTML('<h2 style="color:#60a5fa;padding:0 0 16px">📊 Analysis Results</h2>')

        with gr.Tabs() as tabs:
            with gr.TabItem("📋 Summary"):
                summary_out = gr.HTML(
                    value='<div style="color:#475569;padding:60px;text-align:center;font-size:1.1rem">Upload a ZIP file or paste code, then click <strong style="color:#60a5fa">Analyze Code</strong> to begin</div>'
                )

            with gr.TabItem("🐛 Errors"):
                errors_out = gr.HTML(
                    value='<div style="color:#475569;padding:40px;text-align:center">Analysis results will appear here</div>'
                )

            with gr.TabItem("🔐 Security"):
                security_out = gr.HTML(
                    value='<div style="color:#475569;padding:40px;text-align:center">Security scan results will appear here</div>'
                )

            with gr.TabItem("🗑️ Unused Code"):
                unused_out = gr.HTML(
                    value='<div style="color:#475569;padding:40px;text-align:center">Dead code detection results will appear here</div>'
                )

            with gr.TabItem("⚡ Performance"):
                perf_out = gr.HTML(
                    value='<div style="color:#475569;padding:40px;text-align:center">Performance analysis will appear here</div>'
                )

            with gr.TabItem("✨ New Features"):
                features_out = gr.HTML(
                    value='<div style="color:#475569;padding:40px;text-align:center">Feature suggestions will appear here</div>'
                )

        # ── Download Report Section ──────────────────────────────────────────
        gr.HTML("""
        <div style="background:linear-gradient(135deg,#0d2818,#1a2a1a);border:2px solid rgba(34,197,94,0.4);
                    border-radius:14px;padding:24px 28px;margin:20px 0">
          <div style="display:flex;align-items:flex-start;gap:16px;flex-wrap:wrap">
            <div style="font-size:2.5rem;line-height:1">📄</div>
            <div style="flex:1;min-width:250px">
              <h3 style="color:#4ade80;margin:0 0 6px;font-size:1.1rem">Download Full PDF Report</h3>
              <p style="color:#94a3b8;font-size:0.88rem;margin:0 0 12px">
                After analysis completes, a <strong style="color:#e2e8f0">PDF report file</strong> is generated 
                automatically. It is <em>human-readable</em>, opens in any PDF viewer, and contains <em>every</em> issue found — organized into clearly labelled pages:
              </p>
              <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px">
                <span style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.3);color:#fca5a5;padding:3px 10px;border-radius:999px;font-size:0.78rem">🐛 All Errors &amp; Fixes</span>
                <span style="background:rgba(168,85,247,0.15);border:1px solid rgba(168,85,247,0.3);color:#d8b4fe;padding:3px 10px;border-radius:999px;font-size:0.78rem">🔐 Security Vulnerabilities (OWASP)</span>
                <span style="background:rgba(22,197,94,0.15);border:1px solid rgba(22,197,94,0.3);color:#86efac;padding:3px 10px;border-radius:999px;font-size:0.78rem">🗑️ Unused / Dead Code</span>
                <span style="background:rgba(6,182,212,0.15);border:1px solid rgba(6,182,212,0.3);color:#67e8f9;padding:3px 10px;border-radius:999px;font-size:0.78rem">⚡ Performance Issues</span>
                <span style="background:rgba(59,130,246,0.15);border:1px solid rgba(59,130,246,0.3);color:#93c5fd;padding:3px 10px;border-radius:999px;font-size:0.78rem">✨ Feature Suggestions + Code</span>
                <span style="background:rgba(234,179,8,0.15);border:1px solid rgba(234,179,8,0.3);color:#fde68a;padding:3px 10px;border-radius:999px;font-size:0.78rem">📊 Grade A–F Summary</span>
              </div>
              <p style="color:#64748b;font-size:0.8rem;margin:0">
                💡 <strong style="color:#94a3b8">How to open:</strong> The download widget below will appear after analysis — 
                click it to save the <strong style="color:#4ade80">.pdf</strong> file. Open with any PDF reader (Adobe, Chrome, Edge, Preview). Print-ready, shareable, offline!
              </p>
            </div>
          </div>
        </div>
        """)

        with gr.Row():
            with gr.Column(scale=1):
                report_download = gr.File(
                    label="⬇️  Click to download your PDF Report  (appears automatically after analysis)",
                    interactive=False,
                    elem_id="report-download-widget"
                )

        # ── How It Works ──
        gr.HTML("""
        <div style="background:#1a2235;border:1px solid #1e293b;border-radius:12px;padding:24px;margin-top:16px">
          <h3 style="color:#60a5fa;margin-bottom:16px">⚙️ How It Works</h3>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px">
            <div style="text-align:center;padding:16px">
              <div style="font-size:2rem;margin-bottom:8px">📦</div>
              <div style="color:#e2e8f0;font-weight:600;margin-bottom:4px">1. Input</div>
              <div style="color:#64748b;font-size:0.83rem">Upload a <strong style="color:#93c5fd">ZIP</strong>, paste a <strong style="color:#c4b5fd">folder path</strong>, or drop in a <strong style="color:#6ee7b7">code snippet</strong></div>
            </div>
            <div style="text-align:center;padding:16px">
              <div style="font-size:2rem;margin-bottom:8px">🔍</div>
              <div style="color:#e2e8f0;font-weight:600;margin-bottom:4px">2. Parse</div>
              <div style="color:#64748b;font-size:0.83rem">AST + 50+ pattern rules across every source file detected</div>
            </div>
            <div style="text-align:center;padding:16px">
              <div style="font-size:2rem;margin-bottom:8px">🧠</div>
              <div style="color:#e2e8f0;font-weight:600;margin-bottom:4px">3. Analyze</div>
              <div style="color:#64748b;font-size:0.83rem">Errors, OWASP security, performance, dead code — all 6 categories</div>
            </div>
            <div style="text-align:center;padding:16px">
              <div style="font-size:2rem;margin-bottom:8px">📊</div>
              <div style="color:#e2e8f0;font-weight:600;margin-bottom:4px">4. Report</div>
              <div style="color:#64748b;font-size:0.83rem">Grade A–F shown in UI + full HTML report file ready to download</div>
            </div>
            <div style="text-align:center;padding:16px">
              <div style="font-size:2rem;margin-bottom:8px">📄</div>
              <div style="color:#e2e8f0;font-weight:600;margin-bottom:4px">5. Download</div>
              <div style="color:#64748b;font-size:0.83rem">Click the <strong style="color:#4ade80">Download Report</strong> widget — open in browser, share, or print as PDF</div>
            </div>
          </div>
        </div>
        """)

        # ── Footer ──
        gr.HTML("""
        <div style="text-align:center;padding:20px;color:#334155;font-size:0.8rem;margin-top:16px">
          🔍 AI Code Quality Analyzer — Fully Offline • Multi-Language • Portfolio Ready<br>
          <span style="color:#1e3a5f">Supports: Python • JavaScript • TypeScript • Java • C++ • Go • Rust • PHP • Ruby • and more</span>
        </div>
        """)

        # ── Language selector updates code syntax ──
        def update_language(lang):
            lang_map = {
                "Python": "python", "JavaScript": "javascript",
                "TypeScript": "typescript", "Java": "java",
                "C++": "cpp", "Go": "go", "Rust": "rust",
                "PHP": "php", "Ruby": "ruby"
            }
            return gr.Code(language=lang_map.get(lang, "python"))

        language_select.change(
            fn=update_language,
            inputs=[language_select],
            outputs=[code_input]
        )

        # ── Analyze button — now includes folder_path_input ──
        analyze_btn.click(
            fn=run_analysis_ui,
            inputs=[
                zip_upload,
                folder_path_input,
                code_input,
                language_select,
                project_name,
            ],
            outputs=[
                summary_out, errors_out, security_out,
                unused_out, perf_out, features_out,
                report_download
            ],
            show_progress="full"
        )

        # ── Demo button ──
        demo_btn.click(
            fn=load_sample_demo,
            inputs=[],
            outputs=[
                summary_out, errors_out, security_out,
                unused_out, perf_out, features_out,
                report_download
            ],
            show_progress="full"
        )

    return demo


# ─── Entry Point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  🔍 AI Code Quality Analyzer & Optimizer")
    print("=" * 60)
    print("  Open: http://127.0.0.1:7860")
    print("  Inputs: ZIP file  |  Folder path  |  Code snippet")
    print("  Output: 6-tab analysis + downloadable HTML report")
    print("=" * 60)

    demo = create_ui()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True,
    )
