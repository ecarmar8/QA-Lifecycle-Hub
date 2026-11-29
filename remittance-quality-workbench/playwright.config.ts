import { defineConfig } from '@playwright/test';

const baseURL = 'http://127.0.0.1:4174';

export default defineConfig({
  testDir: './tests',
  reporter: [['list'], ['html', { open: 'never' }], ['junit', { outputFile: 'results/junit.xml' }], ['./gherkin-reporter.cjs']],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    launchOptions: { executablePath: process.env.PW_CHROMIUM_EXECUTABLE },
  },
  webServer: { command: 'node app.cjs', url: baseURL, env: { PORT: '4174' } },
});
