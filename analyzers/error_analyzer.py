"""
Error Analyzer Module
Detects syntax errors, runtime errors, type errors, and logic issues
across multiple programming languages.
"""

import ast
import re
import os
from pathlib import Path
from typing import List, Dict, Any

# Language-specific error patterns
ERROR_PATTERNS = {
    "python": [
        (r"except\s*:", "Bare except clause - catches ALL exceptions including SystemExit", "Use specific exception types: except (ValueError, TypeError):", "warning"),
        (r"eval\s*\(", "Use of eval() - dangerous and slow", "Replace with ast.literal_eval() or safer alternatives", "error"),
        (r"exec\s*\(", "Use of exec() - security risk and hard to debug", "Refactor to use importlib or specific function calls", "error"),
        (r"import\s+\*", "Wildcard import pollutes namespace", "Use explicit imports: from module import SpecificClass", "warning"),
        (r"print\s+['\"]", "Python 2 style print statement", "Use print() function: print('message')", "error"),
        (r"==\s*None", "Comparison to None using ==", "Use 'is None' for None comparisons", "warning"),
        (r"!=\s*None", "Comparison to None using !=", "Use 'is not None' for None comparisons", "warning"),
        (r"l\s*=\s*\[\][\s\S]*?for\s+\w+\s+in[\s\S]*?l\.append", "Manual list building with append in loop", "Use list comprehension: result = [item for item in iterable]", "performance"),
        (r"except\s+Exception\s+as\s+e:\s*\n\s*pass", "Silently swallowing exceptions", "Log the exception: logger.error(f'Error occurred: {e}')", "error"),
        (r"open\s*\([^)]+\)(?!\s*(as|\.))", "File opened without context manager", "Use 'with open(file) as f:' to ensure proper file closing", "warning"),
    ],
    "javascript": [
        (r"var\s+\w+", "Using 'var' - has function scope issues and hoisting", "Use 'const' or 'let' with block scoping", "warning"),
        (r"==(?!=)", "Loose equality (==) - type coercion issues", "Use strict equality (===) to avoid unexpected type coercion", "warning"),
        (r"!=(?!=)", "Loose inequality (!=) - type coercion issues", "Use strict inequality (!==)", "warning"),
        (r"eval\s*\(", "Use of eval() - XSS vulnerability and performance issue", "Refactor to eliminate eval() usage", "error"),
        (r"document\.write\s*\(", "document.write() - overwrites page on load", "Use DOM manipulation: document.getElementById().innerHTML", "error"),
        (r"innerHTML\s*=\s*[^`'\"]", "Direct innerHTML assignment - XSS risk", "Sanitize input or use textContent/createElement", "security"),
        (r"\.catch\s*\(\s*\)", "Empty .catch() - swallows errors silently", "Add error handling: .catch(err => console.error(err))", "error"),
        (r"setTimeout\s*\(\s*['\"]", "setTimeout with string argument - eval() internally", "Pass a function reference instead of a string", "error"),
        (r"new\s+Array\s*\(\d+\)", "new Array(n) - confusing constructor", "Use Array.from({length: n}) or array literal []", "warning"),
    ],
    "java": [
        (r"catch\s*\(\s*Exception\s+\w+\s*\)\s*\{[^}]*\}", "Catching generic Exception - too broad", "Catch specific exceptions: catch (IOException e)", "warning"),
        (r"System\.out\.println", "Using System.out.println in production code", "Use a proper logging framework (SLF4J, Log4j)", "warning"),
        (r"\.equals\s*\(\s*null\s*\)", "Using .equals(null) - NullPointerException risk", "Use == null or Objects.isNull()", "error"),
        (r"new\s+\w+\s*\(\s*\)\s*;\s*//.*TODO", "TODO comment on new object - incomplete implementation", "Complete the implementation before shipping", "warning"),
        (r"@SuppressWarnings\(\"unchecked\"\)", "Suppressing unchecked warnings - type safety bypassed", "Fix the underlying type safety issue properly", "warning"),
    ],
    "cpp": [
        (r"gets\s*\(", "gets() - buffer overflow vulnerability (CVE danger)", "Use fgets() with size limit: fgets(buf, sizeof(buf), stdin)", "error"),
        (r"strcpy\s*\(", "strcpy() - buffer overflow risk", "Use strncpy() or std::string", "error"),
        (r"sprintf\s*\(", "sprintf() - buffer overflow risk", "Use snprintf() with explicit size limit", "error"),
        (r"malloc\s*\([^;]+\);(?!\s*(if|NULL))", "malloc() without NULL check", "Always check: if (ptr == NULL) { handle_error(); }", "error"),
        (r"delete\s+\w+;\s*\n(?!.*\w+\s*=\s*nullptr)", "delete without nullifying pointer - use-after-free risk", "Set pointer to nullptr after delete", "error"),
        (r"using\s+namespace\s+std;", "Using entire std namespace in header", "Use specific: std::cout, std::string etc.", "warning"),
    ],
    "go": [
        (r"_\s*=\s*\w+\.Error\(\)", "Ignoring error return value", "Handle the error: if err != nil { return err }", "error"),
        (r"fmt\.Println\(err\)", "Printing errors without proper handling", "Use log.Fatal(err) or return/wrap the error", "warning"),
        (r"panic\s*\(", "Using panic() for error handling", "Return errors instead: return nil, fmt.Errorf('...')", "warning"),
        (r"var\s+wg\s+sync\.WaitGroup\s*\n(?!.*defer)", "WaitGroup without defer wg.Done()", "Use defer wg.Done() to prevent goroutine leaks", "error"),
    ],
    "php": [
        (r"mysql_connect\s*\(", "Using deprecated mysql_* functions", "Use PDO or MySQLi with prepared statements", "error"),
        (r"\$_GET\[|\$_POST\[|\$_REQUEST\[", "Using unsanitized user input directly", "Sanitize input: filter_input(INPUT_GET, 'param', FILTER_SANITIZE_STRING)", "security"),
        (r"echo\s+\$_", "Echoing user input directly - XSS vulnerability", "Use htmlspecialchars(): echo htmlspecialchars($_GET['param'])", "error"),
        (r"eval\s*\(", "eval() usage - severe security risk", "Refactor to eliminate eval() entirely", "error"),
        (r"md5\s*\(.*password", "MD5 for password hashing - cryptographically broken", "Use password_hash() with PASSWORD_BCRYPT", "error"),
    ],
    "rust": [
        (r"unwrap\s*\(\s*\)", "Excessive .unwrap() - will panic on None/Err", "Use ? operator or proper error handling with match/if let", "warning"),
        (r"unsafe\s*\{", "Unsafe block - bypasses Rust's safety guarantees", "Minimize unsafe code and document safety invariants", "warning"),
        (r"\.clone\s*\(\s*\).*\.clone\s*\(\s*\)", "Multiple sequential clones - performance issue", "Consider using references or Rc<T>/Arc<T>", "performance"),
    ],
}


