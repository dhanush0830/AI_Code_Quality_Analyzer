"""
Performance Analyzer Module
Detects slow algorithms, inefficient data structures,
memory leaks, and suggests optimized alternatives.
"""

import re
import ast
import os
from typing import List, Dict, Any, Tuple


# Performance anti-patterns keyed by language
PERF_PATTERNS = {
    "python": [
        {
            "pattern": r"time\.sleep\s*\(\s*\d+\s*\)",
            "title": "Blocking sleep in synchronous code",
            "impact": "HIGH - Blocks entire thread for duration",
            "cause": "time.sleep() freezes the thread, preventing other work",
            "fix": "Use asyncio.sleep() in async code:\nawait asyncio.sleep(seconds)",
            "original": "time.sleep(5)",
            "optimized": "await asyncio.sleep(5)  # Non-blocking",
            "speedup": "Enables concurrent execution during wait"
        },
        {
            "pattern": r"for\s+\w+\s+in\s+range\s*\(\s*len\s*\(",
            "title": "Using range(len()) instead of direct iteration",
            "impact": "MEDIUM - Unnecessary index computation overhead",
            "cause": "range(len(x)) creates an extra range object and forces index-based access",
            "fix": "Iterate directly over the collection",
            "original": "for i in range(len(items)):\n    process(items[i])",
            "optimized": "for item in items:\n    process(item)\n\n# Or if index needed:\nfor i, item in enumerate(items):\n    process(item)",
            "speedup": "~20-30% faster iteration"
        },
        {
            "pattern": r"\.append\s*\([^)]+\)\s*\n(?=.*\.append)",
            "title": "Multiple sequential list appends",
            "impact": "MEDIUM - Multiple dynamic reallocations",
            "cause": "Each append may trigger list reallocation when capacity exceeded",
            "fix": "Use list comprehension or extend() with a batch",
            "original": "result = []\nfor x in data:\n    result.append(transform(x))",
            "optimized": "result = [transform(x) for x in data]  # 2-5x faster",
            "speedup": "List comprehensions are C-optimized in CPython"
        },
        {
            "pattern": r"global\s+\w+",
            "title": "Global variable modification",
            "impact": "MEDIUM - Slower access than local variables",
            "cause": "Global lookups are slower than local (LOAD_GLOBAL vs LOAD_FAST bytecode)",
            "fix": "Pass values as parameters and return results",
            "original": "global counter\ncounter += 1",
            "optimized": "def increment(counter):\n    return counter + 1",
            "speedup": "Local variable access is ~2x faster"
        },
        {
            "pattern": r"pd\.DataFrame\s*\([^)]*\)\s*\n(?:.*\n)*?.*\.append",
            "title": "DataFrame row appending in loop",
            "impact": "CRITICAL - O(n²) memory copies",
            "cause": "DataFrame.append() creates a new DataFrame each time",
            "fix": "Build list of dicts then create DataFrame once",
            "original": "df = pd.DataFrame()\nfor row in data:\n    df = df.append(row, ignore_index=True)",
            "optimized": "rows = []\nfor row in data:\n    rows.append(row)\ndf = pd.DataFrame(rows)  # O(n) single creation",
            "speedup": "100-1000x faster for large datasets"
        },
        {
            "pattern": r"re\.compile\s*\([^)]+\)\s*(?!.*\s*=)",
            "title": "Regex compiled inside loop or function",
            "impact": "MEDIUM - Repeated compilation overhead",
            "cause": "re.compile() is slow; compiling the same pattern repeatedly wastes CPU",
            "fix": "Compile regex at module level (cache it)",
            "original": "def find_all(texts):\n    for text in texts:\n        matches = re.compile(r'\\d+').findall(text)",
            "optimized": "DIGIT_PATTERN = re.compile(r'\\d+')  # Module level\ndef find_all(texts):\n    for text in texts:\n        matches = DIGIT_PATTERN.findall(text)",
            "speedup": "~10-50x faster in loops"
        },
        {
            "pattern": r"open\s*\([^)]+\)\.read\s*\(\s*\)",
            "title": "Reading entire file into memory at once",
            "impact": "HIGH - Memory exhaustion for large files",
            "cause": "Loading entire file blocks memory proportional to file size",
            "fix": "Use line-by-line streaming or chunked reading",
            "original": "content = open('huge.log').read()\nlines = content.split('\\n')",
            "optimized": "with open('huge.log') as f:\n    for line in f:  # Streams line by line\n        process(line)",
            "speedup": "Constant memory usage regardless of file size"
        },
        {
            "pattern": r"sorted\s*\([^)]+,\s*key\s*=\s*lambda",
            "title": "Lambda in sorted() key function",
            "impact": "LOW-MEDIUM - Lambda overhead per comparison",
            "cause": "Lambda functions have higher call overhead than pre-compiled functions",
            "fix": "Use operator.attrgetter or operator.itemgetter",
            "original": "sorted(items, key=lambda x: x.name)",
            "optimized": "from operator import attrgetter\nsorted(items, key=attrgetter('name'))  # 10-25% faster",
            "speedup": "Avoids Python function call overhead per comparison"
        },
    ],
    "javascript": [
        {
            "pattern": r"document\.getElementById|document\.querySelector",
            "title": "DOM query inside loop",
            "impact": "HIGH - Repeated DOM traversal (reflow/repaint)",
            "cause": "Each DOM query forces browser layout recalculation",
            "fix": "Cache DOM references outside loops",
            "original": "for (let i = 0; i < 1000; i++) {\n  document.getElementById('list').innerHTML += item;\n}",
            "optimized": "const list = document.getElementById('list');\nconst fragment = document.createDocumentFragment();\nfor (let i = 0; i < 1000; i++) {\n  fragment.appendChild(createItem(item));\n}\nlist.appendChild(fragment);",
            "speedup": "10-100x fewer reflows"
        },
        {
            "pattern": r"\.forEach\s*\([^)]+\)\s*\{[^}]*\.push",
            "title": "forEach with push instead of map()",
            "impact": "MEDIUM - Imperative code, harder to optimize",
            "cause": "forEach+push pattern prevents engine optimizations",
            "fix": "Use .map() for transformations",
            "original": "const result = [];\ndata.forEach(item => result.push(transform(item)));",
            "optimized": "const result = data.map(transform);  // Declarative + faster",
            "speedup": "20-40% faster, more readable"
        },
        {
            "pattern": r"JSON\.parse\s*\(\s*JSON\.stringify",
            "title": "JSON.parse(JSON.stringify()) for deep clone",
            "impact": "HIGH - 50-100x slower than native clone",
            "cause": "Serialization/deserialization roundtrip is extremely slow",
            "fix": "Use structuredClone() (modern) or spread operator for shallow",
            "original": "const clone = JSON.parse(JSON.stringify(obj));",
            "optimized": "const clone = structuredClone(obj);  // Native deep clone\n// Or for shallow:\nconst clone = { ...obj };",
            "speedup": "10-100x faster deep cloning"
        },
        {
            "pattern": r"setInterval\s*\(",
            "title": "setInterval without clearInterval",
            "impact": "HIGH - Memory leak, callbacks pile up",
            "cause": "setInterval callbacks accumulate if not cleared properly",
            "fix": "Save reference and clear on component unmount",
            "original": "setInterval(() => update(), 1000);",
            "optimized": "const timer = setInterval(() => update(), 1000);\n// On cleanup:\nclearInterval(timer);",
            "speedup": "Prevents memory leaks"
        },
    ],
    "java": [
        {
            "pattern": r'String\s+\w+\s+=\s+"[^"]+"\s*\+',
            "title": "String concatenation with + operator",
            "impact": "HIGH - Creates new String object per concatenation",
            "cause": "Java Strings are immutable; each + creates garbage",
            "fix": "Use StringBuilder for string building",
            "original": 'String result = "";\nfor (String s : list) {\n    result = result + s;\n}',
            "optimized": "StringBuilder sb = new StringBuilder();\nfor (String s : list) {\n    sb.append(s);\n}\nString result = sb.toString();",
            "speedup": "10-100x faster for many concatenations"
        },
        {
            "pattern": r"new\s+ArrayList\s*\(\s*\)",
            "title": "ArrayList without initial capacity",
            "impact": "LOW-MEDIUM - Repeated array resizing",
            "cause": "Default capacity 10; resizes (doubling) multiple times for large lists",
            "fix": "Provide initial capacity when size is known",
            "original": "List<String> list = new ArrayList<>();",
            "optimized": "List<String> list = new ArrayList<>(expectedSize);",
            "speedup": "Avoids O(log n) resize operations"
        },
    ],
}


