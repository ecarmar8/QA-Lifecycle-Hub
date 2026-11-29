const catalog = require('./scenario-catalog.json');
const { renderQualityImpact } = require('./quality-impact.cjs');
const { readFile } = require('node:fs/promises');
const { join } = require('node:path');
const { createServer } = require('node:http');

const transfers = new Map();
const idempotency = new Map();
const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Remittance QA Demo</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #edf3f8; color: #162839; font: 16px/1.55 system-ui, sans-serif; }
  header { background: #13293d; color: white; }
  .wrap { max-width: 1040px; margin: auto; padding: 20px clamp(18px, 4vw, 40px); }
  header .wrap { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px; }
  header span { color: #c1d3e3; }
  h1 { font-size: clamp(2rem, 5vw, 3rem); line-height: 1.1; margin: 24px 0 8px; letter-spacing: -.04em; }
  h2 { margin: 0 0 12px; font-size: 1.25rem; }
  p { margin: 0 0 16px; }
  .grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); gap: 18px; margin-top: 24px; }
  section { background: white; border: 1px solid #d3dfe9; border-radius: 16px; padding: clamp(16px, 3vw, 26px); box-shadow: 0 8px 24px #13293d0b; }
  label { display: block; font-weight: 650; margin-bottom: 6px; }
  input, button { font: inherit; border-radius: 8px; padding: 10px 12px; }
  input { width: 100%; border: 1px solid #839bad; color: inherit; margin-bottom: 14px; }
  .actions { display: flex; flex-wrap: wrap; gap: 10px; }
  button { cursor: pointer; border: 1px solid #0c5265; color: white; background: #0c5265; font-weight: 650; }
  button.secondary { color: #0c5265; background: white; }
  button:disabled { opacity: .65; cursor: wait; }
  :focus-visible { outline: 3px solid #2774ab; outline-offset: 3px; }
  .status { margin: 16px 0 0; font-weight: 650; }
  .status[data-state=pass] { color: #166044; }
  .status[data-state=fail] { color: #a52839; }
  dl { margin: 0; }
  dt { font-weight: 750; color: #0c5265; }
  dd { margin: 2px 0 14px; overflow-wrap: anywhere; }
  dd:last-child { margin-bottom: 0; }
  .suite { margin-top: 18px; }
  .suite header { background: transparent; color: inherit; display: flex; align-items: start; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
  .badge { display: inline-block; padding: 2px 10px; margin-right: 8px; border-radius: 999px; font-size: .85rem; font-weight: 700; }
  .badge[data-state=passed] { background: #dff4e7; color: #125532; }
  .badge[data-state=failed] { background: #fce4e8; color: #8d1830; }
  .badge[data-state=pending] { background: #fff1b8; color: #644500; }
  #scenario-lab pre { background: #eef4f8; padding: 14px; border-radius: 8px; overflow: auto; max-height: 340px; }
  #scenario-lab select { font: inherit; max-width: 100%; padding: 8px; margin: 0 8px 12px 0; }
  [hidden] { display: none !important; }
  .suite details { border-top: 1px solid #d3dfe9; padding: 12px 0; }
  .suite li { margin-bottom: 8px; }
  .suite summary { cursor: pointer; font-weight: 650; }
  .suite details dl { padding: 12px 0 0 18px; }
  @media (max-width: 680px) { .grid { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<header><div class="wrap"><strong>Agentic QA Hub</strong><span>Synthetic transfers · USD</span></div></header>
<main class="wrap">
  <h1>Remittance Quality Workbench</h1>
  <p>Review automated results and agent findings. Use the manual form to reproduce a transfer scenario.</p>
  <section class="suite" aria-labelledby="suite-heading">
    <header>
      <h2 id="suite-heading">Automated test results</h2>
      <button id="refresh-results" class="secondary" type="button">Refresh results</button>
    </header>
    <small id="refresh-status" aria-live="polite"></small>
    <p id="suite-summary" aria-live="polite">Loading the latest Playwright run…</p>
    <div id="suite-scenarios"></div>
  </section>
  <section class="suite" aria-labelledby="agent-heading">
    <header><h2 id="agent-heading">Agent work</h2></header>
    <label for="agent-file">Load a QA agent report</label>
    <input id="agent-file" type="file" accept=".json,application/json">
    <p id="agent-summary" aria-live="polite">Choose the JSON report produced by your agent.</p>
    <div id="agent-results"></div>
  </section>
  <section class="suite" id="scenario-lab" aria-labelledby="lab-heading">
    <header><h2 id="lab-heading">Manual scenario verification</h2><a href="/quality-impact">Quality impact report</a></header>
    <p>Select the exact test case. API cases show the request and response transcript. Browser cases open the controls for guided verification.</p>
    <label for="manual-scenario">Scenario</label>
    <select id="manual-scenario"></select>
    <button id="run-manual-scenario" type="button">Run selected scenario</button>
    <span id="manual-outcome" class="badge" aria-live="polite"></span>
    <dl><dt>Given</dt><dd id="lab-given"></dd><dt>When</dt><dd id="lab-when"></dd><dt>Then</dt><dd id="lab-then"></dd></dl>
    <pre id="manual-transcript" aria-label="API request and response transcript"></pre>
  <div class="grid" id="browser-scenario-controls" hidden>
    <section aria-labelledby="form-heading">
      <h2 id="form-heading">Browser scenario controls</h2>
      <form novalidate>
        <label for="amount">Amount in USD</label>
        <input id="amount" name="amount" type="text" inputmode="decimal" required value="250.00" aria-describedby="amount-error">
        <p id="amount-error" class="status" data-state="fail" aria-live="polite" hidden></p>
        <div class="actions">
          <button type="submit">Send remittance</button>
          <button type="submit" value="retry" class="secondary">Run concurrent retry</button>
        </div>
      </form>
      <p role="status" class="status"></p>
    </section>
    <section aria-labelledby="scenario-heading">
      <h2 id="scenario-heading">Scenario · Send a test remittance</h2>
      <dl>
        <dt>Given</dt><dd id="given">A positive amount in USD with up to two decimal places.</dd>
        <dt>When</dt><dd id="when">You send a test remittance with a new request key.</dd>
        <dt>Then</dt><dd id="expected">The API returns HTTP 201 and displays the transfer ID.</dd>
        <dt>Actual result</dt><dd id="observed">Waiting for a test run.</dd>
      </dl>
    </section>
  </div>
  </section>
</main>
<script>
const form = document.querySelector('form');
const status = document.querySelector('.grid [role=status]');
const heading = document.getElementById('scenario-heading');
const given = document.getElementById('given');
const when = document.getElementById('when');
const expected = document.getElementById('expected');
const observed = document.getElementById('observed');
const buttons = Array.from(form.querySelectorAll('button'));

async function send(amount, key) {
  if (form.dataset.simulateUnavailable === 'true') {
    delete form.dataset.simulateUnavailable;
    return { code: 503, body: { error: 'Simulated browser response. No API request was sent.' } };
  }
  const response = await fetch('/api/transfers', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
    body: JSON.stringify({ amount }),
  });
  return { code: response.status, body: await response.json() };
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const input = form.elements.amount;
  const raw = input.value.trim();
  const error = document.getElementById('amount-error');
  const [dollars, fraction = ''] = raw.split('.');
  const amount = Number(dollars + fraction.padEnd(2, '0'));
  const valid = /^\\d+(?:\\.\\d{1,2})?$/.test(raw) && Number.isSafeInteger(amount) && amount > 0;
  input.setAttribute('aria-invalid', String(!valid));
  error.hidden = valid;
  if (!valid) {
    error.textContent = 'Enter a positive USD amount with up to two decimal places, for example 250.00.';
    status.textContent = '';
    observed.textContent = 'The form blocked the request before submission.';
    input.focus();
    return;
  }
  const retry = event.submitter?.value === 'retry';
  const key = crypto.randomUUID();
  heading.textContent = retry ? 'Scenario · Prevent duplicate remittances' : 'Scenario · Send a test remittance';
  given.textContent = 'A test transfer for ' + (amount / 100).toLocaleString('en-US', { style: 'currency', currency: 'USD' }) + ' USD and a new request key.';
  when.textContent = retry ? 'Two requests are sent at the same time with the same key and amount.' : 'One request is sent to create the transfer.';
  expected.textContent = retry ? 'One request returns HTTP 201 and the other returns HTTP 200 with the same transfer ID.' : 'The API returns HTTP 201 and displays the new transfer ID.';
  status.textContent = 'Running scenario…';
  status.removeAttribute('data-state');
  observed.textContent = 'Waiting for API responses.';
  buttons.forEach(button => { button.disabled = true; });
  try {
    const requests = [send(amount, key)];
    if (retry) requests.push(send(amount, key));
    const results = await Promise.all(requests);
    observed.textContent = results.map(({ code, body }) =>
      'HTTP ' + code + ' · ' + (body.id || body.error || 'No transfer ID')
    ).join(' | ');
    const first = results[0];
    if (!retry && first.code === 201 && first.body.id) {
      const stored = await fetch('/api/transfers/' + encodeURIComponent(first.body.id));
      const record = await stored.json();
      observed.textContent += ' | Lookup HTTP ' + stored.status + ' · ' +
        record.id + ' · ' + (record.amount / 100).toFixed(2) + ' ' + record.currency + ' · ' + record.status;
    }
    const pass = retry
      ? results.map(result => result.code).sort().join(',') === '200,201' &&
        Boolean(first.body.id) && first.body.id === results[1].body.id
      : first.code === 201 && Boolean(first.body.id);
    status.dataset.state = pass ? 'pass' : 'fail';
    if (retry) {
      status.textContent = pass ? 'Passed: both responses reference one transfer.' : 'Failed: expected one creation and one replay of the same transfer.';
    } else {
      status.textContent = pass ? 'Transfer ' + first.body.id + ' accepted' : 'Failed: the transfer was not accepted.';
    }
  } catch {
    status.dataset.state = 'fail';
    status.textContent = 'Unable to complete the scenario.';
    observed.textContent = 'The browser could not read a response. Check whether the demo server is running.';
  } finally {
    buttons.forEach(button => { button.disabled = false; });
  }
});
const scenarioCatalog = ${JSON.stringify(catalog)};
const agentSummary = document.getElementById('agent-summary');
const agentResults = document.getElementById('agent-results');
const sections = [
  ['risks', 'Business risks'], ['dependencies', 'Dependencies'],
  ['strategy', 'Strategy recommendations'], ['cases', 'Designed test cases'],
];

function showAgentWork(report) {
  const isText = value => typeof value === 'string' && value.trim().length > 0;
  if (!report || !isText(report.story) || !isText(report.source)) throw new Error('Missing story or source.');
  const groups = sections.map(([key, label]) => {
    if (!Array.isArray(report[key])) throw new Error('Missing section: ' + label + '.');
    const detail = document.createElement('details');
    const heading = document.createElement('summary');
    heading.textContent = label + ' · ' + report[key].length;
    detail.append(heading);
    const list = document.createElement('ul');
    for (const row of report[key]) {
      const fields = key === 'cases' ? ['reference', 'name', 'given', 'when', 'then'] : ['reference', 'text'];
      if (!row || !fields.every(field => isText(row[field]))) throw new Error('Incomplete entry in ' + label + '.');
      const item = document.createElement('li');
      if (key === 'cases') {
        const title = document.createElement('strong');
        title.textContent = row.reference + ' · ' + row.name;
        item.append(title);
        const mapped = Array.isArray(row.caseIds) ? [...new Set(row.caseIds)].filter(id =>
          scenarioCatalog.some(entry => entry.id === id && entry.reference === row.reference)
        ) : [];
        if (isText(row.risk)) {
          const risk = document.createElement('p');
          risk.textContent = 'Risk addressed · ' + row.risk;
          item.append(risk);
        }
        const trace = document.createElement('p');
        trace.textContent = mapped.length
          ? 'Proposed mapping · ' + mapped.join(', ') + ' · Review the steps before accepting coverage.'
          : 'Coverage gap · No implemented case ID has been linked.';
        item.append(trace);
        const steps = document.createElement('dl');
        for (const word of ['Given', 'When', 'Then']) {
          const term = document.createElement('dt');
          term.textContent = word;
          const description = document.createElement('dd');
          description.textContent = row[word.toLowerCase()];
          steps.append(term, description);
        }
        item.append(steps);
      } else {
        item.textContent = row.reference + ' · ' + row.text;
      }
      list.append(item);
    }
    detail.append(list);
    return detail;
  });
  agentSummary.textContent = report.story + ' · ' + report.source + ' · ' + report.cases.length + ' designed cases · Draft for review';
  agentResults.replaceChildren(...groups);
}

document.getElementById('agent-file').addEventListener('change', async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    showAgentWork(JSON.parse(await file.text()));
  } catch (error) {
    agentSummary.textContent = 'Unable to load the report. ' + error.message;
    agentResults.replaceChildren();
  }
});

const suiteSummary = document.getElementById('suite-summary');
const suiteScenarios = document.getElementById('suite-scenarios');
const refreshButton = document.getElementById('refresh-results');
const refreshStatus = document.getElementById('refresh-status');

async function refreshResults() {
  refreshButton.disabled = true;
  refreshStatus.textContent = 'Checking for new results…';
  try {
    const response = await fetch('/api/test-results', { cache: 'no-store' });
    if (response.status !== 404 && !response.ok) throw new Error('Results unavailable');
    const run = response.ok ? await response.json() : { scenarios: [] };
    const results = new Map(run.scenarios.filter(entry => entry.id).map(entry => [entry.id, entry]));
    const visible = scenarioCatalog.map(entry => ({
      ...entry, ...(results.get(entry.id) || { status: 'not run', actual: 'No result for this case in the latest run.' }),
    }));
    const outcome = value => value === 'passed' ? 'passed'
      : ['failed', 'timedOut'].includes(value) ? 'failed' : 'pending';
    const counts = { passed: 0, failed: 0, pending: 0 };
    visible.forEach(scenario => { counts[outcome(scenario.status)]++; });
    suiteSummary.textContent = counts.passed + ' passed · ' + counts.failed + ' failed · ' + counts.pending +
      ' pending · ' + (run.completedAt ? 'Finished ' + new Date(run.completedAt).toLocaleString('en-US') : run.status === 'running' ? 'Run in progress' : 'No current results');
    suiteScenarios.replaceChildren(...visible.map(scenario => {
      const details = document.createElement('details');
      const summary = document.createElement('summary');
      const badge = document.createElement('span');
      badge.className = 'badge';
      const state = outcome(scenario.status);
      badge.dataset.state = state;
      badge.textContent = state[0].toUpperCase() + state.slice(1);
      summary.append(badge, [scenario.id, scenario.layer, scenario.name].filter(Boolean).join(' · '));
      details.open = state === 'failed';
      const steps = document.createElement('dl');
      for (const [label, value] of [['Given', scenario.given], ['When', scenario.when], ['Then', scenario.then], ['Actual result', scenario.actual]]) {
        const term = document.createElement('dt');
        term.textContent = label;
        const description = document.createElement('dd');
        description.textContent = value;
        steps.append(term, description);
      }
      details.append(summary, steps);
      if (scenario.reference) {
        const reproduce = document.createElement('button');
        reproduce.type = 'button';
        reproduce.className = 'secondary';
        reproduce.dataset.reproduce = scenario.id;
        reproduce.textContent = 'Reproduce this scenario';
        details.append(reproduce);
      }
      return details;
    }));
    refreshStatus.textContent = 'Last checked ' + new Date().toLocaleTimeString('en-US');
  } catch {
    refreshStatus.textContent = 'Refresh failed. Try again.';
    suiteSummary.textContent = 'The latest automated results could not be loaded.';
  } finally {
    refreshButton.disabled = false;
  }
}

refreshButton.addEventListener('click', refreshResults);
refreshResults();
</script>
<script src="/manual-scenarios.js"></script>
</body>
</html>`;

function json(response, status, body) {
  response.writeHead(status, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
  response.end(JSON.stringify(body));
}

createServer(async (request, response) => {
  if (request.method === 'GET' && ['/manual-scenarios.js', '/quality-impact'].includes(request.url)) {
    const script = request.url === '/manual-scenarios.js';
    try {
      const page = script ? await readFile(join(__dirname, 'manual-scenarios.js'), 'utf8')
        : renderQualityImpact(JSON.parse(await readFile((process.env.QUALITY_IMPACT_DATA || join(__dirname, 'quality-impact-data.json')), 'utf8')));
      response.writeHead(200, { 'Content-Type': (script ? 'text/javascript' : 'text/html') + '; charset=utf-8' });
      return response.end(page);
    } catch (error) {
      if (!script && error.code === 'ENOENT') {
        response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
        return response.end('<!doctype html><html lang="en"><meta charset="utf-8"><title>Quality impact</title><main style="max-width:42rem;margin:4rem auto;font:1rem system-ui"><a href="/">Back to workbench</a><h1>Quality impact report</h1><p>No release evidence has been loaded. Save reviewed release evidence as <code>quality-impact-data.json</code> in the workbench directory, then reload this page.</p></main></html>');
      }
      return json(response, 500, { error: 'Unable to open the requested resource: ' + (error.code ? 'Check the configured evidence file.' : error.message) });
    }
  }

  if (request.method === 'GET' && request.url === '/') {
    response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    return response.end(html);
  }

  if (request.method === 'GET' && request.url === '/api/test-results') {
    try {
      const report = await readFile(join(__dirname, 'results', 'gherkin.json'), 'utf8');
      return json(response, 200, JSON.parse(report));
    } catch (error) {
      return error.code === 'ENOENT'
        ? json(response, 404, { error: 'No automated results yet' })
        : json(response, 500, { error: 'Unable to read automated results' });
    }
  }

  if (request.method === 'GET' && request.url.startsWith('/api/transfers/')) {
    const transfer = transfers.get(request.url.split('/').at(-1));
    return transfer ? json(response, 200, transfer) : json(response, 404, { error: 'Unknown transfer' });
  }

  if (request.method !== 'POST' || request.url !== '/api/transfers') {
    return json(response, 404, { error: 'Unknown endpoint' });
  }

  let payload;
  try {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    payload = JSON.parse(Buffer.concat(chunks).toString());
  } catch {
    return json(response, 400, { error: 'Invalid JSON' });
  }

  const key = request.headers['idempotency-key'];
  const amount = payload?.amount;
  if (!key || !Number.isSafeInteger(amount) || amount <= 0) {
    return json(response, 400, { error: 'Supply a positive integer amount in USD cents and an idempotency key' });
  }

  const existing = idempotency.get(key);
  if (existing && process.env.DEMO_BUG !== '1') {
    return existing.amount === amount
      ? json(response, 200, existing)
      : json(response, 409, { error: 'Idempotency key already used for a different amount' });
  }

  const transfer = { id: 'TR-' + (transfers.size + 1), amount, currency: 'USD', status: 'ACCEPTED' };
  idempotency.set(key, transfer);
  transfers.set(transfer.id, transfer);
  return json(response, 201, transfer);
}).listen(Number(process.env.PORT || 4173), '127.0.0.1');