def analyze_python_ast(code: str, filename: str) -> List[Dict[str, Any]]:
    """Deep AST-based analysis for Python files"""
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [{
            "file": filename,
            "line": e.lineno or 1,
            "col": e.offset or 0,
            "type": "SyntaxError",
            "severity": "error",
            "message": str(e.msg),
            "cause": f"Python parser cannot understand this code: {e.text.strip() if e.text else 'unknown'}",
            "fix": "Check the syntax around the indicated line. Common causes: missing colons, unmatched brackets, invalid indentation"
        }]

    # Detect unused variables (simplified)
    assigned_vars = set()
    used_vars = set()

    for node in ast.walk(tree):
        # Detect mutable default arguments
        if isinstance(node, ast.FunctionDef):
            for default in node.args.defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    issues.append({
                        "file": filename,
                        "line": node.lineno,
                        "col": node.col_offset,
                        "type": "MutableDefault",
                        "severity": "error",
                        "message": f"Mutable default argument in function '{node.name}'",
                        "cause": "Default argument is evaluated once at definition time, not each call",
                        "fix": f"Use None as default and set inside function:\ndef {node.name}(param=None):\n    if param is None: param = []"
                    })

        # Detect nested loops (O(n²) complexity indicator)
        if isinstance(node, (ast.For, ast.While)):
            for child in ast.walk(node):
                if child is not node and isinstance(child, (ast.For, ast.While)):
                    issues.append({
                        "file": filename,
                        "line": node.lineno,
                        "col": node.col_offset,
                        "type": "NestedLoop",
                        "severity": "performance",
                        "message": "Nested loop detected - potential O(n²) or worse complexity",
                        "cause": "Nested iteration over collections significantly degrades performance at scale",
                        "fix": "Consider using hash sets/dicts for O(1) lookups, or vectorized operations (numpy/pandas)"
                    })
                    break

        # Detect string concatenation in loops
        if isinstance(node, (ast.For, ast.While)):
            for child in ast.walk(node):
                if isinstance(child, ast.AugAssign) and isinstance(child.op, ast.Add):
                    if isinstance(child.target, ast.Name):
                        issues.append({
                            "file": filename,
                            "line": child.lineno,
                            "col": child.col_offset,
                            "type": "StringConcatInLoop",
                            "severity": "performance",
                            "message": f"String concatenation with += inside loop",
                            "cause": "Creates a new string object each iteration - O(n²) memory and time",
                            "fix": "Collect strings in a list and join at end:\nparts = []\nfor item in items:\n    parts.append(str(item))\nresult = ''.join(parts)"
                        })

        # Detect too many function arguments
        if isinstance(node, ast.FunctionDef):
            if len(node.args.args) > 7:
                issues.append({
                    "file": filename,
                    "line": node.lineno,
                    "col": node.col_offset,
                    "type": "TooManyArgs",
                    "severity": "warning",
                    "message": f"Function '{node.name}' has {len(node.args.args)} parameters",
                    "cause": "Functions with many parameters are hard to call correctly and test",
                    "fix": "Group related parameters into a dataclass or dict:\n@dataclass\nclass Config:\n    ..."
                })

        # Detect functions that are too long
        if isinstance(node, ast.FunctionDef):
            end_line = getattr(node, 'end_lineno', node.lineno + 20)
            func_length = end_line - node.lineno
            if func_length > 50:
                issues.append({
                    "file": filename,
                    "line": node.lineno,
                    "col": node.col_offset,
                    "type": "LongFunction",
                    "severity": "warning",
                    "message": f"Function '{node.name}' is {func_length} lines long",
                    "cause": "Long functions are hard to test, understand, and maintain",
                    "fix": "Break into smaller, focused functions following Single Responsibility Principle"
                })

    return issues