def estimate_complexity(code: str, language: str) -> Dict[str, Any]:
    """Estimate algorithmic complexity from code patterns"""
    complexity_info = {
        "estimated": "O(n)",
        "confidence": "medium",
        "indicators": [],
        "worst_case": "O(n)"
    }

    if language == "python":
        try:
            tree = ast.parse(code)
            loop_depth = 0
            max_depth = 0

            def count_loops(node, depth=0):
                nonlocal max_depth
                if isinstance(node, (ast.For, ast.While)):
                    depth += 1
                    max_depth = max(max_depth, depth)
                for child in ast.iter_child_nodes(node):
                    count_loops(child, depth)

            count_loops(tree)

            if max_depth == 0:
                complexity_info["estimated"] = "O(1) or O(n)"
                complexity_info["worst_case"] = "O(n)"
            elif max_depth == 1:
                complexity_info["estimated"] = "O(n)"
                complexity_info["worst_case"] = "O(n)"
                complexity_info["indicators"].append("Single loop detected")
            elif max_depth == 2:
                complexity_info["estimated"] = "O(n²)"
                complexity_info["worst_case"] = "O(n²)"
                complexity_info["indicators"].append("⚠️ Nested loops detected - quadratic complexity")
            elif max_depth >= 3:
                complexity_info["estimated"] = f"O(n^{max_depth})"
                complexity_info["worst_case"] = f"O(n^{max_depth})"
                complexity_info["indicators"].append(f"🔴 {max_depth}-level nested loops - very slow for large inputs")

        except SyntaxError:
            pass

    # Pattern-based complexity hints
    if re.search(r'\.sort\s*\(|sorted\s*\(', code):
        complexity_info["indicators"].append("Sorting detected: adds O(n log n) factor")
    if re.search(r'recursion|recursive|def.*\(.*\).*\n.*return.*\(.*\)', code, re.IGNORECASE):
        complexity_info["indicators"].append("Recursion detected: check for memoization/dynamic programming opportunities")
    if re.search(r'set\s*\(|dict\s*\(|\{\}', code):
        complexity_info["indicators"].append("Hash-based structures detected: O(1) lookups ✓")

    return complexity_info


