# Code Reviewer

## Quickstart

**Prerequisites**: Install [uv](https://docs.astral.sh/uv/) package manager:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Ensure you are in the `code-reviewer` directory:

```bash
cd examples/code-reviewer
```

Install packages:

```bash
uv sync
```

Set your API keys in your environment:

```bash
export ANTHROPIC_API_KEY=your_anthropic_api_key_here  # Required for Claude model
export GOOGLE_API_KEY=your_google_api_key_here        # Required for Gemini model ([get one here](https://ai.google.dev/gemini-api/docs))
export LANGSMITH_API_KEY=your_langsmith_api_key_here  # [LangSmith API key](https://smith.langchain.com/settings) (free to sign up)
```

## Usage Options

You can run this example in two ways:

### Option 1: Direct Python Invocation

Run the code reviewer directly from Python:

```python
from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model
from code_reviewer.tools import analyze_code, security_audit, think_tool
from code_reviewer.prompts import REVIEW_WORKFLOW_INSTRUCTIONS

model = init_chat_model(model="anthropic:claude-sonnet-4-5-20250929", temperature=0.0)

agent = create_deep_agent(
    model=model,
    tools=[analyze_code, security_audit, think_tool],
    system_prompt=REVIEW_WORKFLOW_INSTRUCTIONS,
)

result = agent.invoke({
    "messages": [{
        "role": "user",
        "content": """Review this Python code:

def calculate_total(items):
    total = 0
    for i in range(len(items)):
        total = total + items[i]
    return total

class order_processor:
    def process(self, data, db_conn, user_id, auth_token, config, callback):
        eval(data[\"query\"])
        return \"done\"
""",
    }]
})

print(result["messages"][-1].content)
```

### Option 2: LangGraph Server

Run a local [LangGraph server](https://langchain-ai.github.io/langgraph/tutorials/langgraph-platform/local-server/) with a web interface:

```bash
langgraph dev
```

LangGraph server will open a new browser window with the Studio interface, where you can submit your code for review.

You can also connect the LangGraph server to a [UI specifically designed for deepagents](https://github.com/langchain-ai/deep-agents-ui):

```bash
git clone https://github.com/langchain-ai/deep-agents-ui.git
cd deep-agents-ui
yarn install
yarn dev
```

Then follow the instructions in the [deep-agents-ui README](https://github.com/langchain-ai/deep-agents-ui?tab=readme-ov-file#connecting-to-a-langgraph-server) to connect the UI to the running LangGraph server.

This provides a user-friendly interface for submitting code and viewing review reports.

## Custom Model

By default, `deepagents` uses `"claude-sonnet-4-5-20250929"`. You can customize this by passing any [LangChain model object](https://python.langchain.com/docs/integrations/chat/). See the Deep Agents package [README](https://github.com/langchain-ai/deepagents?tab=readme-ov-file#model) for more details.

```python
from langchain.chat_models import init_chat_model
from deepagents import create_deep_agent

# Using Claude
model = init_chat_model(model="anthropic:claude-sonnet-4-5-20250929", temperature=0.0)

# Using Gemini
from langchain_google_genai import ChatGoogleGenerativeAI
model = ChatGoogleGenerativeAI(model="gemini-3-pro-preview")

agent = create_deep_agent(
    model=model,
)
```

## Custom Instructions

The code reviewer agent uses custom instructions defined in `code_reviewer/prompts.py` that complement (rather than duplicate) the default middleware instructions. You can modify these in any way you want.

| Instruction Set | Purpose |
|----------------|---------|
| `REVIEW_WORKFLOW_INSTRUCTIONS` | Defines the 6-step code review workflow: save request → plan with TODOs → analyze with sub-agents → synthesize → write report → verify. Includes reporting format with severity-based issue classification (Critical, Major, Minor, Suggestion). |
| `SUBAGENT_DELEGATION_INSTRUCTIONS` | Provides delegation strategies for multi-file reviews. Defaults to 1 sub-agent per review; parallelizes only for logically independent files. Sets limits on parallel execution (max 3 concurrent) and iteration rounds (max 3). |
| `REVIEWER_INSTRUCTIONS` | Guides individual review sub-agents to analyze code for correctness, style, and security. Includes hard limits on tool calls (2-3 for simple scripts, max 5 for complex code) and emphasizes using `think_tool` after each analysis. |

## Custom Tools

The code reviewer agent adds the following custom tools beyond the built-in deepagent tools. You can also use your own tools, including via MCP servers. See the Deep Agents package [README](https://github.com/langchain-ai/deepagents?tab=readme-ov-file#mcp) for more details.

| Tool Name | Description |
|-----------|-------------|
| `analyze_code` | Static analysis tool that uses Python's `ast` module to parse and inspect code structure. Checks for syntax errors, missing docstrings, naming convention violations (snake_case for functions, PascalCase for classes), excessive parameter counts (>5), overly long functions (>50 lines), long lines (>100 chars), and TODO/FIXME markers. Returns a categorized report with severity levels. |
| `security_audit` | Security vulnerability scanner using regex pattern matching. Detects dangerous functions (eval, exec, pickle), SQL injection via f-strings or string formatting, shell injection (os.system, subprocess with shell=True), hardcoded credentials, unsafe yaml.load, requests without timeouts, and security-relevant comments. Reports findings with severity levels (CRITICAL, HIGH, MEDIUM, LOW). |
| `think_tool` | Strategic reflection mechanism that helps the agent pause and assess progress between analysis calls, evaluate findings, identify gaps, and plan next steps. |

### Example Analysis Output

When run against code with common issues, the agent produces a structured report like this:

**Correctness:**
- [critical] Line 12: `eval(data["query"])` can execute arbitrary code — use `ast.literal_eval()` or a safer alternative

**Style:**
- [minor] Class `order_processor` (line 8) violates PascalCase naming convention
- [minor] Function `calculate_total` is missing a docstring
- [minor] Use `for item in items` instead of `for i in range(len(items))` for cleaner iteration

**Security:**
- [CRITICAL] Line 12: Use of eval() — can execute arbitrary code
- [HIGH] Line 9: Function `process` has 6 parameters (max recommended: 5)
