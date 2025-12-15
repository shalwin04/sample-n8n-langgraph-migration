# GitHub Issue Classifier - n8n to LangGraph Migration

A Python-based workflow using **LangGraph** that automatically classifies and routes GitHub issues using AI. This project demonstrates how to convert an n8n workflow to a code-first approach with LangGraph for better control, testability, and flexibility.

## 🎯 TL;DR

**From n8n (Visual)** → **To LangGraph (Code)**
- 9 n8n nodes → 7 Python functions + FastAPI server
- Drag-and-drop UI → Type-safe Python code
- HTTP requests to OpenAI → Native LangChain integration with Claude
- Manual testing → Unit testable functions
- JSON export → Full Git version control

**Result:** Same workflow, but production-ready, testable, and scalable.

## Use Case: AI-Powered GitHub Issue Triage & Auto-Resolution

**Goal:** When a GitHub issue is created, automatically:
1. **Classify** it (bug / feature / question)
2. **Estimate severity** (low / medium / high / critical)
3. **Take action** based on classification:
   - 🤖 **Auto-reply** to simple questions
   - 📋 **Create Jira ticket** for features and medium bugs
   - 🚀 **Trigger CI/CD** for critical bugs
   - 🚨 **Escalate to human** for complex cases

---

## From n8n to LangGraph: The Evolution

### Why Convert from n8n to LangGraph?

| Aspect | n8n | LangGraph |
|--------|-----|-----------|
| **Development** | Visual drag-and-drop | Code-first Python |
| **Version Control** | JSON export | Native Git integration |
| **Testing** | Manual testing in UI | Unit tests, integration tests |
| **Debugging** | UI-based logs | Full Python debugging tools |
| **State Management** | Implicit node passing | Explicit TypedDict state |
| **Flexibility** | Limited to available nodes | Full Python ecosystem |
| **AI Integration** | HTTP requests or plugins | Native LangChain integration |
| **Type Safety** | None | Python type hints + validation |
| **Scalability** | Single n8n instance | Deploy anywhere Python runs |

### The Original n8n Workflow

In n8n, this workflow looked like:

```
GitHub Trigger (Issue opened)
   ↓
Get Issue Details (GitHub API)
   ↓
Prepare Prompt (Set node)
   ↓
LLM Classification (HTTP Request to OpenAI)
   ↓
IF Node (Decision logic)
   ├── Branch A: Auto Reply (GitHub comment)
   ├── Branch B: Create Jira Ticket
   ├── Branch C: Trigger CI/CD (HTTP Request)
   └── Branch D: Notify Human (Slack)
```

**n8n Workflow JSON:**
```json
{
  "nodes": [
    { "name": "GitHub Trigger", "type": "n8n-nodes-base.githubTrigger" },
    { "name": "Get Issue", "type": "n8n-nodes-base.github" },
    { "name": "Prepare Prompt", "type": "n8n-nodes-base.set" },
    { "name": "LLM Classifier", "type": "n8n-nodes-base.httpRequest" },
    { "name": "Decision", "type": "n8n-nodes-base.if" },
    { "name": "Auto Reply", "type": "n8n-nodes-base.github" },
    { "name": "Create Jira", "type": "n8n-nodes-base.jira" },
    { "name": "Trigger CI", "type": "n8n-nodes-base.httpRequest" },
    { "name": "Slack Notify", "type": "n8n-nodes-base.slack" }
  ],
  "connections": {
    "GitHub Trigger": { "main": [["Get Issue"]] },
    "Get Issue": { "main": [["Prepare Prompt"]] },
    "Prepare Prompt": { "main": [["LLM Classifier"]] },
    "LLM Classifier": { "main": [["Decision"]] }
  }
}
```

### The LangGraph Implementation

LangGraph converts this to a stateful, code-first workflow with explicit state management:

