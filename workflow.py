"""
LangGraph workflow for GitHub issue classification and routing.
Converts the n8n workflow to a stateful graph-based implementation.
"""

from typing import TypedDict, Literal, Annotated, Optional
from langgraph.graph import StateGraph, END
from langchain_anthropic import ChatAnthropic
from github import Github
import httpx
import logging
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WorkflowState(TypedDict, total=False):
    """State that flows through the workflow"""
    issue_number: int
    issue_title: str
    issue_body: str
    issue_url: str
    repository: str
    classification: str  # bug, feature, question
    severity: str  # low, medium, high, critical
    action: str  # auto_reply, jira, ci_cd, escalate
    _prompt: str  # Internal: prompt for LLM classification


def get_issue_details(state: WorkflowState) -> WorkflowState:
    """
    Node 1: Fetch GitHub issue details
    Equivalent to 'Get Issue' node in n8n
    """
    logger.info(f"Fetching issue #{state['issue_number']} from {state['repository']}")

    try:
        github_token = os.getenv("GITHUB_TOKEN")
        g = Github(github_token)
        repo = g.get_repo(state["repository"])
        issue = repo.get_issue(state["issue_number"])

        state["issue_title"] = issue.title
        state["issue_body"] = issue.body or ""
        state["issue_url"] = issue.html_url

        logger.info(f"Issue fetched: {issue.title}")
        return state
    except Exception as e:
        logger.error(f"Error fetching issue: {e}")
        raise


def prepare_prompt(state: WorkflowState) -> WorkflowState:
    """
    Node 2: Prepare the prompt for LLM classification
    Equivalent to 'Prepare Prompt' node in n8n
    """
    logger.info("Preparing prompt for LLM classification")

    # Store prompt in state for LLM node
    state["_prompt"] = f"""Analyze this GitHub issue and provide classification:

Title: {state['issue_title']}
Body: {state['issue_body']}

Classify the issue into one of these categories:
- bug: Something is broken or not working as expected
- feature: Request for new functionality
- question: User asking for help or clarification

Estimate severity:
- low: Minor issue, cosmetic, or simple question
- medium: Affects some users or moderate complexity
- high: Affects many users or core functionality
- critical: System down or security issue

Respond in this exact format:
CLASSIFICATION: [bug/feature/question]
SEVERITY: [low/medium/high/critical]
"""

    return state


def llm_classifier(state: WorkflowState) -> WorkflowState:
    """
    Node 3: Use LLM to classify the issue
    Equivalent to 'LLM Classifier' node in n8n
    """
    logger.info("Classifying issue with LLM")

    try:
        # Use Claude Haiku 4.5 - fastest model with good intelligence for classification
        model_name = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
        llm = ChatAnthropic(
            model=model_name,
            temperature=0
        )
        logger.info(f"Using model: {model_name}")

        response = llm.invoke(state["_prompt"])
        content = response.content

        # Parse LLM response
        classification = None
        severity = None

        for line in content.split("\n"):
            if "CLASSIFICATION:" in line:
                classification = line.split(":")[-1].strip().lower()
            elif "SEVERITY:" in line:
                severity = line.split(":")[-1].strip().lower()

        state["classification"] = classification or "question"
        state["severity"] = severity or "low"

        logger.info(f"Classification: {state['classification']}, Severity: {state['severity']}")
        return state
    except Exception as e:
        logger.error(f"Error in LLM classification: {e}")
        # Default classification on error
        state["classification"] = "question"
        state["severity"] = "low"
        return state


def decide_action(state: WorkflowState) -> str:
    """
    Conditional edge: Decide which action to take based on classification
    Equivalent to 'Decision' node in n8n

    Returns the next node to execute
    """
    classification = state["classification"]
    severity = state["severity"]

    logger.info(f"Deciding action for {classification} with {severity} severity")

    # Decision logic
    if classification == "question" and severity == "low":
        state["action"] = "auto_reply"
        return "auto_reply"
    elif classification == "bug" and severity in ["high", "critical"]:
        state["action"] = "ci_cd"
        return "trigger_ci"
    elif classification == "feature" or (classification == "bug" and severity == "medium"):
        state["action"] = "jira"
        return "create_jira"
    else:
        state["action"] = "escalate"
        return "escalate_to_human"


def auto_reply_node(state: WorkflowState) -> WorkflowState:
    """
    Node 4a: Auto-reply to the issue
    Equivalent to 'Auto Reply' node in n8n
    """
    logger.info("Posting auto-reply to GitHub issue")

    try:
        github_token = os.getenv("GITHUB_TOKEN")
        g = Github(github_token)
        repo = g.get_repo(state["repository"])
        issue = repo.get_issue(state["issue_number"])

        reply = f"""Thank you for your question!

This appears to be a general inquiry. Our team will review it and get back to you soon.

In the meantime, you might find helpful information in our documentation.

---
*This is an automated response based on issue classification.*
"""

        issue.create_comment(reply)
        logger.info("Auto-reply posted successfully")
    except Exception as e:
        logger.error(f"Error posting auto-reply: {e}")

    return state


