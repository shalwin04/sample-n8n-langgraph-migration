"""
FastAPI server to handle GitHub webhooks and trigger the LangGraph workflow.
Equivalent to the 'GitHub Trigger' node in n8n.
"""

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
import hmac
import hashlib
import os
from typing import Optional
import asyncio
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from workflow import process_github_issue

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="GitHub Issue Classifier", version="1.0.0")


def verify_github_signature(payload: bytes, signature: str, secret: str) -> bool:
    """
    Verify that the webhook request came from GitHub
    """
    if not signature:
        return False

    hash_object = hmac.new(
        secret.encode('utf-8'),
        msg=payload,
        digestmod=hashlib.sha256
    )
    expected_signature = "sha256=" + hash_object.hexdigest()

    return hmac.compare_digest(expected_signature, signature)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "GitHub Issue Classifier",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.post("/webhook/github")
async def github_webhook(
    request: Request,
    x_github_event: Optional[str] = Header(None),
    x_hub_signature_256: Optional[str] = Header(None)
):
    """
    GitHub webhook endpoint to receive issue events
    Triggers the LangGraph workflow when a new issue is created
    """
    # Read the raw body for signature verification
    body = await request.body()

    # Verify webhook signature (optional but recommended)
    webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")
    if webhook_secret:
        if not verify_github_signature(body, x_hub_signature_256 or "", webhook_secret):
            logger.warning("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid signature")

    # Parse JSON payload
    payload = await request.json()

    # Only process issue events
    if x_github_event != "issues":
        logger.info(f"Ignoring event type: {x_github_event}")
        return {"status": "ignored", "reason": "not an issue event"}

    # Only process when issues are opened
    action = payload.get("action")
    if action != "opened":
        logger.info(f"Ignoring issue action: {action}")
        return {"status": "ignored", "reason": f"action is {action}, not opened"}

    # Extract issue information
    issue = payload.get("issue", {})
    repository = payload.get("repository", {})

    issue_number = issue.get("number")
    repo_full_name = repository.get("full_name")

    if not issue_number or not repo_full_name:
        logger.error("Missing issue number or repository name")
        raise HTTPException(status_code=400, detail="Invalid payload")

    logger.info(f"Received new issue #{issue_number} from {repo_full_name}")

    # Trigger the workflow asynchronously
    asyncio.create_task(process_github_issue(repo_full_name, issue_number))

    return {
        "status": "accepted",
        "issue_number": issue_number,
        "repository": repo_full_name,
        "message": "Issue processing started"
    }


@app.post("/webhook/github/test")
async def test_webhook(request: Request):
    """
    Test endpoint for manual workflow triggering (no signature verification)
    Useful for testing without setting up GitHub webhooks

    Example payload:
    {
        "repository": "owner/repo",
        "issue_number": 123
    }
    """
    payload = await request.json()

    repository = payload.get("repository")
    issue_number = payload.get("issue_number")

    if not repository or not issue_number:
        raise HTTPException(
            status_code=400,
            detail="Missing 'repository' or 'issue_number' in payload"
        )

    logger.info(f"Test: Processing issue #{issue_number} from {repository}")

    # Trigger the workflow
    asyncio.create_task(process_github_issue(repository, issue_number))

    return {
        "status": "accepted",
        "issue_number": issue_number,
        "repository": repository,
        "message": "Test workflow started"
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")

    logger.info(f"Starting server on {host}:{port}")

    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