def analyze_performance(code: str, filename: str, language: str) -> List[Dict[str, Any]]:
    """Main performance analysis function"""
    issues = []
    lines = code.split('\n')

    patterns = PERF_PATTERNS.get(language, [])

    for pattern_info in patterns:
        pattern = pattern_info["pattern"]
        for i, line in enumerate(lines, 1):
            # Check multi-line pattern (look at context window)
            context = '\n'.join(lines[max(0, i-3):min(len(lines), i+3)])
            if re.search(pattern, line) or (i > 1 and re.search(pattern, context)):
                if re.search(pattern, line):
                    issues.append({
                        "file": os.path.basename(filename),
                        "line": i,
                        "type": "PerformanceIssue",
                        "severity": "performance",
                        "title": pattern_info["title"],
                        "impact": pattern_info["impact"],
                        "cause": pattern_info["cause"],
                        "fix": pattern_info["fix"],
                        "original_code": pattern_info.get("original", line.strip()),
                        "optimized_code": pattern_info["optimized"],
                        "speedup": pattern_info["speedup"],
                        "code_snippet": line.strip()
                    })
                    break  # Avoid duplicate reports for same pattern

    # Complexity analysis
    complexity = estimate_complexity(code, language)
    if complexity["indicators"]:
        issues.append({
            "file": os.path.basename(filename),
            "line": 1,
            "type": "ComplexityAnalysis",
            "severity": "performance",
            "title": f"Algorithmic Complexity: {complexity['estimated']}",
            "impact": f"Worst case: {complexity['worst_case']}",
            "cause": "; ".join(complexity["indicators"]),
            "fix": "Review nested loops and consider more efficient algorithms",
            "original_code": "",
            "optimized_code": "",
            "speedup": "Depends on optimization applied"
        })

    return issues
