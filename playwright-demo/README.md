# Agentic QA Hub | Remittance demo

This project uses synthetic transfers. It can live in the `playwright-demo` folder of your existing Agentic QA Hub repository.

## Open the browser demo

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

> Use skills 5 and 9 on PAY-101. Explore the transfer form at http://127.0.0.1:4173/ with Playwright MCP.

Skill 5 designs test cases and skill 9 chooses what to automate. Use the MCP tool calls to show what the agent observed in the browser. Use Playwright Test to run the repeatable assertions.

## Run the Playwright suite

Stop the manual server with Ctrl+C first. Run these commands from the folder containing `package.json`:

```powershell
npx playwright install chromium
npm test
npx playwright test -g AC2
npm run report
```

`PAY-101.feature` contains the English Gherkin scenarios. The TypeScript suite implements the assertions. The AC2 steps appear as Given, When, and Then in the report. A failure retains a trace. To run the intentional failure in Playwright, set `$env:DEMO_BUG = '1'`, run `npx playwright test -g AC2`, then clear the variable.

## GitHub Actions

The demo workflow runs the quality checks, saves test evidence, and runs a smoke check on the tested package in a temporary runner after CI passes on main. For a copy under `playwright-demo/` in an existing repository, place the workflow at `.github/workflows/playwright-demo.yml` in the repository root. Set the quality job's `defaults.run.working-directory` to `playwright-demo`, set `cache-dependency-path` to `playwright-demo/package-lock.json`, and prefix the quality job's artifact paths with `playwright-demo/`. Keep `app.cjs` and `smoke.cjs` together in the candidate artifact.


## Show automated results in Gherkin

Stop the demo server with Ctrl+C. Run `npm test` to execute all nine checks, then run `npm start` and reopen the remittance page. Under **Automated test results**, expand a scenario to read **Given**, **When**, **Then**, and **Actual result**. The summary shows how many checks passed in the latest run. A filtered run such as `-g AC2` replaces the results with that run's smaller set. Run the full suite again to restore the full set of nine checks.

The page reads `results/gherkin.json`, which Playwright writes at the end of the run. The HTML report remains available through `npm run report` for technical details and traces.

## Show your agents' work in the same browser

1. In VS Code, provide PAY-101 and `agent-work.example.json` as context to the QA Hub agent.
2. Say: **“Use skills 3, 4, 5, and 9 on PAY-101. Save the findings as agent-work.json using the example structure.”** Skill 3 analyzes dependencies, skill 4 assesses risk, skill 5 designs tests, and skill 9 recommends an automation strategy. In a chat without file access, save the returned JSON yourself.
3. On the page, under **Agent work**, select `agent-work.json`. Expand each section. The reference next to each item links it to an acceptance criterion. The designed cases use Given, When, and Then.
4. To verify the import, load `agent-work.example.json`. The page identifies it as a worked example. Load a generated report to review findings from a specific story.
5. Open **Automated test results** below it to show what Playwright actually ran.

## Explain the skill numbers and coverage

Open the repository root's `SKILL-CATALOG.md` in VS Code. This catalog matches the numbered list in `QA-Hub-Chat.md`. Each number points to the corresponding `SKILL.md` in Agentic QA Hub.

Under **Agent work**, the count comes from the cases in the imported agent report. Under **Automated test results**, the count comes from the Playwright checks that ran. AC1, AC2, and AC3 have one check each. AC4 has five inputs. An additional browser check verifies the AC2 result panel. Match acceptance criteria first, then evaluate the Given, When, and Then for each designed case. A shared criterion does not prove the designed case was automated. Ask the agent to use skill 7 to document coverage gaps in its review.

## Train a small ML model in Python

Run from the demo folder in the existing repository:

### Run the Python example on Windows

**Goal:** Train a decision tree on synthetic examples and see how well it flags possible duplicate transfers. The script runs from the terminal and prints its evaluation there.

1. **Open the right folder.** In Visual Studio Code, open the repository folder that contains this project's `playwright-demo` directory. Open **Terminal → New Terminal** and select **PowerShell**. If the terminal is at the repository root, enter the demo folder:

   ```powershell
   cd playwright-demo
   ```

   If your terminal path already ends in `playwright-demo`, stay there. Run `Get-ChildItem ml` and check that it lists `train.py` and `requirements.txt`.

2. **Check Python.** Run `py -3.12 --version`. Expect `Python 3.12.x`. If PowerShell cannot find `py` or reports that 3.12 is unavailable, install Python 3.12 for Windows with the Python launcher, open a new terminal, and repeat the check.

3. **Create a local Python environment (first run only).**

   ```powershell
   py -3.12 -m venv .ml-venv
   ```

   `py -3.12` selects Python 3.12. `-m venv` runs Python's virtual environment module. `.ml-venv` is the folder it creates inside `playwright-demo`. The environment keeps this project's libraries separate from other Python projects. The command can finish quietly. Run `Test-Path .\.ml-venv\Scripts\python.exe` and expect `True`.

4. **Install the libraries (first run and whenever the requirements change).**

   ```powershell
   .\.ml-venv\Scripts\python.exe -m pip install -r ml/requirements.txt
   ```

   This runs `pip` with the Python executable inside the new environment. The `-r` option reads the list of packages in `ml/requirements.txt`, including scikit-learn. Wait for the terminal prompt to return. You may see `Successfully installed` or `Requirement already satisfied`. If the script later reports `No module named 'sklearn'`, repeat this step and check the installation output. If it cannot find `ml/requirements.txt`, check your working directory in step 1.

5. **Train and evaluate the model (run whenever you want).**

   ```powershell
   .\.ml-venv\Scripts\python.exe ml/train.py
   ```

   This runs `train.py` using the installed libraries. The output lists eight training examples and four evaluation examples. The baseline misses two duplicates. The decision tree flags both with zero false alerts on this small synthetic evaluation set. The printed tree shows the rules learned from the data. For the next run, return to `playwright-demo` and run only this command if the environment and dependencies are already in place.

The script trains a fresh classifier on each run. It prints the results in PowerShell. Playwright test results and the QA agent report are produced by their own commands.

Open `ml/train.py`. Start with the synthetic inputs and labels, point to `model.fit(x_train, y_train)`, and show the baseline and test results. The baseline misses two duplicates. The tree flags both with no false alerts on these four examples. The test rows are separate examples with overlapping feature patterns, so this illustrates training and evaluation mechanics. Production validation would need representative examples, more features, and a separate evaluation set with realistic variation. This is a classifier, a common type of machine learning. Fine-tuning a language model uses text tokens and updates the parameters of a pretrained language model.

> I give the model labeled examples, fit a small decision tree, and compare it with a baseline on separate examples. I show missed duplicates and false alerts because those errors matter to the business.
