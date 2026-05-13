"""
Core Analyzer Orchestrator
Coordinates all analysis modules and handles file extraction/routing.
"""

import os
import re
import zipfile
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Tuple, Any

from analyzers.error_analyzer import detect_errors_in_file
from analyzers.unused_code_analyzer import detect_unused_for_language, detect_duplicate_code
from analyzers.performance_analyzer import analyze_performance
from analyzers.security_analyzer import analyze_security, generate_security_report
from analyzers.feature_suggester import suggest_features
from analyzers.report_generator import calculate_score, generate_html_report, generate_text_summary


# Language detection by file extension
LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".h": "cpp",
    ".go": "go",
    ".rs": "rust",
    ".php": "php",
    ".rb": "ruby",
    ".swift": "swift",
    ".kt": "kotlin",
    ".cs": "csharp",
    ".scala": "scala",
    ".r": "r",
    ".sh": "shell",
    ".bash": "shell",
}

# Files/dirs to skip
IGNORE_PATTERNS = {
    '__pycache__', '.git', 'node_modules', '.venv', 'venv',
    'env', '.env', 'dist', 'build', '.pytest_cache', 
    'coverage', '.tox', 'eggs', '.eggs', '.mypy_cache',
    'target', 'bin', 'obj', 'vendor', 'bower_components',
    '.idea', '.vscode', '__MACOSX'
}

MAX_FILE_SIZE = 500_000  # 500KB per file
MAX_FILES = 100
MAX_TOTAL_SIZE = 10_000_000  # 10MB total


def detect_language(filepath: str) -> str:
    """Detect programming language from file extension"""
    ext = Path(filepath).suffix.lower()
    return LANGUAGE_MAP.get(ext, "unknown")


def should_skip_path(path: str) -> bool:
    """Check if a path should be skipped"""
    parts = Path(path).parts
    return any(part in IGNORE_PATTERNS for part in parts)


def extract_zip(zip_path: str) -> Tuple[str, List[str]]:
    """Extract ZIP file and return temp dir + list of files"""
    temp_dir = tempfile.mkdtemp(prefix="cqa_")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            # Security: check for zip slip
            for name in zf.namelist():
                target = os.path.realpath(os.path.join(temp_dir, name))
                if not target.startswith(os.path.realpath(temp_dir)):
                    continue  # Skip zip slip attempts
            zf.extractall(temp_dir)
    except zipfile.BadZipFile:
        return temp_dir, []

    files = []
    for root, dirs, filenames in os.walk(temp_dir):
        # Skip ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORE_PATTERNS]
        for fname in filenames:
            full_path = os.path.join(root, fname)
            rel_path = os.path.relpath(full_path, temp_dir)
            if not should_skip_path(rel_path):
                files.append(full_path)

    return temp_dir, files


def load_files(file_paths: List[str], base_dir: str = "") -> Dict[str, str]:
    """Load file contents, filtering by size and language support"""
    files_content = {}
    total_size = 0

    for fp in file_paths[:MAX_FILES]:
        lang = detect_language(fp)
        if lang == "unknown":
            continue

        try:
            size = os.path.getsize(fp)
            if size > MAX_FILE_SIZE or total_size + size > MAX_TOTAL_SIZE:
                continue
            total_size += size

            with open(fp, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()

            # Use relative path as key if base_dir provided
            if base_dir:
                key = os.path.relpath(fp, base_dir)
            else:
                key = fp

            files_content[key] = content
        except (IOError, OSError):
            continue

    return files_content


def run_analysis(files_content: Dict[str, str], progress_callback=None) -> Dict[str, Any]:
    """
    Main analysis pipeline.
    Returns dict with all analysis results.
    """
    all_errors = []
    all_unused = []
    all_perf = []
    all_security = []
    files_analyzed = list(files_content.keys())
    total = len(files_content)

    if total == 0:
        return {
            "error": "No supported source files found in the uploaded archive.",
            "files_analyzed": [],
            "errors": [],
            "unused": [],
            "performance": [],
            "security": [],
            "features": []
        }

    for i, (filepath, code) in enumerate(files_content.items()):
        if progress_callback:
            pct = int((i / total) * 80)
            progress_callback(pct, f"Analyzing {os.path.basename(filepath)}...")

        language = detect_language(filepath)
        filename = os.path.basename(filepath)

        # Run each analyzer
        try:
            errors = detect_errors_in_file(filepath, code, language)
            all_errors.extend(errors)
        except Exception as e:
            pass

        try:
            unused = detect_unused_for_language(code, filename, language)
            all_unused.extend(unused)
        except Exception as e:
            pass

        try:
            perf = analyze_performance(code, filepath, language)
            all_perf.extend(perf)
        except Exception as e:
            pass

        try:
            security = analyze_security(code, filepath, language)
            all_security.extend(security)
        except Exception as e:
            pass

    # Cross-file analysis
    if progress_callback:
        progress_callback(85, "Running cross-file duplicate detection...")

    try:
        dupes = detect_duplicate_code(files_content)
        all_unused.extend(dupes)
    except:
        pass

    # Feature suggestions
    if progress_callback:
        progress_callback(92, "Generating feature suggestions...")

    try:
        features = suggest_features(files_content)
    except:
        features = []

    if progress_callback:
        progress_callback(100, "Analysis complete!")

    # Deduplicate issues (same file + line + type)
    def deduplicate(issues):
        seen = set()
        unique = []
        for issue in issues:
            key = (issue.get('file',''), issue.get('line',0), issue.get('type',''), issue.get('message','')[:50])
            if key not in seen:
                seen.add(key)
                unique.append(issue)
        return unique

    return {
        "files_analyzed": files_analyzed,
        "errors": deduplicate(all_errors),
        "unused": deduplicate(all_unused),
        "performance": deduplicate(all_perf),
        "security": deduplicate(all_security),
        "features": features,
    }


def analyze_zip_file(zip_path: str, progress_callback=None) -> Dict[str, Any]:
    """Full pipeline: extract ZIP → analyze → return results"""
    temp_dir = None
    try:
        if progress_callback:
            progress_callback(5, "Extracting archive...")

        temp_dir, file_list = extract_zip(zip_path)

        if progress_callback:
            progress_callback(15, f"Found {len(file_list)} files, loading supported ones...")

        files_content = load_files(file_list, base_dir=temp_dir)

        if progress_callback:
            progress_callback(20, f"Analyzing {len(files_content)} source files...")

        results = run_analysis(files_content, progress_callback=progress_callback)
        return results

    finally:
        if temp_dir and os.path.exists(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)


def analyze_text_snippet(code: str, language: str, filename: str = "snippet") -> Dict[str, Any]:
    """Analyze a single code snippet"""
    files_content = {filename: code}
    results = run_analysis(files_content)
    return results


def analyze_folder(folder_path: str, progress_callback=None) -> Dict[str, Any]:
    """Analyze an entire folder"""
    file_list = []
    for root, dirs, filenames in os.walk(folder_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_PATTERNS]
        for fname in filenames:
            file_list.append(os.path.join(root, fname))

    if progress_callback:
        progress_callback(15, f"Found {len(file_list)} files...")

    files_content = load_files(file_list, base_dir=folder_path)

    if progress_callback:
        progress_callback(20, f"Analyzing {len(files_content)} source files...")

    return run_analysis(files_content, progress_callback=progress_callback)
