"""
Unused Code Analyzer
Detects dead code, unused imports, variables, functions,
commented-out code blocks, and unreachable code paths.
"""

import ast
import re
import os
from typing import List, Dict, Any, Set, Tuple


class PythonUnusedAnalyzer(ast.NodeVisitor):
    """AST visitor that tracks imports, definitions, and usages"""

    def __init__(self):
        self.imports: Dict[str, int] = {}       # name -> line number
        self.definitions: Dict[str, int] = {}    # name -> line number
        self.usages: Set[str] = set()
        self.function_defs: Dict[str, Tuple[int, int]] = {}  # name -> (start, end)
        self.class_defs: Dict[str, int] = {}
        self.current_scope = []

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name.split('.')[0]
            self.imports[name] = node.lineno
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name == '*':
                continue
            name = alias.asname if alias.asname else alias.name
            self.imports[name] = node.lineno
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        if not node.name.startswith('_'):  # skip private/dunder
            self.function_defs[node.name] = (
                node.lineno,
                getattr(node, 'end_lineno', node.lineno + 10)
            )
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node)

    def visit_ClassDef(self, node):
        self.class_defs[node.name] = node.lineno
        self.generic_visit(node)

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.definitions[target.id] = node.lineno
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.usages.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name):
            self.usages.add(node.value.id)
        self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            self.usages.add(node.func.id)
        elif isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                self.usages.add(node.func.value.id)
            self.usages.add(node.func.attr)
        self.generic_visit(node)


def analyze_python_unused(code: str, filename: str) -> List[Dict[str, Any]]:
    """Find unused imports, functions, and variables in Python"""
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    analyzer = PythonUnusedAnalyzer()
    analyzer.visit(tree)

    # Find unused imports
    for name, line in analyzer.imports.items():
        if name not in analyzer.usages and name != '__all__':
            issues.append({
                "file": filename,
                "line": line,
                "type": "UnusedImport",
                "severity": "unused",
                "name": name,
                "message": f"Import '{name}' is never used",
                "cause": "This import adds startup overhead and namespace pollution without benefit",
                "fix": f"Remove: import {name} (or use autoflake to clean automatically)",
                "savings": "Reduces import time and memory usage"
            })

    # Find unused public functions (not called anywhere in the file)
    for fname, (start, end) in analyzer.function_defs.items():
        if fname not in analyzer.usages and not fname.startswith('test_'):
            issues.append({
                "file": filename,
                "line": start,
                "type": "DeadFunction",
                "severity": "unused",
                "name": fname,
                "message": f"Function '{fname}' is defined but never called",
                "cause": "Dead code increases cognitive load and maintenance burden",
                "fix": f"Remove function '{fname}' if not needed, or add it to __all__ if it's a public API",
                "savings": f"Remove ~{end - start} lines of dead code"
            })

    # Find unused variables (simple heuristic)
    for name, line in analyzer.definitions.items():
        if name not in analyzer.usages and not name.startswith('_') and name != '__all__':
            issues.append({
                "file": filename,
                "line": line,
                "type": "UnusedVariable",
                "severity": "unused",
                "name": name,
                "message": f"Variable '{name}' is assigned but never read",
                "cause": "Unused variables waste memory and mislead future readers about code intent",
                "fix": f"Remove assignment to '{name}', or prefix with '_' if intentionally ignored: _{name} = ...",
                "savings": "Cleaner code, reduced memory"
            })

    return issues