def create_jira_ticket(state: WorkflowState) -> WorkflowState:
    """
    Node 4b: Create Jira ticket
    Equivalent to 'Create Jira' node in n8n
    """
    logger.info("Creating Jira ticket")
    logger.info(f"[JIRA] Would create ticket for: {state['issue_title']}")
    logger.info(f"[JIRA] Type: {state['classification']}, Severity: {state['severity']}")
    logger.info(f"[JIRA] Issue URL: {state['issue_url']}")

    return state


def trigger_ci_workflow(state: WorkflowState) -> WorkflowState:
    """
    Node 4c: Trigger CI/CD fix workflow
    Equivalent to 'Trigger CI' node in n8n
    """
    logger.info("Triggering CI/CD workflow")

    ci_webhook_url = os.getenv("CI_WEBHOOK_URL")

    # Check if URL is configured and not a placeholder
    if not ci_webhook_url or "your-ci-system" in ci_webhook_url:
        logger.info("[CI/CD] No CI/CD webhook configured (using placeholder)")
        logger.info(f"[CI/CD] Would trigger workflow for critical bug")
        logger.info(f"[CI/CD] Issue: {state['issue_url']}")
        logger.info(f"[CI/CD] Severity: {state['severity']}")
        return state

    # Try to trigger real webhook
    try:
        with httpx.Client() as client:
            response = client.post(
                ci_webhook_url,
                json={
                    "issue_number": state["issue_number"],
                    "repository": state["repository"],
                    "severity": state["severity"],
                    "issue_url": state["issue_url"]
                },
                timeout=10.0
            )
            logger.info(f"CI/CD triggered successfully: {response.status_code}")
    except Exception as e:
        logger.error(f"Error triggering CI/CD webhook: {e}")
        logger.info(f"[CI/CD] Failed to trigger for issue: {state['issue_url']}")

    return state


def escalate_to_human(state: WorkflowState) -> WorkflowState:
    """
    Node 4d: Escalate to human via Slack
    Equivalent to 'Slack Notify' node in n8n
    """
    logger.info("Escalating to human")
    logger.info(f"[SLACK] Alert: New issue requires attention")
    logger.info(f"[SLACK] Title: {state['issue_title']}")
    logger.info(f"[SLACK] Classification: {state['classification']}, Severity: {state['severity']}")
    logger.info(f"[SLACK] URL: {state['issue_url']}")

    return state


def build_workflow() -> StateGraph:
    """
    Build the LangGraph workflow
    """
    # Create the graph
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("get_issue", get_issue_details)
    workflow.add_node("prepare_prompt", prepare_prompt)
    workflow.add_node("llm_classifier", llm_classifier)
    workflow.add_node("auto_reply", auto_reply_node)
    workflow.add_node("create_jira", create_jira_ticket)
    workflow.add_node("trigger_ci", trigger_ci_workflow)
    workflow.add_node("escalate_to_human", escalate_to_human)

    # Define the flow
    workflow.set_entry_point("get_issue")
    workflow.add_edge("get_issue", "prepare_prompt")
    workflow.add_edge("prepare_prompt", "llm_classifier")

    # Conditional routing after classification
    workflow.add_conditional_edges(
        "llm_classifier",
        decide_action,
        {
            "auto_reply": "auto_reply",
            "create_jira": "create_jira",
            "trigger_ci": "trigger_ci",
            "escalate_to_human": "escalate_to_human"
        }
    )

    # All action nodes end the workflow
    workflow.add_edge("auto_reply", END)
    workflow.add_edge("create_jira", END)
    workflow.add_edge("trigger_ci", END)
    workflow.add_edge("escalate_to_human", END)

    return workflow.compile()


async def process_github_issue(repository: str, issue_number: int):
    """
    Main entry point to process a GitHub issue
    """
    logger.info(f"Processing GitHub issue #{issue_number} from {repository}")

    # Initialize state
    initial_state: WorkflowState = {
        "issue_number": issue_number,
        "repository": repository,
        "issue_title": "",
        "issue_body": "",
        "issue_url": "",
        "classification": "",
        "severity": "",
        "action": ""
    }

    # Build and run workflow
    app = build_workflow()
    final_state = await app.ainvoke(initial_state)

    logger.info(f"Workflow completed. Action taken: {final_state.get('action')}")
    return final_state
