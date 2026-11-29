# Agentic QA Hub

**Turn a user story into a QA decision backed by evidence.** Agentic QA Hub brings together 37 numbered QA skills, a runnable Playwright suite, business-readable Gherkin results, and small Python examples for machine learning and LLM evaluation.

The remittance demo follows **PAY-101**, a story about a customer who retries a payment after an uncertain response. The business rule is that the retry must never create a second payment.

[Skill catalog](SKILL-CATALOG.md) · [Agent quickstart](CHAT-QUICKSTART.md) · [Remittance scenarios](remittance-quality-workbench/PAY-101.feature) · [Workflow](.github/workflows/remittance-quality.yml)

## From story to evidence

```mermaid
flowchart TD
    S["User story"] --> Q["QA Hub skills"]
    Q --> R["Risks, dependencies and scenarios"]
    R --> B["Playwright MCP explores the browser"]
    R --> P["Playwright agents draft automation"]
    B --> T["Playwright Test runs reviewed checks"]
    P --> T
    T --> E["Gherkin results and traces"]
    T --> G["GitHub Actions quality gate"]
    G -->|"Passes on main"| D["Temporary staging smoke"]
```

| Component | Responsibility | Outputs |
| --- | --- | --- |
| QA Hub | Assess requirements, dependencies, business risks and testability. Design scenarios and choose automation layers. | Story references, risks, cases and recommendations. |
| Playwright MCP | Give a compatible agent tools to interact with the running browser. | Browser tool calls and observed form behavior. |
| Playwright test agents | Planner explores and plans. Generator drafts tests. Healer investigates test failures and proposes or applies repairs. | Reviewable plan and test changes. |
| Playwright Test | Execute assertions against the application and capture failures. | Status, Given–When–Then outcome, HTML report and traces. |
| Python | Train a small classifier and separately check structured LLM evaluation examples. | Learned rule, missed duplicates, false alerts and evaluation output. |

## Run the complete workflow

