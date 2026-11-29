const { mkdirSync, renameSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const scenarios = {
  AC1: ['Display the accepted remittance',
    'A customer enters a valid amount of 25,000 COP.',
    'The customer submits the remittance.',
    'The screen shows the same transfer ID as the saved record, and the record shows 25,000 COP as accepted.'],
  AC2: ['Prevent duplicate payments',
    'A customer has one transfer to send and both requests share the same reference.',
    'The two identical requests arrive at the same time.',
    'Only one transfer is created, and both responses refer to that same transfer.'],
  AC3: ['Protect the original amount',
    'A transfer for 25,000 COP has already been accepted.',
    'The customer tries to reuse that request reference for 50,000 COP.',
    'The changed request is rejected and the original amount remains 25,000 COP.'],
  browser: ['Explain the retry outcome on screen',
    'A customer opens the remittance demo.',
    'The customer selects Run concurrent retry.',
    'The screen reports a pass and displays the same transfer ID for both responses.'],
};

function describe(title) {
  const invalid = title.match(/\bAC4 \| rejects invalid amount (.+)$/);
  if (invalid) {
    const amount = invalid[1] === '"25000"' ? '25,000 supplied as text'
      : invalid[1] === 'null' ? 'no amount' : invalid[1] + ' COP';
    return ['Reject an invalid amount',
      'The request contains ' + amount + '.',
      'The customer submits the request.',
      'The request is rejected because a transfer requires a positive whole amount.'];
  }
  const criterion = title.match(/\bAC[1-3]\b/)?.[0];
  return scenarios[criterion || 'browser'];
}

class GherkinReporter {
  onBegin(_config, suite) {
    this.suite = suite;
  }

  onEnd(run) {
    const scenarios = this.suite.allTests().map(test => {
      const [name, given, when, then] = describe(test.title);
      const result = test.results.at(-1);
      const status = result?.status || 'not run';
      const actual = status === 'passed' ? 'Confirmed. ' + then
        : status === 'skipped' || status === 'not run' ? 'This scenario did not run.'
        : status === 'interrupted' || status === 'timedOut' ? 'The check did not finish. The expected outcome could not be confirmed.'
        : result.attachments.some(item => item.name === 'retry-statuses' && item.body?.toString() === '[201,201]')
          ? 'Both requests reported creating a transfer. The replay should have returned the existing transfer.'
          : 'The check failed. The expected outcome could not be confirmed. See the Playwright report for details.';
      const reference = test.title.match(/\bAC[1-4]\b/)?.[0] || 'AC2';
      const input = test.title.match(/rejects invalid amount (.+)$/)?.[1];
      const label = input ? name + ' (' + given.replace(/^The request contains /, '').replace(/\.$/, '') + ')' : name;
      return { reference, name: label, given, when, then, status, actual };
    });
    const directory = join(__dirname, 'results');
    mkdirSync(directory, { recursive: true });
    const target = join(directory, 'gherkin.json');
    writeFileSync(target + '.tmp', JSON.stringify({
      completedAt: new Date().toISOString(), status: run.status, scenarios,
    }, null, 2));
    renameSync(target + '.tmp', target);
  }
}

module.exports = GherkinReporter;
