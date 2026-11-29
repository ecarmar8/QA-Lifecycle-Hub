const { mkdirSync, renameSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const scenarios = {
  AC1: ['Display the accepted remittance',
    'A customer enters a valid amount of $250.00 USD.',
    'The customer submits the remittance.',
    'The screen shows the same transfer ID as the saved record, and the record shows $250.00 USD as accepted.'],
  AC2: ['Prevent duplicate payments',
    'A customer has one transfer to send and both requests share the same reference.',
    'The two identical requests arrive at the same time.',
    'Only one transfer is created, and both responses refer to that same transfer.'],
  AC3: ['Protect the original amount',
    'A transfer for $250.00 USD has already been accepted.',
    'The customer tries to reuse that request reference for $500.00 USD.',
    'The changed request is rejected and the original amount remains $250.00 USD.'],
  AC5: ['Keep independent payments isolated', 'Two payments share an amount but use different references.',
    'Each payment is submitted twice at the same time.', 'Each payment has exactly one transfer ID and its own stored record.'],
  AC6: ['Recover after invalid input', 'An invalid payment uses a new reference.',
    'The customer corrects the amount and retries with the same reference.', 'The corrected payment is accepted once and the replay returns that payment.'],
  AC7: ['Recover after a simulated service outage', 'The first browser request receives an isolated simulated HTTP 503.',
    'The customer retries once the service is available.', 'The form recovers and the saved amount matches the submitted USD amount.'],
  AC8: ['Validate USD precision before submission', 'The customer enters an amount with three decimal places.',
    'The customer sees the English validation and corrects the amount.', 'Only the corrected amount is sent and accepted.'],
  browser: ['Explain the retry outcome on screen',
    'A customer opens the remittance demo.',
    'The customer selects Run concurrent retry.',
    'The screen reports a pass and displays the same transfer ID for both responses.'],
};

function describe(title) {
  const invalid = title.match(/\bAC4 \| rejects invalid amount (.+)$/);
  if (invalid) {
    const amount = invalid[1] === '"25000"' ? '25,000 supplied as text'
      : invalid[1] === 'null' ? 'no amount' : invalid[1] + ' USD';
    return ['Reject an invalid amount',
      'The request contains ' + amount + '.',
      'The customer submits the request.',
      'The request is rejected because a transfer requires a positive whole number of cents.'];
  }
  const criterion = title.match(/\bAC[1-8]\b/)?.[0];
  return scenarios[criterion || 'browser'];
}

class GherkinReporter {
  onBegin(_config, suite) {
    this.suite = suite;
    this.writeReport();
  }

  onEnd(run) {
    this.writeReport(run);
  }

  writeReport(run) {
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
      const reference = test.title.match(/\bAC[1-8]\b/)?.[0] || 'AC2';
      const input = test.title.match(/rejects invalid amount (.+)$/)?.[1];
      const label = input ? name + ' (' + given.replace(/^The request contains /, '').replace(/\.$/, '') + ')' : name;
      const story = test.title.match(/\bPAY-\d+\b/)?.[0];
      return { story, reference, manualScenario: input ? reference + ':' + input : reference, name: label, given, when, then, status, actual };
    });
    const directory = join(__dirname, 'results');
    mkdirSync(directory, { recursive: true });
    const target = join(directory, 'gherkin.json');
    const temporary = target + '.' + process.pid + '.tmp';
    writeFileSync(temporary, JSON.stringify({
      completedAt: run ? new Date().toISOString() : null, status: run?.status || 'running', scenarios,
    }, null, 2));
    renameSync(temporary, target);
  }
}

module.exports = GherkinReporter;