**Key Differences:**
1. ✅ **State is explicit** - TypedDict defines all data flowing through workflow
2. ✅ **Nodes are functions** - Each step is a testable Python function
3. ✅ **Edges are typed** - Conditional routing with type safety
4. ✅ **Native AI integration** - Uses LangChain's ChatAnthropic directly
5. ✅ **Environment-based config** - .env files instead of n8n credentials UI
6. ✅ **Async support** - Built-in async/await for better performance
7. ✅ **Version controlled** - Everything is code, not UI configuration

## Architecture

```
GitHub Webhook → FastAPI Server → LangGraph Workflow
                                        ↓
                    ┌──────────────────────────────────┐
                    │   Get Issue Details              │
                    └──────────────┬───────────────────┘
                                   │
                    ┌──────────────▼───────────────────┐
                    │   Prepare Prompt                 │
                    └──────────────┬───────────────────┘
                                   │
                    ┌──────────────▼───────────────────┐
                    │   LLM Classifier                 │
                    └──────────────┬───────────────────┘
                                   │
                    ┌──────────────▼───────────────────┐
                    │   Decision Router                │
                    └──┬────────┬─────────┬────────┬───┘
                       │        │         │        │
          ┌────────────▼─┐  ┌──▼──────┐ ┌▼─────┐ ┌▼────────────┐
          │ Auto Reply   │  │ Jira    │ │ CI/CD│ │ Escalate    │
          │ (Question)   │  │ Ticket  │ │ Hook │ │ to Human    │
          └──────────────┘  └─────────┘ └──────┘ └─────────────┘
```

---

## n8n to LangGraph: Node-by-Node Mapping

### How Each n8n Node Maps to LangGraph Code

| n8n Node | n8n Implementation | LangGraph Implementation | Code Location |
|----------|-------------------|-------------------------|---------------|
| **GitHub Trigger** | Built-in webhook node | FastAPI endpoint with signature verification | `server.py:60-95` |
| **Get Issue** | GitHub API node | PyGithub client in Python function | `workflow.py:35-51` |
| **Prepare Prompt** | Set node with string template | f-string in Python function | `workflow.py:59-83` |
| **LLM Classifier** | HTTP Request to OpenAI | ChatAnthropic (LangChain) | `workflow.py:99-122` |
| **Decision (IF)** | IF node with conditions | Conditional edge function | `workflow.py:125-149` |
| **Auto Reply** | GitHub create comment | PyGithub create_comment() | `workflow.py:152-180` |
| **Create Jira** | Jira node | Logging (placeholder) | `workflow.py:183-193` |
| **Trigger CI** | HTTP Request | httpx.post() | `workflow.py:204-239` |
| **Slack Notify** | Slack node | Logging (placeholder) | `workflow.py:242-250` |

### State Flow in LangGraph

In n8n, data flows implicitly between nodes as JSON. In LangGraph, we use an **explicit state object**:

```python
class WorkflowState(TypedDict):
    # Input from webhook
    issue_number: int
    repository: str

    # Fetched from GitHub
    issue_title: str
    issue_body: str
    issue_url: str

    # LLM classification results
    classification: str  # bug, feature, question
    severity: str        # low, medium, high, critical

    # Final action taken
    action: str          # auto_reply, jira, ci_cd, escalate

    # Internal (prompt for LLM)
    _prompt: str
```

This state is passed through every node, making data flow **explicit and type-safe**.

### Decision Logic Comparison

**n8n IF Node:**
```
IF severity == "high" AND type == "bug"
  → Branch C (Trigger CI)
ELSE IF type == "question"
  → Branch A (Auto Reply)
...
```

**LangGraph Conditional Edge:**
```python
def decide_action(state: WorkflowState) -> str:
    classification = state["classification"]
    severity = state["severity"]

    if classification == "question" and severity == "low":
        return "auto_reply"
    elif classification == "bug" and severity in ["high", "critical"]:
        return "trigger_ci"
    elif classification == "feature":
        return "create_jira"
    else:
        return "escalate_to_human"
```

