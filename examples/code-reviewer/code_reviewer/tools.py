"""Code Review Tools.

This module provides code analysis and security auditing utilities
for the code reviewer agent, using Python standard library.
"""

import ast
import re

from langchain_core.tools import tool


def _check_name(name: str, pattern: str, kind: str) -> tuple[bool, str]:
    """Check if a name matches a naming convention pattern.

    Args:
        name: The identifier name to check
        pattern: Regex pattern for the expected convention
        kind: Description of the convention (e.g., "snake_case")

    Returns:
        Tuple of (passes, message)
    """
    if re.match(pattern, name):
        return True, ""
    return False, f"  - '{name}' violates {kind} naming convention"


def _count_lines(node: ast.AST) -> int:
    """Count the number of lines in an AST node's source span.

    Args:
        node: The AST node

    Returns:
        Line count
    """
    if hasattr(node, "end_lineno") and hasattr(node, "lineno"):
        return node.end_lineno - node.lineno
    return 0


@tool(parse_docstring=True)
def analyze_code(code: str, filename: str = "<input>") -> str:
    """Analyze Python code for structural correctness, style, and complexity.

    Uses Python's AST module to parse and analyze the code. Checks for syntax
    errors, missing docstrings, naming convention violations, excessive
    complexity, and other structural issues.

    Args:
        code: The Python source code to analyze
        filename: Optional filename for error reporting context

    Returns:
        A formatted analysis report with findings grouped by category
    """
    issues: list[str] = []
    info: list[str] = []

    # 1. Syntax check
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"**Syntax Error**: {e.msg} at line {e.lineno}, column {e.offset}"

    # 2. Check for module-level docstring
    if not ast.get_docstring(tree):
        issues.append("  - [major] Module is missing a module-level docstring")

    # 3. Walk the AST
    for node in ast.walk(tree):
        # Function definitions
        if isinstance(node, ast.FunctionDef):
            # Skip dunder methods
            if node.name.startswith("__") and node.name.endswith("__"):
                continue

            # Check docstring
            if not ast.get_docstring(node):
                issues.append(
                    f"  - [minor] Function '{node.name}' (line {node.lineno}) is missing a docstring"
                )

            # Check naming convention (snake_case)
            passes, msg = _check_name(
                node.name, r"^[a-z_][a-z0-9_]*$", "snake_case"
            )
            if not passes:
                issues.append(f"  - [minor] {msg} (line {node.lineno})")

            # Check parameter count
            if len(node.args.args) > 5:
                issues.append(
                    f"  - [major] Function '{node.name}' has "
                    f"{len(node.args.args)} parameters (max recommended: 5)"
                )

            # Check function length
            line_count = _count_lines(node)
            if line_count > 50:
                issues.append(
                    f"  - [major] Function '{node.name}' is {line_count} lines long "
                    "(max recommended: 50)"
                )
            elif line_count > 30:
                issues.append(
                    f"  - [minor] Function '{node.name}' is {line_count} lines long "
                    "(consider refactoring)"
                )

        # Class definitions
        elif isinstance(node, ast.ClassDef):
            # Check docstring
            if not ast.get_docstring(node):
                issues.append(
                    f"  - [minor] Class '{node.name}' (line {node.lineno}) is missing a docstring"
                )

            # Check naming convention (PascalCase)
            passes, msg = _check_name(
                node.name, r"^[A-Z][a-zA-Z0-9]*$", "PascalCase"
            )
            if not passes:
                issues.append(f"  - [minor] {msg} (line {node.lineno})")

        # Variable assignments (check for UPPER_CASE constants at module level)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.isupper():
                    info.append(
                        f"  - Global constant '{target.id}' (line {node.lineno})"
                    )

    # 4. Check for TODO/FIXME comments
    todo_count = len(re.findall(r"#\s*(TODO|FIXME|HACK|XXX)", code))
    if todo_count > 0:
        info.append(f"  - Found {todo_count} TODO/FIXME/HACK comment(s)")

    # 5. Line length check
    long_lines = []
    for i, line in enumerate(code.split("\n"), 1):
        if len(line) > 100:
            long_lines.append(f"    Line {i}: {len(line)} chars")

    if long_lines:
        issues.append("  - [minor] Lines exceeding 100 characters:")
        issues.extend(long_lines[:5])
        if len(long_lines) > 5:
            issues.append(f"    ... and {len(long_lines) - 5} more")

    # Build report
    total_lines = len(code.split("\n"))
    report = f"## Analysis Report for '{filename}'\n\n"
    report += f"- **Total lines**: {total_lines}\n"
    report += f"- **Issues found**: {len(issues)}\n"
    report += f"- **Info items**: {len(info)}\n\n"

    if issues:
        report += "### Issues\n\n"
        report += "\n".join(issues) + "\n\n"

    if info:
        report += "### Information\n\n"
        report += "\n".join(info) + "\n"

    if not issues and not info:
        report += "No issues or notable observations found.\n"

    return report


