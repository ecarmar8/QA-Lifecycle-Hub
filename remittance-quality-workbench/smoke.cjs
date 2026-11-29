const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { setTimeout: delay } = require('node:timers/promises');
const { randomUUID } = require('node:crypto');

async function smoke() {
  const base = 'http://127.0.0.1:4173';
  const child = spawn(process.execPath, ['app.cjs'], { stdio: 'inherit' });
  const exited = once(child, 'exit');
  try {
    let home;
    for (let attempt = 0; attempt < 40; attempt++) {
      if (child.exitCode !== null) throw new Error('Candidate exited before becoming ready');
      home = await fetch(base, { signal: AbortSignal.timeout(500) }).catch(() => undefined);
      if (home?.ok) break;
      await delay(250);
    }
    assert.ok(home?.ok, 'Candidate did not become ready');
    assert.match(await home.text(), /Remittance Quality Workbench/);

    const response = await fetch(base + '/api/transfers', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': randomUUID() },
      body: JSON.stringify({ amount: 25000 }),
      signal: AbortSignal.timeout(3000),
    });
    assert.equal(response.status, 201);
    const transfer = await response.json();
    assert.equal(transfer.status, 'ACCEPTED');
    assert.equal(transfer.currency, 'USD');
    assert.equal(transfer.amount, 25000);
    console.log('Smoke passed: landing page available and synthetic transfer accepted.');
  } finally {
    child.kill();
    await exited;
  }
}

smoke().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