The LangGraph approach is:
- ✅ **Type-safe** - IDE autocomplete for state fields
- ✅ **Testable** - Unit test the decision function
- ✅ **Debuggable** - Set breakpoints and inspect state
- ✅ **Reusable** - Import and use in other workflows

### Building the Graph

**n8n:** Drag nodes and connect them visually

**LangGraph:** Define nodes and edges programmatically

```python
def build_workflow() -> StateGraph:
    workflow = StateGraph(WorkflowState)

    # Add nodes (functions)
    workflow.add_node("get_issue", get_issue_details)
    workflow.add_node("prepare_prompt", prepare_prompt)
    workflow.add_node("llm_classifier", llm_classifier)
    workflow.add_node("auto_reply", auto_reply_node)
    workflow.add_node("create_jira", create_jira_ticket)
    workflow.add_node("trigger_ci", trigger_ci_workflow)
    workflow.add_node("escalate_to_human", escalate_to_human)

    # Define edges (flow)
    workflow.set_entry_point("get_issue")
    workflow.add_edge("get_issue", "prepare_prompt")
    workflow.add_edge("prepare_prompt", "llm_classifier")

    # Conditional routing
    workflow.add_conditional_edges(
        "llm_classifier",
        decide_action,  # Function that returns next node name
        {
            "auto_reply": "auto_reply",
            "create_jira": "create_jira",
            "trigger_ci": "trigger_ci",
            "escalate_to_human": "escalate_to_human"
        }
    )

    # All end at END
    workflow.add_edge("auto_reply", END)
    workflow.add_edge("create_jira", END)
    workflow.add_edge("trigger_ci", END)
    workflow.add_edge("escalate_to_human", END)

    return workflow.compile()
```

---

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
# Required
GITHUB_TOKEN=ghp_your_github_personal_access_token_here
ANTHROPIC_API_KEY=sk-ant-your_anthropic_api_key_here

# Optional
GITHUB_WEBHOOK_SECRET=your_webhook_secret_here
ANTHROPIC_MODEL=claude-haiku-4-5-20251001
CI_WEBHOOK_URL=https://your-ci-system.com/webhook
```

### 3. Choose Claude Model (Optional)

The default model is `claude-haiku-4-5-20251001` (fastest and most cost-effective). You can change this in your `.env` file:

**Available models:**
- `claude-haiku-4-5-20251001` - Fastest, $1/MTok input (recommended for this workflow)
- `claude-sonnet-4-5-20250929` - Best balance, $3/MTok input (more accurate classification)
- `claude-opus-4-5-20251101` - Most capable, $5/MTok input (overkill for simple classification)

See [Anthropic's model documentation](https://docs.claude.com/en/docs/about-claude/models/overview) for details.

### 4. Create GitHub Personal Access Token

1. Go to GitHub Settings → Developer settings → Personal access tokens
2. Generate a new token with these permissions:
   - `repo` (Full control of private repositories)
   - `write:discussion` (for commenting on issues)

### 5. Start the Server

```bash
python server.py
```

The server will start on `http://localhost:8000`

## Usage

### Setting up GitHub Webhook

1. Go to your GitHub repository
2. Navigate to Settings → Webhooks → Add webhook
3. Configure:
   - **Payload URL**: `https://your-domain.com/webhook/github`
   - **Content type**: `application/json`
   - **Secret**: Your webhook secret (from .env)
   - **Events**: Select "Issues" only
4. Save the webhook

### Testing Locally

Use the test endpoint to manually trigger the workflow:

```bash
curl -X POST http://localhost:8000/webhook/github/test \
  -H "Content-Type: application/json" \
  -d '{
    "repository": "owner/repo-name",
    "issue_number": 123
  }'
```

### Testing with ngrok (for local development)

```bash
# Install ngrok
brew install ngrok  # or download from ngrok.com

# Expose your local server
ngrok http 8000

# Use the ngrok URL in your GitHub webhook
# Example: https://abc123.ngrok.io/webhook/github
```