@tool(parse_docstring=True)
def security_audit(code: str) -> str:
    """Scan Python code for common security vulnerabilities and unsafe patterns.

    Checks for dangerous function usage (eval, exec, pickle), injection
    vulnerabilities, hardcoded secrets, unsafe deserialization, and other
    security antipatterns.

    Args:
        code: The Python source code to scan

    Returns:
        A formatted security audit report with findings and severity levels
    """
    findings: list[str] = []

    # Dangerous function patterns
    danger_patterns = [
        (
            r"\beval\s*\(",
            "CRITICAL",
            "Use of eval() - can execute arbitrary code. Use ast.literal_eval() instead.",
        ),
        (
            r"\bexec\s*\(",
            "CRITICAL",
            "Use of exec() - can execute arbitrary code. Avoid dynamic code execution.",
        ),
        (
            r"\bcompile\s*\(",
            "HIGH",
            "Use of compile() - can be used to execute arbitrary code if sourced from untrusted input.",
        ),
        (
            r"\bpickle\.loads?\s*\(",
            "CRITICAL",
            "Unsafe deserialization with pickle - can execute arbitrary code during unpickling.",
        ),
        (
            r"\byaml\.load\s*\(",
            "HIGH",
            "Unsafe yaml.load() - can execute arbitrary code. Use yaml.safe_load() instead.",
        ),
        (
            r"\bos\.system\s*\(",
            "CRITICAL",
            "Shell injection risk with os.system(). Use subprocess.run() with shell=False.",
        ),
        (
            r"subprocess\.\w+\s*\(.*shell\s*=\s*True",
            "CRITICAL",
            "Shell injection risk with shell=True. Use shell=False and pass args as a list.",
        ),
    ]

    # SQL injection patterns
    sql_patterns = [
        (
            r"(execute|executemany)\s*\(\s*f[\"']",
            "CRITICAL",
            "SQL injection risk - f-string in database query. Use parameterized queries.",
        ),
        (
            r"(execute|executemany)\s*\(\s*[\"'].*\%\s*",
            "HIGH",
            "Possible SQL injection - string formatting in query. Use parameterized queries.",
        ),
    ]

    # Other unsafe patterns
    other_patterns = [
        (
            r"requests\.(get|post|put|delete)\s*\([^)]*\)(?!.*timeout)",
            "MEDIUM",
            "HTTP request without timeout - can cause hanging connections.",
        ),
        (
            r"#\s*(TODO|FIXME|HACK|XXX|SECURITY)",
            "LOW",
            "Security-relevant comment marker found.",
        ),
    ]

    # Check all patterns
    for pattern, severity, message in (
        danger_patterns + sql_patterns + other_patterns
    ):
        for match in re.finditer(pattern, code, re.MULTILINE):
            line_num = code[: match.start()].count("\n") + 1
            findings.append(f"  - [{severity}] Line {line_num}: {message}")

    # Check for hardcoded secrets in variable assignments
    for i, line in enumerate(code.split("\n"), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Check for variable names that look like credentials
        if re.match(
            r"(?i)^\s*(api_key|secret|password|token|auth_token)\s*[=:]", stripped
        ):
            if not re.search(r"os\.environ|getenv|secrets\.", stripped):
                findings.append(
                    f"  - [HIGH] Line {i}: Possible hardcoded credential in variable assignment"
                )

    report = "## Security Audit Report\n\n"

    if findings:
        critical = sum(1 for f in findings if "[CRITICAL]" in f)
        high = sum(1 for f in findings if "[HIGH]" in f)
        medium = sum(1 for f in findings if "[MEDIUM]" in f)
        low = sum(1 for f in findings if "[LOW]" in f)

        report += (
            f"**Summary**: {len(findings)} finding(s) - "
            f"{critical} critical, {high} high, {medium} medium, {low} low\n\n"
        )
        report += "### Findings\n\n"
        report += "\n".join(findings) + "\n"
    else:
        report += "No security issues detected.\n"

    return report


@tool(parse_docstring=True)
def think_tool(reflection: str) -> str:
    """Tool for strategic reflection on code review progress and decision-making.

    Use this tool after each analysis to evaluate findings and plan next steps.
    This creates a deliberate pause in the review workflow for quality assessment.

    When to use:
    - After analyzing code: What key issues did I find?
    - Before deciding next steps: Do I have enough for a comprehensive review?
    - When assessing gaps: What aspects of the code haven't I reviewed?
    - Before concluding: Can I provide a complete review now?

    Reflection should address:
    1. Analysis of current findings - What concrete issues have I identified?
    2. Gap assessment - What crucial aspects still need review?
    3. Quality evaluation - Do I have sufficient analysis for a good review?
    4. Strategic decision - Should I continue analyzing or compile my review?

    Args:
        reflection: Your detailed reflection on review progress, findings,
            gaps, and next steps

    Returns:
        Confirmation that reflection was recorded for decision-making
    """
    return f"Reflection recorded: {reflection}"
