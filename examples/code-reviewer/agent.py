"""Code Reviewer Agent - Standalone script for LangGraph deployment.

This module creates a code review agent with custom tools and prompts
for analyzing code correctness, style, and security.
"""

from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model

from code_reviewer.prompts import (
    REVIEWER_INSTRUCTIONS,
    REVIEW_WORKFLOW_INSTRUCTIONS,
    SUBAGENT_DELEGATION_INSTRUCTIONS,
)
from code_reviewer.tools import analyze_code, security_audit, think_tool

# Limits
max_concurrent_review_units = 3
max_reviewer_iterations = 3

# Combine orchestrator instructions (REVIEWER_INSTRUCTIONS only for sub-agents)
INSTRUCTIONS = (
    REVIEW_WORKFLOW_INSTRUCTIONS
    + "\n\n"
    + "=" * 80
    + "\n\n"
    + SUBAGENT_DELEGATION_INSTRUCTIONS.format(
        max_concurrent_review_units=max_concurrent_review_units,
        max_reviewer_iterations=max_reviewer_iterations,
    )
)

# Create code review sub-agent
review_sub_agent = {
    "name": "code-reviewer",
    "description": "Delegate a file or code snippet for detailed review. Give this reviewer one file or snippet at a time.",
    "system_prompt": REVIEWER_INSTRUCTIONS,
    "tools": [analyze_code, security_audit, think_tool],
}

# Model Gemini 3
# model = ChatGoogleGenerativeAI(model="gemini-3-pro-preview", temperature=0.0)

# Model Claude 4.5
model = init_chat_model(model="anthropic:claude-sonnet-4-5-20250929", temperature=0.0)

# Create the agent
agent = create_deep_agent(
    model=model,
    tools=[analyze_code, security_audit, think_tool],
    system_prompt=INSTRUCTIONS,
    subagents=[review_sub_agent],
)
