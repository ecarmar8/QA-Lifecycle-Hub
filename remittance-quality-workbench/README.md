# Agentic QA Hub | Remittance demo

This project uses synthetic transfers. It can live in the `remittance-quality-workbench` folder of your existing Agentic QA Hub repository.

## Open [ml/train.py]he browser demo

1. In VS Code, open the folder containing `package.json` and `app.cjs`.
2. Select **Terminal → New Terminal** and run `npm ci`.
3. Run `npm start` and keep the terminal open.
4. Open [http://127.0.0.1:4173/](http://127.0.0.1:4173/).
5. Click **Send remittance** to create a synthetic transfer, or **Run concurrent retry** to send two requests with the same amount and key. The scenario panel shows **Given**, **When**, **Then**, and the **Actual result**. A successful retry shows HTTP 201 and HTTP 200 with the same transfer ID.

To show the failure, stop the server with Ctrl+C and restart it with the regression enabled:

```powershell
$env:DEMO_BUG = '1'
npm start
```

Click **Run concurrent retry** again. The panel reports a failure, showing HTTP 201 twice and two different IDs. Stop the server, then run `Remove-Item Env:DEMO_BUG` to restore normal behavior.

## Use Agentic QA Hub with Playwright MCP

With the app running, open your MCP-enabled agent in VS Code and reference the Hub's `QA-Hub-Chat.md` and this demo's `PAY-101.feature`. Ask:

> Use skills 14 and 13 on PAY-101. Explore the transfer form at http://127.0.0.1:4173/ with Playwright MCP.

Skill 14 designs test cases and skill 13 chooses what to automate. Use the MCP tool calls to show what the agent observed in the browser. Use Playwright Test to run the repeatable assertions.

## Run the Playwright suite

The manual workbench can stay open on port 4173. Playwright starts a separate app on port 4174. Run these commands from the folder containing `package.json`:

```powershell
npx playwright install chromium
npm test
npx playwright test -g AC2
npm run report
```

`PAY-101.feature` contains the English Gherkin scenarios. The TypeScript suite implements the assertions. The AC2 steps appear as Given, When, and Then in the report. A failure retains a trace. To run the intentional failure in Playwright, set `$env:DEMO_BUG = '1'`, run `npx playwright test -g AC2`, then clear the variable.

## GitHub Actions

The [repository workflow](../.github/workflows/remittance-quality.yml) runs the quality checks and saves the results. After CI passes on main, it runs a smoke check on the tested package in a temporary runner.


## Show automated results in Gherkin

Keep the demo server open. In a second terminal in this folder, run `npm test`, then select **Refresh results** on the remittance page. Under **Automated test results**, expand a scenario to read **Given**, **When**, **Then**, and **Actual result**. The summary shows how many checks passed in the latest run. A filtered run such as `-g AC2` replaces the results with that run's smaller set. Run the full suite again to restore the full set of 13 checks.

The page reads `results/gherkin.json`, which Playwright writes at the end of the run. The HTML report remains available through `npm run report` for technical details and traces.

## Show your agents' work in the same browser

1. In VS Code, provide PAY-101 and `agent-work.example.json` as context to the QA Hub agent.
2. Say: **“Use skills 5, 9, 14, and 13 on PAY-101. Save the findings as agent-work.json using the example structure.”** Skill 5 analyzes dependencies, skill 9 assesses risk, skill 14 designs tests, and skill 13 recommends an automation strategy. In a chat without file access, save the returned JSON yourself.
3. On the page, under **Agent work**, select `agent-work.json`. Expand each section. The reference next to each item links it to an acceptance criterion. The designed cases use Given, When, and Then.
4. To verify the import, load `agent-work.example.json`. The page identifies it as a worked example. Load a generated report to review findings from a specific story.
5. Open **Automated test results** below it to show what Playwright actually ran.

## Explain the skill numbers and coverage

Open [ml/train.py]he repository root's `SKILL-CATALOG.md` in VS Code. This catalog matches the numbered list in `QA-Hub-Chat.md`. Each number points to the corresponding `SKILL.md` in Agentic QA Hub.

Under **Agent work**, the count comes from the cases in the imported agent report. Under **Automated test results**, the count comes from the Playwright checks that ran. AC1, AC2, and AC3 have one check each. AC4 has five inputs. An additional browser check verifies the AC2 result panel. Match acceptance criteria first, then evaluate the Given, When, and Then for each designed case. A shared criterion does not prove the designed case was automated. Ask the agent to use skill 25 to document coverage gaps in its review.

## Train a small ML model in Python

Run from the demo folder in the existing repository:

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

Open `ml/train.py`. Start with the synthetic inputs and labels, point to `model.fit(x_train, y_train)`, and show the baseline and test results. The output compares the model with an exact-match baseline and shows how validation selects a decision threshold before held-out evaluation. Production validation would need representative examples, more features, and a separate evaluation set with realistic variation. This is a classifier, a common type of machine learning. Fine-tuning a language model uses text tokens and updates the parameters of a pretrained language model.

> I give the model labeled examples, fit a small decision tree, and compare it with a baseline on separate examples. I show missed duplicates and false alerts because those errors matter to the business.

## Reproduce a failed scenario manually

1. Run `npm start` and open [the workbench](http://127.0.0.1:4173/).
2. Under **Automated test results**, expand the failed check and choose **Reproduce this scenario**, or select AC3 directly under **Manual API verification**.
3. Click **Run selected scenario**. AC3 sends one USD 250.00 request, reuses the same reference for USD 500.00, then reads the original record. Expect **201 → 409 → 200** and an unchanged amount of 25,000 cents. Inspect the full request and response transcript.
4. For AC7, the first response is simulated locally. For AC8, use the browser form to enter the invalid amount, read the English validation, then correct it. The manual harness reports its own outcome. Automated evidence comes from Playwright.

## Export the management report

Click **Quality impact report** in the workbench to view the current release evidence. Each KPI shows an individual bar, its underlying counts, and the formula beside it. When the chart has no denominator, it explains that no records are available. The bar tooltips show counts and percentages, and the table shows the evidence behind each risk or defect.

After creating your release evidence file, open a terminal in this directory to produce a standalone HTML report:

```powershell
npm run report:impact
```

Open `quality-impact.html` in your browser. To report a real release, copy `quality-impact.sample.json` to a local `quality-impact-data.json`. Replace the release, observation window, source, risks, defect outcomes and evidence with reviewed records. Use unique IDs, and record a mitigation or verified fix only when supported by evidence. Keep sensitive data local. Then run:

```powershell
npm run report:impact -- quality-impact-data.json quality-impact.html
```

To preview that dataset in the workbench, set `$env:QUALITY_IMPACT_DATA = 'quality-impact-data.json'` before `npm start`. The built-in sample shows synthetic numbers, including a simulated escaped defect. The GitHub Actions evidence artifact includes the actual Playwright outputs. Use the same release and observation window for the defect counts and rate.

### Select a manual scenario and supply release evidence

The scenario selector includes every acceptance criterion and all five AC4 input variations. The **Reproduce this scenario** button opens the selected automated result in the manual harness. AC8 opens the browser form for field validation.

**Quality impact report** and `npm run report:impact` read `quality-impact-data.json` by default. Without that file the page asks for evidence and the export exits with an error. Use `quality-impact.sample.json` only to learn the schema or opt into a synthetic preview. Populate the real input from reviewed risk and defect records for the same release and observation window. Use one record per unique ID and provide evidence for classifications. Run the export again after updating the input. Playwright and CI produce execution evidence, which must be linked to reviewed records before it contributes to management indicators.

### Generate KPI evidence with skill 34

After the Playwright run, open the approved release records and the latest test evidence in your agent client. Add the actual risk register, defect records, release scope, and production observation window to the context. Ask:

> Use skill 34 to prepare KPI evidence for this release.

Review the generated `quality-impact-data.json` before using it for reporting. Reload **Quality impact report** to see the calculated KPIs, charts, formulas, and evidence gaps. The escape rate stays unavailable until production evidence has been reviewed for the stated window. Run `npm run report:impact` to export the HTML report.

### Trace a risk to the exact case

Open `scenario-catalog.json` to see the 13 implemented case IDs, layers, and Given–When–Then expectations. Playwright uses these IDs in titles and reports, and the manual selector uses the same catalog. For example, `PAY-101-AC2-API` checks concurrent API requests and `PAY-101-AC2-BROWSER` checks what the customer sees. Browser reproduction is guided and remains separate evidence from an automated run.

Ask the agent to describe the failure mode and impact for each designed case. It can propose a mapping with `caseIds` when the exact layer, inputs and assertions match. An unmapped proposal is a coverage gap. On the results page, cases outside the latest run appear as pending. To focus on one case, run `npx playwright test -g PAY-101-AC3-API`.

For management KPIs, supply reviewed release records and cite the exact case ID and execution where they support each record. A browser simulation demonstrates browser behavior under the simulated condition. Unverified production behavior remains a gap. The impact report shows optional linked case IDs next to the source evidence and keeps the escape rate unavailable when production evidence is incomplete.