def detect_commented_out_code(code: str, filename: str) -> List[Dict[str, Any]]:
    """Find large blocks of commented-out code"""
    issues = []
    lines = code.split('\n')
    comment_block_start = None
    comment_block_lines = []

    # Language-specific comment patterns
    comment_patterns = [
        r'^\s*#\s*\w+.*[=\(\)\[\]{};]',   # Python: # code-looking comment
        r'^\s*//\s*\w+.*[=\(\)\[\]{};]',   # JS/Java/C++: // code
        r'^\s*\*\s*\w+.*[=\(\)\[\]{};]',   # Block comment body
    ]

    code_comment_regex = re.compile('|'.join(comment_patterns))

    for i, line in enumerate(lines, 1):
        if code_comment_regex.match(line):
            if comment_block_start is None:
                comment_block_start = i
            comment_block_lines.append(line.strip())
        else:
            if comment_block_start and len(comment_block_lines) >= 3:
                issues.append({
                    "file": filename,
                    "line": comment_block_start,
                    "type": "CommentedCode",
                    "severity": "unused",
                    "name": "commented_block",
                    "message": f"Commented-out code block ({len(comment_block_lines)} lines, starting at line {comment_block_start})",
                    "cause": "Commented-out code clutters codebase and is not tracked by version control diffs",
                    "fix": "Delete commented-out code. Use git history to recover old code if needed.",
                    "savings": f"Remove {len(comment_block_lines)} lines of dead code"
                })
            comment_block_start = None
            comment_block_lines = []

    return issues


def detect_duplicate_code(files_content: Dict[str, str]) -> List[Dict[str, Any]]:
    """Find duplicate code blocks across files"""
    issues = []
    # Extract 5+ line blocks and check for duplicates
    block_map: Dict[str, List[Tuple[str, int]]] = {}

    for filepath, code in files_content.items():
        filename = os.path.basename(filepath)
        lines = code.split('\n')
        for i in range(len(lines) - 5):
            block = '\n'.join(l.strip() for l in lines[i:i+5] if l.strip())
            if len(block) > 100:  # Meaningful blocks only
                if block not in block_map:
                    block_map[block] = []
                block_map[block].append((filename, i + 1))

    for block, locations in block_map.items():
        if len(locations) > 1:
            loc_str = ', '.join(f"{f}:{l}" for f, l in locations[:3])
            issues.append({
                "file": locations[0][0],
                "line": locations[0][1],
                "type": "DuplicateCode",
                "severity": "unused",
                "name": "duplicate_block",
                "message": f"Duplicate code block found in {len(locations)} locations: {loc_str}",
                "cause": "Code duplication violates DRY principle and makes fixes harder (must update all copies)",
                "fix": "Extract duplicate code into a shared function or utility module",
                "savings": f"Eliminate {(len(locations) - 1) * 5}+ lines of duplicated code"
            })

    return issues


def detect_unused_for_language(code: str, filename: str, language: str) -> List[Dict[str, Any]]:
    """Detect unused code based on language"""
    issues = []

    if language == "python":
        issues.extend(analyze_python_unused(code, filename))

    # JavaScript/TypeScript unused detection via regex
    elif language in ("javascript", "typescript"):
        lines = code.split('\n')
        # Find imported names that are never used
        import_pattern = re.compile(r'import\s+\{([^}]+)\}\s+from|import\s+(\w+)\s+from')
        all_code = '\n'.join(lines)

        for i, line in enumerate(lines, 1):
            match = import_pattern.search(line)
            if match:
                names = []
                if match.group(1):  # destructured imports
                    names = [n.strip().split(' as ')[-1].strip()
                             for n in match.group(1).split(',')]
                elif match.group(2):
                    names = [match.group(2)]

                for name in names:
                    # Check if name appears elsewhere in code (more than just the import line)
                    occurrences = len(re.findall(r'\b' + re.escape(name) + r'\b', all_code))
                    if occurrences <= 1:
                        issues.append({
                            "file": filename,
                            "line": i,
                            "type": "UnusedImport",
                            "severity": "unused",
                            "name": name,
                            "message": f"Import '{name}' is never used",
                            "cause": "Unused imports increase bundle size in JS/TS projects",
                            "fix": f"Remove '{name}' from the import statement",
                            "savings": "Reduces bundle size"
                        })

    # Add commented-out code detection for all languages
    issues.extend(detect_commented_out_code(code, filename))

    return issues