## Project Structure

```
.
├── workflow.py        # 🎯 Core: LangGraph workflow definition and nodes
│                      #    - WorkflowState (replaces n8n's implicit JSON)
│                      #    - 7 node functions (replaces n8n nodes)
│                      #    - build_workflow() (replaces n8n's visual editor)
│
├── server.py          # 🌐 Entry point: FastAPI server
│                      #    - GitHub webhook endpoint (replaces n8n GitHub Trigger)
│                      #    - Signature verification
│                      #    - Test endpoint for manual triggering
│
├── requirements.txt   # 📦 Dependencies
│                      #    - langgraph, langchain-anthropic
│                      #    - fastapi, PyGithub, httpx
│
├── .env.example       # 🔐 Configuration template
│                      #    - GitHub token, Anthropic API key
│                      #    - Model selection, webhook secrets
│
├── .gitignore         # 🚫 Ignore secrets and Python artifacts
│
└── README.md         # 📖 This file
```

**Comparison to n8n:**
- n8n: Everything in one UI + credentials store
- LangGraph: Separation of concerns (server, workflow, config)

---

## Example: Workflow in Action

### Input: GitHub Issue Created
```
Title: "CRITICAL: Database connection failing, site is down"
Body: "Production database is unreachable. All API requests failing."
```

### LangGraph Execution Flow

**Step 1: GitHub Trigger** (server.py)
```
✅ POST /webhook/github
✅ Signature verified
✅ Event: issues.opened
✅ Dispatching to workflow...
```

**Step 2: Fetch Issue** (workflow.py:get_issue_details)
```python
INFO: Fetching issue #42 from org/api-service
INFO: Issue fetched: "CRITICAL: Database connection failing..."
```

**Step 3: Prepare Prompt** (workflow.py:prepare_prompt)
```python
INFO: Preparing prompt for LLM classification
# Constructs prompt with issue title + body
```

**Step 4: Claude Classification** (workflow.py:llm_classifier)
```python
INFO: Using model: claude-haiku-4-5-20251001
INFO: HTTP Request: POST https://api.anthropic.com/v1/messages "200 OK"
INFO: Classification: bug, Severity: critical
```

**Step 5: Decision Routing** (workflow.py:decide_action)
```python
INFO: Deciding action for bug with critical severity
INFO: Route: trigger_ci  # Critical bug → CI/CD
```

**Step 6: Execute Action** (workflow.py:trigger_ci_workflow)
```python
INFO: Triggering CI/CD workflow
INFO: CI/CD triggered successfully: 200
# POST to CI system with issue details
```

**Step 7: Complete**
```python
INFO: Workflow completed. Action taken: ci_cd
```

### Output Summary

| Step | n8n | LangGraph |
|------|-----|-----------|
| **Trigger** | Green checkmark in UI | HTTP 200 + structured logs |
| **Fetch** | GitHub node output | PyGithub object |
| **Classify** | JSON response | Typed Python dict |
| **Route** | IF node branches | Function return value |
| **Action** | HTTP node | httpx.post() |
| **Result** | Workflow success | Completed state object |

---

## Workflow Details

### State Definition

The workflow state includes:
- `issue_number`: GitHub issue number
- `issue_title`: Issue title
- `issue_body`: Issue description
- `issue_url`: Link to the issue
- `repository`: Repository full name (owner/repo)
- `classification`: AI classification (bug/feature/question)
- `severity`: Severity level (low/medium/high/critical)
- `action`: Action taken (auto_reply/jira/ci_cd/escalate)

### Decision Logic

The workflow routes issues based on classification and severity:

| Classification | Severity | Action |
|---------------|----------|--------|
| Question | Low | Auto-reply on GitHub |
| Bug | High/Critical | Trigger CI/CD workflow |
| Feature | Any | Create Jira ticket (logged) |
| Bug | Medium | Create Jira ticket (logged) |
| Other | - | Escalate to human (Slack log) |

