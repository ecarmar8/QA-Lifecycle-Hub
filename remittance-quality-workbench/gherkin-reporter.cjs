const { mkdirSync, renameSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const catalog = require('./scenario-catalog.json');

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
      const id = test.title.split(' | ', 1)[0];
      const entry = catalog.find(scenario => scenario.id === id);
      if (!entry) throw new Error('Missing catalog entry for Playwright case: ' + id);
      const result = test.results.at(-1);
      const status = result?.status || 'not run';
      const actual = status === 'passed' ? 'Verified by the assertions in this Playwright run.'
        : status === 'skipped' || status === 'not run' ? 'This scenario did not run.'
        : status === 'interrupted' || status === 'timedOut' ? 'The check did not finish. The expected outcome could not be confirmed.'
        : result.attachments.some(item => item.name === 'retry-statuses' && item.body?.toString() === '[201,201]')
          ? 'Both requests reported creating a transfer. The replay should have returned the existing transfer.'
          : 'The check failed. The expected outcome could not be confirmed. See the Playwright report for details.';
      const observation = result?.attachments.find(item => item.name === 'business-observation')?.body?.toString();
      return { ...entry, status, actual: observation ? observation + ' ' + actual : actual };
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