def detect_errors_in_file(filepath: str, code: str, language: str) -> List[Dict[str, Any]]:
    """Detect errors in a single file using pattern matching + AST analysis"""
    issues = []
    lines = code.split('\n')
    filename = os.path.basename(filepath)

    # Pattern-based detection
    patterns = ERROR_PATTERNS.get(language, [])
    for pattern, message, fix, severity in patterns:
        for i, line in enumerate(lines, 1):
            if re.search(pattern, line):
                # Determine cause
                cause_map = {
                    "error": "This is a known bug/error pattern that will cause failures at runtime",
                    "warning": "This is a code quality issue that may cause subtle bugs or maintainability problems",
                    "performance": "This pattern causes significant performance degradation",
                    "security": "This is a known security vulnerability (OWASP / CVE referenced)"
                }
                issues.append({
                    "file": filename,
                    "line": i,
                    "col": len(line) - len(line.lstrip()),
                    "type": "PatternMatch",
                    "severity": severity,
                    "message": message,
                    "cause": cause_map.get(severity, "Known issue pattern"),
                    "fix": fix,
                    "code_snippet": line.strip()
                })

    # Python-specific deep analysis
    if language == "python":
        ast_issues = analyze_python_ast(code, filename)
        issues.extend(ast_issues)

    # Universal checks (any language)
    issues.extend(check_universal_patterns(code, filename, lines))

    return issues


def check_universal_patterns(code: str, filename: str, lines: List[str]) -> List[Dict[str, Any]]:
    """Language-agnostic code quality checks"""
    issues = []

    # Check for TODO/FIXME/HACK comments
    for i, line in enumerate(lines, 1):
        stripped = line.strip().lower()
        if any(marker in stripped for marker in ['todo', 'fixme', 'hack', 'xxx', 'bug']):
            tag = next(m for m in ['TODO', 'FIXME', 'HACK', 'XXX', 'BUG'] if m.lower() in stripped)
            issues.append({
                "file": filename,
                "line": i,
                "col": 0,
                "type": "UnresolvedMarker",
                "severity": "warning",
                "message": f"{tag} comment found - likely unfinished code",
                "cause": "Developer-marked issue that was never resolved",
                "fix": "Resolve the TODO/FIXME before shipping to production",
                "code_snippet": line.strip()
            })

    # Check for hardcoded secrets/passwords
    secret_patterns = [
        (r'password\s*=\s*["\'][^"\']+["\']', "Hardcoded password"),
        (r'api_key\s*=\s*["\'][^"\']+["\']', "Hardcoded API key"),
        (r'secret\s*=\s*["\'][^"\']+["\']', "Hardcoded secret"),
        (r'token\s*=\s*["\'][A-Za-z0-9+/=]{20,}["\']', "Hardcoded token"),
        (r'-----BEGIN\s+(RSA\s+)?PRIVATE KEY-----', "Private key in source code"),
    ]
    for pattern, msg in secret_patterns:
        for i, line in enumerate(lines, 1):
            if re.search(pattern, line, re.IGNORECASE):
                issues.append({
                    "file": filename,
                    "line": i,
                    "col": 0,
                    "type": "HardcodedSecret",
                    "severity": "error",
                    "message": f"🔐 {msg} detected",
                    "cause": "Credentials in source code can be exposed via version control, logs, or error messages",
                    "fix": "Use environment variables or a secrets manager:\nimport os\npassword = os.getenv('DB_PASSWORD')",
                    "code_snippet": re.sub(r'=\s*["\'][^"\']+["\']', '= "***REDACTED***"', line.strip())
                })

    # Check for very long lines
    for i, line in enumerate(lines, 1):
        if len(line) > 120 and not line.strip().startswith('#'):
            issues.append({
                "file": filename,
                "line": i,
                "col": 120,
                "type": "LongLine",
                "severity": "warning",
                "message": f"Line is {len(line)} characters (limit: 120)",
                "cause": "Long lines are hard to read and review, especially in split-screen editors",
                "fix": "Break into multiple lines using line continuation or intermediate variables",
                "code_snippet": line[:80] + "..."
            })

    return issues
