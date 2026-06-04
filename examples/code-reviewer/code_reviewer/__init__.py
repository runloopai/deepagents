"""Code Reviewer Agent Example.

This module demonstrates building a code review agent using the deepagents package
with custom tools for code analysis and security auditing.
"""

from code_reviewer.prompts import (
    REVIEWER_INSTRUCTIONS,
    REVIEW_WORKFLOW_INSTRUCTIONS,
    SUBAGENT_DELEGATION_INSTRUCTIONS,
)
from code_reviewer.tools import analyze_code, security_audit, think_tool

__all__ = [
    "analyze_code",
    "security_audit",
    "think_tool",
    "REVIEWER_INSTRUCTIONS",
    "REVIEW_WORKFLOW_INSTRUCTIONS",
    "SUBAGENT_DELEGATION_INSTRUCTIONS",
]