### Nodes

1. **get_issue**: Fetches issue details from GitHub API
2. **prepare_prompt**: Formats the issue data for LLM analysis
3. **llm_classifier**: Uses Claude (Anthropic) to classify and assess severity
4. **auto_reply**: Posts an automated response to the issue
5. **create_jira**: Logs Jira ticket creation (implementation placeholder)
6. **trigger_ci**: Calls CI/CD webhook for critical bugs
7. **escalate_to_human**: Logs Slack notification (implementation placeholder)

## Customization

### Modifying Classification Logic

Edit the `decide_action` function in `workflow.py`:

```python
def decide_action(state: WorkflowState) -> str:
    # Add your custom routing logic here
    if state["classification"] == "security":
        return "escalate_to_human"
    # ...
```

### Adding New Actions

1. Create a new node function:
```python
def my_custom_action(state: WorkflowState) -> WorkflowState:
    logger.info("Executing custom action")
    # Your logic here
    return state
```

2. Add it to the graph in `build_workflow()`:
```python
workflow.add_node("my_action", my_custom_action)
workflow.add_conditional_edges(
    "llm_classifier",
    decide_action,
    {
        "my_action": "my_action",
        # ... other routes
    }
)
workflow.add_edge("my_action", END)
```

### Changing the LLM Prompt

Modify the prompt in `prepare_prompt()` function in `workflow.py`.

## API Endpoints

### `GET /`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "GitHub Issue Classifier",
  "version": "1.0.0"
}
```

### `POST /webhook/github`
Main webhook endpoint for GitHub events. Requires valid GitHub signature.

**Headers:**
- `X-GitHub-Event`: Event type (should be "issues")
- `X-Hub-Signature-256`: HMAC signature for verification

### `POST /webhook/github/test`
Test endpoint for manual workflow triggering (no signature verification).

**Request Body:**
```json
{
  "repository": "owner/repo-name",
  "issue_number": 123
}
```

## Deployment

### Docker Deployment

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=8000
EXPOSE 8000

CMD ["python", "server.py"]
```

Build and run:
```bash
docker build -t github-issue-classifier .
docker run -p 8000:8000 --env-file .env github-issue-classifier
```

### Cloud Deployment

This application can be deployed to:
- **Railway**: Connect your GitHub repo and add environment variables
- **Render**: Deploy as a web service
- **Google Cloud Run**: Deploy as a container
- **AWS Lambda**: With Mangum adapter for FastAPI

## Troubleshooting

### Webhook not triggering
- Check that the webhook URL is accessible from the internet
- Verify the webhook secret matches
- Check GitHub webhook delivery logs

### LLM classification errors
- Verify Anthropic API key is valid
- Check API quota/rate limits
- Review the prompt format in logs

### GitHub API errors
- Ensure GitHub token has required permissions
- Check token expiration
- Verify repository name format is correct

---

## Benefits of LangGraph Over n8n

### 1. **Testing & Quality Assurance**

**n8n:**
- Manual testing in UI
- No unit tests for individual nodes
- Hard to test edge cases

**LangGraph:**
```python
# Unit test example
def test_decision_logic():
    state = {
        "classification": "bug",
        "severity": "critical"
    }
    assert decide_action(state) == "trigger_ci"
```

### 2. **Version Control & Collaboration**

**n8n:**
- Export/import JSON files
- Difficult to see what changed
- No code review process

**LangGraph:**
- Full Git history
- Pull request reviews
- Clear diffs showing logic changes

**Example Git Diff:**
```diff
def decide_action(state: WorkflowState) -> str:
-   if classification == "bug" and severity == "high":
+   if classification == "bug" and severity in ["high", "critical"]:
        return "trigger_ci"
```

### 3. **Debugging & Monitoring**

**n8n:**
- View execution logs in UI
- Limited debugging capabilities
- No breakpoints