1. **Analyze stories in the agent chat.** Attach the [sample story set](remittance-quality-workbench/STORIES.md) or retrieve your own stories. Open this repository in VS Code, choose the QA orchestrator, and open [the skill catalog](SKILL-CATALOG.md). Use **“Use skills 5, 9, 14, and 13 on PAY-101”** for a single story or **“Use skills 5, 9, 14, and 13 on all active stories”** for an existing list. Use 1 or 2 to collect stories from a configured connector.
2. **Review and execute automation.** Ask skill 13 to map the cases to the existing Playwright tests and identify gaps. Ask skill 30 to run the approved local suite if the agent has terminal access. Otherwise, open a terminal in the workbench and run `npm test`. New agent-designed cases require implementation and review before appearing in test results.
3. **Train and evaluate the Python classifier.** Follow the Windows commands in section 4. Review the threshold trade-off and held-out results, then inspect the example with different references.
4. **Open [ml/train.py]he evidence.** Start `npm start` in a workbench terminal and open [the workbench](http://127.0.0.1:4173/). Import the agent's JSON under **Agent work**. Open **Automated test results → Refresh results** for Passed, Failed, or Pending states and Given–When–Then details. In a separate terminal, `npm run report` opens Playwright's detailed report. In GitHub Actions, download **playwright-evidence** from the run summary.
5. **Use manual verification for triage.** Reproduce a failure on the form, check the API result, and compare it with the Playwright trace. The dashboard and test runner use separate local instances.

### Read stories from Jira Cloud or Azure DevOps

Use local Hub credentials or a read connector already configured in your agent client. In the local Hub, start by copying `.env.example` to `.env` in the repository root if it does not exist. Open [ml/train.py]hat local file and fill in the relevant fields.

| Skill | Credentials and scope | Example command with a connected client |
| --- | --- | --- |
| [1 · Jira Cloud](skills/jira-connection-and-story-discovery/SKILL.md) | Site URL, Atlassian account email, and API token in `JIRA_BASE_URL`, `JIRA_EMAIL`, and `JIRA_API_TOKEN`. The account needs access to the Jira project. | “Use skill 1 to retrieve story PAY-101.” |
| [2 · Azure DevOps](skills/azure-devops-connection-and-story-discovery/SKILL.md) | Organization URL, project, and a PAT with Work Items read access in `AZDO_ORG_URL`, `AZDO_PROJECT`, and `AZDO_PAT`. The PAT represents the account that created it. | “Use skill 2 to retrieve work item 12345.” |

Start the local Hub with Python 3.12 from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the local Hub](http://127.0.0.1:8000/), check **Integrations**, then open **Work item browser**. Select the provider, search with JQL or WIQL, and import the story. Give the agent the returned story or use its connected provider to retrieve it directly. Scope the token to the work required, keep `.env` local, and use connection results to distinguish a successful read from a blocked request.

## 1. Ask the QA Hub agent to analyze a story

1. Open [ml/train.py]he repository root in VS Code. Open [SKILL-CATALOG.md](SKILL-CATALOG.md) to see each number and its corresponding skill file.
2. Select the repository's QA orchestrator in your compatible agent chat. If the client requires manually supplied instructions, load [QA-Hub-Chat.md](QA-Hub-Chat.md) once.
3. Attach [PAY-101.feature](remittance-quality-workbench/PAY-101.feature) or paste its story and acceptance criteria. For Jira or Azure DevOps retrieval, use a configured read connector in the client.
4. Say **“Use skills 5, 9, 14, and 13 on PAY-101.”** Skill 5 analyzes dependencies, 9 analyzes risks, 14 designs tests and 13 recommends what to automate.
5. Ask the agent to save the findings as `remittance-quality-workbench/agent-work.json` using [agent-work.example.json](remittance-quality-workbench/agent-work.example.json) as the structure. Save the actual findings and cases in English. Keep reports containing internal work local.

| Ask | What to expect |
| --- | --- |
| **Show skills.** | Numbered catalog. |
| **Use skills 4, 26, 28, and 19 on this story.** | Ambiguities, QA access requirements, feasible outage simulation and proposed or approved nonfunctional metrics. |
| **Run a full STLC review for the active stories.** | Refinement, readiness, design, execution planning, evidence and release decisions. Work that needs additional access or evidence stays pending. |

## 2. Combine QA Hub with Playwright

Use the agent's reviewed AC2 scenario as the handoff. With the app running, ask an MCP-enabled client to open `http://127.0.0.1:4173/` and inspect **Run concurrent retry**. If Playwright's test agents are configured in your client, give Planner or Generator the same scenario and review the proposed locators, data and assertions before accepting a code change. When a failure is investigated, preserve the business assertion that only one transfer is created.

```gherkin
Scenario: Return one transfer for two identical requests
  Given a valid transfer amount and a new request reference
  When two requests use the same reference and amount at the same time
  Then one request creates a transfer and the other returns the existing transfer
  And both responses contain the same transfer ID
```

The API check expects HTTP 201 for creation and HTTP 200 for replay. The browser check verifies the result the customer sees. QA Hub supplies the business intent and the test runner supplies execution evidence.

## 3. Run and review the full suite

From the repository root in PowerShell:

```powershell
cd remittance-quality-workbench
npm ci
npx playwright install chromium
npm test
npm start
```

Open [the remittance page](http://127.0.0.1:4173/). Under **Agent work**, load the report generated by your agent. Under **Automated test results**, expand a check to see **Given / When / Then / Actual result**. Keep the dashboard open while Playwright runs on port 4174. Select **Refresh results** to load the latest run.

| Where | What to look for |
| --- | --- |
| [PAY-101.feature](remittance-quality-workbench/PAY-101.feature) | Expected business behavior in English. |
| [transfers.spec.ts](remittance-quality-workbench/tests/transfers.spec.ts) | API assertions, browser assertions and five invalid input examples. |
| `remittance-quality-workbench/results/gherkin.json` | Latest actual run used by the demo UI. |
| `npm run report` from `remittance-quality-workbench` | Detailed HTML report and links to available failure traces. |

The baseline suite contains 13 checks. Compare inputs and expected outcomes before claiming an agent-designed scenario is covered. An acceptance criterion can have several checks. Use a Page Object when browser controls are shared, fixtures for isolated setup, and data-driven cases for input coverage. Screenplay becomes useful when multiple roles share tasks across screens or channels.

## 4. Train ML and evaluate an LLM

```mermaid
flowchart TD
    A["Labeled synthetic transfers"] --> B["Train a decision tree"]
    B --> C["Predict on separate examples"]
    C --> D["Compare missed duplicates and false alerts"]
    D --> E["Review errors and improve data"]
    E --> B
```

From `remittance-quality-workbench`:

### Run the Python example on Windows

**Goal:** Train a decision tree on synthetic examples and see how well it flags possible duplicate transfers. The script runs from the terminal and prints its evaluation there.

1. **Open [ml/train.py]he right folder.** In Visual Studio Code, open the repository folder that contains this project's `remittance-quality-workbench` directory. Open **Terminal → New Terminal** and select **PowerShell**. If the terminal is at the repository root, enter the demo folder:

   ```powershell
   cd remittance-quality-workbench
   ```

   If your terminal path already ends in `remittance-quality-workbench`, stay there. Run `Get-ChildItem ml` and check that it lists `train.py` and `requirements.txt`.

2. **Check Python.** Run `py -3.12 --version`. Expect `Python 3.12.x`. If PowerShell cannot find `py` or reports that 3.12 is unavailable, install Python 3.12 for Windows with the Python launcher, open a new terminal, and repeat the check.

3. **Create a local Python environment (first run only).**

   ```powershell
   py -3.12 -m venv .ml-venv
   ```

   `py -3.12` selects Python 3.12. `-m venv` runs Python's virtual environment module. `.ml-venv` is the folder it creates inside `remittance-quality-workbench`. The environment keeps this project's libraries separate from other Python projects. The command can finish quietly. Run `Test-Path .\.ml-venv\Scripts\python.exe` and expect `True`.

4. **Install the libraries (first run and whenever the requirements change).**

   ```powershell
   .\.ml-venv\Scripts\python.exe -m pip install -r ml/requirements.txt
   ```

   This runs `pip` with the Python executable inside the new environment. The `-r` option reads the list of packages in `ml/requirements.txt`, including scikit-learn. Wait for the terminal prompt to return. You may see `Successfully installed` or `Requirement already satisfied`. If the script later reports `No module named 'sklearn'`, repeat this step and check the installation output. If it cannot find `ml/requirements.txt`, check your working directory in step 1.

5. **Train and evaluate the model (run whenever you want).**

   ```powershell
   .\.ml-venv\Scripts\python.exe ml/train.py
   ```

   This runs `train.py` using the installed libraries. The output lists 1,200 training, 400 validation, and 400 test examples. It selects a threshold on validation data, then prints missed duplicates, false alerts, precision, and recall on the held-out test data. The printed tree shows the learned rules. For the next run, return to `remittance-quality-workbench` and run only this command if the environment and dependencies are already in place.

The script trains a fresh classifier on each run. It prints the results in PowerShell. Playwright test results and the QA agent report are produced by their own commands.

Open [ml/train.py](remittance-quality-workbench/ml/train.py). The classifier uses reference, amount, recipient, and time between requests to score a possible duplicate. The `fit()` call trains the classifier. `predict_proba()` generates scores that are compared with the chosen threshold. The script compares the tree with an exact-match baseline on held-out synthetic data. The simulated data and review cost illustrate the workflow. In a real system, use a representative split and review errors by business impact. Persist the trained model and its feature schema if a later run needs to reuse the weights. This demo trains and evaluates on each invocation.

The QA agent uses a pretrained language model and authored skills. The Python decision tree is trained separately. [eval.py](remittance-quality-workbench/eval.py) checks a small labeled LLM evaluation set and can score answer codes, retrieval hits and citation IDs. To evaluate an actual model response, [use the live exercise](remittance-quality-workbench/PROMPT-CLAUDE.md), save its JSON and inspect the answer text against the source. The CI baseline uses a synthetic fixture to verify the evaluator. A production model gate would require candidate outputs, representative cases and agreed thresholds.

## 5. Configure CI/CD in the existing GitHub repository

**Continuous integration (CI)** runs automated checks whenever a change is proposed or merged. **Continuous delivery (CD)** takes a candidate that passed CI and verifies it in a delivery environment. This repository demonstrates CD with a temporary staging smoke test. The environment ends when the job finishes.

```mermaid
flowchart TD
    A["Push, pull request, schedule or manual run"] --> B["Install dependencies and Chromium"]
    B --> C["Run Playwright and the fixture evaluator"]
    C --> R["Save reports and traces"]
    C -->|"Passes on main"| P["Package the tested candidate"]
    P --> S["Start candidate and run staging smoke"]
```

### Install the workflow

For an existing installation, copy the new `remittance-quality-workbench/` directory and root workflow into the repository. If an older remittance workflow is present in the repository, remove that legacy file in the same commit to keep a single schedule. Move any agent reports you want to retain into the new workbench folder and keep them local.

1. On GitHub, open the repository's **Code** tab and select `main`.
2. If `.github/workflows/remittance-quality.yml` exists, open it and use the pencil to edit it. Otherwise, select **Add file → Create new file** and enter that exact path. The workflow belongs under the repository root.
3. Paste the provided workflow, select **Commit directly to main** if permitted, and commit. If branch protections require review, merge through a pull request.
4. Open **Actions → Playwright QA → Run workflow**, choose `main` and run it. Leave **Simulate duplicate remittance regression** unchecked for the first run.
5. Open [ml/train.py]he run. Under **quality**, inspect the Playwright step, then download **playwright-evidence** from **Summary → Artifacts**. Confirm that **staging-smoke** ran. Repeat manually with the regression option checked to show a failed check and the skipped delivery job.

### Change the execution hours

The provided schedule runs Monday through Friday at **7:17 a.m. and 6:17 p.m. Colombia time**. Edit the existing `schedule` inside `on` and commit it to the default branch.

```yaml
  schedule:
    - cron: '17 7,18 * * 1-5'
      timezone: America/Bogota
```

Read the five fields as **minute, hour, day of month, month, day of week**.

| Schedule in Colombia | Cron expression |
| --- | --- |
| Monday–Friday at 7:17 a.m. and 6:17 p.m. | `17 7,18 * * 1-5` |
| Every day at 8:15 p.m. | `15 20 * * *` |
| Mondays at 9:30 a.m. | `30 9 * * 1` |

A manual run verifies that the jobs work. A later run labeled **schedule** verifies that the trigger fired. GitHub may queue scheduled runs during busy periods. Check that the workflow is active and present on the default branch if the scheduled run does not appear. See [GitHub Actions trigger documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Adopt the workflow in another project

1. Open [ml/train.py]he target repository in your agent client and provide the story, acceptance criteria, relevant contracts, and approved test environment.
2. Start with dependency analysis, risk analysis, and test design. Add specialized skills for the interfaces, data, or nonfunctional requirements in scope.
3. Review proposed scenarios and assign stable identifiers before implementing browser or API checks. Use a small executable suite to confirm setup and reporting before expanding coverage.
4. Configure the target repository's workflow paths, test command, schedule, and artifact retention. Verify one manual run before relying on scheduled execution.
5. Review failed and blocked checks, confirm coverage against acceptance criteria, and use the outcomes to refine the next iteration.

Use the remittance application as a runnable reference. Keep project-specific credentials, work items, test data, and generated reports in their approved locations.

## Verify a failure and report quality impact

Open **Manual API verification** to repeat an acceptance criterion with explicit HTTP requests and responses. The workbench also renders an exportable **Quality impact report** with risk mitigation, residual risk, verified pre-release defects and production escapes. See [manual verification and reporting](remittance-quality-workbench/README.md#reproduce-a-failed-scenario-manually) for the commands and evidence requirements.
