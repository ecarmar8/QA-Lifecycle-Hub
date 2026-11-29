(() => {
  const selector = document.querySelector('#manual-scenario');
  const output = document.querySelector('#manual-transcript');
  const run = document.querySelector('#run-manual-scenario');
  const outcome = document.querySelector('#manual-outcome');
  const panel = document.querySelector('#scenario-lab');
  const scenarios = {
    AC1: ['Accept a transfer', 'A new request reference and USD 250.00.', 'Submit and look up the transfer.', 'HTTP 201 followed by HTTP 200 with the same accepted USD record.'],
    AC2: ['Prevent duplicate creation', 'Two identical requests share a new reference.', 'Send both requests concurrently.', 'HTTP 201 and 200 return one transfer ID.'],
    AC3: ['Reject a changed amount', 'A new transfer for USD 250.00.', 'Reuse its reference for USD 500.00, then look up the original.', 'HTTP 409 rejects the change. The original amount remains USD 250.00.'],
    AC4: ['Reject invalid amounts', 'Five invalid amounts and fresh references.', 'Submit zero, a negative number, fractional cents, text, and null.', 'Each API request returns HTTP 400.'],
    AC5: ['Keep independent transfers isolated', 'Two new references and the same USD amount.', 'Send two concurrent requests for each reference.', 'Each group creates one transfer. The groups have different IDs.'],
    AC6: ['Recover after invalid input', 'A fresh reference and an invalid request.', 'Correct the amount and replay it using the same reference.', 'HTTP 400, 201, and 200. The last two responses share one transfer ID.'],
    AC7: ['Recover from a simulated outage', 'The first response is simulated as HTTP 503 inside this harness.', 'Retry against the local API and read the stored transfer.', 'The retry is accepted and the stored amount is unchanged.'],
    AC8: ['Validate USD precision', 'The browser amount field accepts up to two decimals.', 'Submit 19.999 in the verification form, then retry with 19.99.', 'The browser blocks the invalid input and sends only the corrected request.'],
  };

  function selectScenario() {
    const [, given, when, then] = scenarios[selector.value.split(':', 1)[0]];
    for (const [name, value] of Object.entries({ given, when, then })) {
      document.querySelector('#lab-' + name).textContent = selector.value.startsWith('AC4:')
        ? ({ given: 'An invalid amount of ' + selector.value.slice(4) + '.', when: 'Submit that amount with a fresh reference.', then: 'The API returns HTTP 400.' })[name]
        : value;
    }
    output.textContent = 'No requests recorded.';
    outcome.textContent = 'Pending';
    outcome.dataset.state = 'pending';
    run.textContent = selector.value === 'AC8' ? 'Open browser form' : 'Run selected scenario';
  }

  for (const [id, [name]] of Object.entries(scenarios)) selector.add(new Option(id + ' · ' + name, id));
  const invalidInputs = new Map([0, -1, 1.5, '25000', null].map(value => [JSON.stringify(value), value]));
  for (const [id] of invalidInputs) selector.add(new Option('AC4 · Invalid amount ' + id, 'AC4:' + id));
  selector.value = 'AC1';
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
    if (selector.value === 'AC8') {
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
      switch (selector.value.split(':', 1)[0]) {
        case 'AC1': {
          const accepted = await post(25000);
          const stored = accepted.body.id && await lookup(accepted);
          passed = accepted.status === 201 && stored?.status === 200 && sameTransfer(accepted, stored) &&
            stored.body.amount === 25000 && stored.body.currency === 'USD' && stored.body.status === 'ACCEPTED';
          break;
        }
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
          const amounts = selector.value === 'AC4' ? [...invalidInputs.values()] : [invalidInputs.get(selector.value.slice(4))];
          const results = await Promise.all(amounts.map(amount => post(amount, crypto.randomUUID())));
          passed = results.every(result => result.status === 400);
          break;
        }
        case 'AC5': {
          const [a, b, c, d] = await Promise.all([post(25000), post(25000, otherKey), post(25000), post(25000, otherKey)]);
          passed = replay(a, c) && replay(b, d) && !sameTransfer(a, b);
          break;
        }
        case 'AC6': {
          const rejected = await post(0);
          const accepted = await post(1999);
          const repeated = await post(1999);
          passed = rejected.status === 400 && accepted.status === 201 && repeated.status === 200 && sameTransfer(accepted, repeated);
          break;
        }
        case 'AC7': {
          transcript.push({ simulation: 'No API request sent for this stubbed response.', response: { status: 503 } });
          const accepted = await post(1999);
          const stored = accepted.body.id && await lookup(accepted);
          passed = accepted.status === 201 && stored?.status === 200 && sameTransfer(accepted, stored) &&
            stored.body.amount === 1999 && stored.body.currency === 'USD';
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
