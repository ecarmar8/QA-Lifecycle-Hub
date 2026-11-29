(() => {
  const selector = document.querySelector('#manual-scenario');
  const output = document.querySelector('#manual-transcript');
  const run = document.querySelector('#run-manual-scenario');
  const outcome = document.querySelector('#manual-outcome');
  const panel = document.querySelector('#scenario-lab');
  const browserControls = document.querySelector('#browser-scenario-controls');
  const form = browserControls.querySelector('form');
  const transcript = document.querySelector('#manual-transcript');

  function selectScenario() {
    const scenario = scenarioCatalog.find(entry => entry.id === selector.value);
    for (const step of ['given', 'when', 'then']) {
      document.querySelector('#lab-' + step).textContent = scenario[step];
    }
    browserControls.hidden = true;
    transcript.hidden = scenario.layer === 'Browser';
    delete form.dataset.simulateUnavailable;
    document.querySelector('#amount').value = '250.00';
    document.querySelector('#amount-error').hidden = true;
    document.querySelector('#amount').removeAttribute('aria-invalid');
    form.nextElementSibling.textContent = '';
    document.querySelector('#observed').textContent = 'Waiting for a test run.';
    output.textContent = 'No requests recorded.';
    outcome.textContent = 'Pending';
    outcome.dataset.state = 'pending';
    run.textContent = scenario.layer === 'Browser' ? 'Open browser controls' : 'Run selected scenario';
  }

  for (const entry of scenarioCatalog) selector.add(new Option(entry.id + ' · ' + entry.name, entry.id));
  selector.addEventListener('change', selectScenario);
  selectScenario();

  document.addEventListener('click', event => {
    const button = event.target.closest('[data-reproduce]');
    if (!button || run.disabled || !Array.from(selector.options).some(option => option.value === button.dataset.reproduce)) return;
    selector.value = button.dataset.reproduce;
    selectScenario();
    panel.scrollIntoView({ block: 'start' });
    selector.focus();
  });

  run.addEventListener('click', async () => {
    const scenario = scenarioCatalog.find(entry => entry.id === selector.value);
    if (scenario.layer === 'Browser') {
      browserControls.hidden = false;
      const browserRetry = scenario.manualScenario === 'AC2-browser';
      form.querySelector('button[value=retry]').hidden = !browserRetry;
      form.querySelector('button:not([value])').hidden = browserRetry;
      if (scenario.reference === 'AC7') form.dataset.simulateUnavailable = 'true';
      if (scenario.reference === 'AC8') document.querySelector('#amount').value = '19.999';
      outcome.textContent = 'Observe the browser result and compare it with Then.';
      document.querySelector('#amount').focus();
      return;
    }
    run.disabled = selector.disabled = true;
    outcome.textContent = 'Running…';
    outcome.dataset.state = 'pending';
    const transcript = [];
    const key = crypto.randomUUID();
    const otherKey = crypto.randomUUID();

    async function call(method, path, payload, reference) {
      const entry = { request: { method, path } };
      transcript.push(entry);
      if (payload) Object.assign(entry.request, { reference, body: payload });
      const response = await fetch(path, payload ? {
        method, headers: { 'Content-Type': 'application/json', 'Idempotency-Key': reference },
        body: JSON.stringify(payload),
      } : { method });
      const result = { status: response.status, body: await response.json() };
      entry.response = result;
      return result;
    }
    const post = (amount, reference = key) => call('POST', '/api/transfers', { amount }, reference);
    const lookup = result => call('GET', '/api/transfers/' + encodeURIComponent(result.body.id));
    const sameTransfer = (a, b) => Boolean(a.body.id) && a.body.id === b.body.id;
    const replay = (a, b) => [a.status, b.status].sort().join(',') === '200,201' && sameTransfer(a, b);

    try {
      let passed;
      switch (scenario.reference) {
        case 'AC2': {
          const pair = await Promise.all([post(25000), post(25000)]);
          passed = replay(...pair);
          break;
        }
        case 'AC3': {
          const accepted = await post(25000);
          const changed = await post(50000);
          const stored = accepted.body.id && await lookup(accepted);
          passed = accepted.status === 201 && changed.status === 409 && stored?.status === 200 &&
            sameTransfer(accepted, stored) && stored.body.amount === 25000 && stored.body.currency === 'USD';
          break;
        }
        case 'AC4': {
          const result = await post(JSON.parse(scenario.manualScenario.slice(4)));
          passed = result.status === 400;
          break;
        }
        case 'AC5': {
          const [a, b, c, d] = await Promise.all([post(25000), post(25000, otherKey), post(25000), post(25000, otherKey)]);
                    const validPairs = replay(a, c) && replay(b, d) && !sameTransfer(a, b);
          const records = validPairs ? await Promise.all([lookup(a), lookup(b)]) : [];
          passed = validPairs && records.every((record, index) => record.status === 200 &&
            sameTransfer(record, [a, b][index]) && record.body.amount === 25000 &&
            record.body.currency === 'USD' && record.body.status === 'ACCEPTED');
          break;
        }
        case 'AC6': {
          const rejected = await post(0);
          const accepted = await post(1999);
          const repeated = await post(1999);
          passed = rejected.status === 400 && accepted.status === 201 && repeated.status === 200 && sameTransfer(accepted, repeated);
          break;
        }

      }
      outcome.textContent = passed ? 'Passed' : 'Failed';
      outcome.dataset.state = passed ? 'passed' : 'failed';
    } catch (error) {
      transcript.push({ error: error.message });
      outcome.textContent = 'Could not complete';
      outcome.dataset.state = 'pending';
    } finally {
      output.textContent = JSON.stringify(transcript, null, 2);
      run.disabled = selector.disabled = false;
    }
  });
})();