**LangGraph:**
- Use any Python debugger (pdb, ipdb, VS Code)
- Set breakpoints anywhere
- Inspect full state at any point
- Structured logging with context

```python
import pdb

def llm_classifier(state: WorkflowState):
    pdb.set_trace()  # Debugger stops here
    # Inspect state, step through code
```

### 4. **Flexibility & Extensibility**

**n8n:** Limited to available nodes and their configurations

**LangGraph:** Full Python ecosystem

**Example - Custom Validation:**
```python
def validate_issue(state: WorkflowState) -> WorkflowState:
    # Custom business logic
    if "URGENT" in state["issue_title"]:
        state["severity"] = "critical"

    # Use any Python library
    import re
    if re.search(r"security|CVE-\d+", state["issue_body"], re.IGNORECASE):
        state["classification"] = "security"

    return state
```

### 5. **AI Integration**

**n8n:** HTTP requests to AI APIs with manual parsing

**LangGraph:** Native LangChain integration with:
- Structured outputs
- Retry logic
- Streaming
- Tool calling
- Memory

**Example - Structured Output:**
```python
from langchain_core.pydantic_v1 import BaseModel, Field

class IssueClassification(BaseModel):
    classification: Literal["bug", "feature", "question"]
    severity: Literal["low", "medium", "high", "critical"]
    confidence: float = Field(description="Confidence score 0-1")
    reasoning: str

llm = ChatAnthropic(model="claude-haiku-4-5-20251001")
result = llm.with_structured_output(IssueClassification).invoke(prompt)
# result is type-safe Python object
```

### 6. **Performance & Scalability**

| Metric | n8n | LangGraph |
|--------|-----|-----------|
| **Execution Speed** | UI overhead + queue | Direct Python execution |
| **Horizontal Scaling** | Limited by n8n instance | Deploy multiple instances easily |
| **Resource Usage** | Full n8n server required | Lightweight FastAPI server |
| **Cold Start** | n8n must be running | Serverless-ready |

### 7. **Cost & Infrastructure**

**n8n:**
- Need to host n8n instance (Docker, VM, or n8n Cloud)
- $20-50/month minimum for hosting
- Limited by instance resources

**LangGraph:**
- Deploy to any Python environment
- Serverless options (AWS Lambda, Cloud Run)
- Pay only for execution time
- Can run locally for free

### 8. **Documentation & Onboarding**

**n8n:**
- Screenshot-based documentation
- "Import this workflow" approach
- Hard to explain logic changes

**LangGraph:**
- Code is documentation
- Comments explain complex logic
- Type hints show data structure
- Standard Python conventions

---

## Real-World Example: Workflow Evolution

### Day 1: Start with n8n
You build the workflow visually - takes 2 hours, works great!

### Week 2: Need to add email notification
n8n: Add email node, reconnect wires, test in UI
LangGraph: Add function, update graph, write test

### Month 3: Bug - wrong severity calculation
n8n: Click through execution logs, find the node, debug in UI
LangGraph: `git log`, find commit, see exact logic change in diff

### Month 6: New engineer joins
n8n: "Here's the n8n login, click around to understand"
LangGraph: `git clone`, read Python code, understand immediately

### Year 1: Need to scale to 1000s of repos
n8n: Scale up n8n instance, hit limitations
LangGraph: Deploy to Kubernetes, auto-scale based on load

---

## When to Use Each

### Use n8n when:
- ✅ Rapid prototyping needed
- ✅ Non-technical team members build workflows
- ✅ Simple integrations with common tools
- ✅ Low volume (< 100 executions/day)

### Use LangGraph when:
- ✅ Complex AI-powered workflows
- ✅ Need version control and testing
- ✅ Team has Python developers
- ✅ High volume or need to scale
- ✅ Custom business logic required
- ✅ Integration with existing Python codebase

---

## License

MIT

## Contributing

Feel free to open issues or submit pull requests for improvements.
