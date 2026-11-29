# Agentic QA Hub Enterprise

A local FastAPI and SQLite QA workspace and a repository-based agent workflow. Open `SKILL-CATALOG.md` in VS Code to find all 35 numbered skills. Each link opens the corresponding `SKILL.md`, where the same number appears below the title.

## Work with the agent in VS Code

Open this repository as a folder. Select the repository's QA orchestrator in a compatible agent chat. If the client uses manually supplied instructions, load `QA-Hub-Chat.md` once. Paste a story, reference a story file, or use an authorized read connector to retrieve it.

- “Show skills.”
- “Use skills 14, 15, 17, 18, and 19 on this story.”
- “Use skills 5, 6, and 24 on this story.”
- “Run a full STLC review for the active stories.”

See `CHAT-QUICKSTART.md` for usage and rehearsal. The agent workflow reads the repository skills or the embedded instructions in the portable chat file. In the FastAPI workspace, the existing analysis, evidence, and triage workflows load their configured roles. Use the repository agent for explicit numbered selection and full lifecycle review.

## Start the local workspace on Windows

Use Python 3.12 and run these commands from this folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the local workspace](http://127.0.0.1:8000). The local mode applies QA rules without model credentials. Back up `data/` and preserve the SQLite database if updating an existing installation.

## Configure integrations

- Set `QA_REVIEWER_USER` and `QA_REVIEWER_PASSWORD` before importing project data. This local pilot uses one reviewer account.
- For Jira Cloud, configure `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, and the project's `JIRA_ACCEPTANCE_FIELD` if needed. Verify `JIRA_TEST_ISSUE_TYPE` and `JIRA_BUG_ISSUE_TYPE`. Projects using Xray, Zephyr, or additional mandatory fields may need adapters or configuration.
- For Azure DevOps, configure `AZDO_ORG_URL`, `AZDO_PROJECT`, `AZDO_PAT`, and `AZDO_ACCEPTANCE_FIELD` if needed. Verify access and available work item types.
- Restart the workspace. Check **Integrations**, then use **Work item browser** to search with JQL or WIQL and import a story. Review its description and acceptance criteria before analysis.
- Supply any existing regression cases to **QA analysis** using entries such as `{"id":"TC-40","title":"Approved payment","stories":["PAY-123"],"automated":true}`. Review analyses, cases, and defect drafts in **Approval queue**. Keep external writes disabled during demonstrations.
- To enable approved external writes, set `QA_EXTERNAL_WRITES=true` and use a reviewer password of at least 16 characters. Verify on a test project with scoped permissions. If a review is stuck in `publishing` or `needs_reconciliation`, inspect the destination before drafting another write.
- For model-assisted analysis in the workspace, configure `AI_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, and `ANTHROPIC_MODEL`. Use authorized data and redact secrets and personal information. The **Audit log** records decisions and actions. A shared deployment requires individual identities, authorization, HTTPS, and secrets management.

## Demonstrate Playwright and Python

Open `playwright-demo/README.md`. The remittance page displays imported agent findings and executed Playwright results in plain English. The numbered skill catalog is in VS Code. The Python example trains and evaluates a small decision tree on synthetic data.
