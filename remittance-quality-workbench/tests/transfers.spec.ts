import { randomUUID } from 'node:crypto';
import { expect, test } from '@playwright/test';

test('PAY-101-AC1-BROWSER | UI submission is reflected in the API record', async ({ page, request }) => {
  await page.goto('/');
  await page.getByLabel('Scenario', { exact: true }).selectOption('PAY-101-AC1-BROWSER');
  await page.getByRole('button', { name: 'Open browser controls' }).click();
  await page.getByLabel('Amount in USD').fill('250.00');
  const created = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/transfers' && response.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Send remittance' }).click();

  const response = await created;
  expect(response.status()).toBe(201);
  const { id } = await response.json();
  expect(id).toMatch(/^TR-\d+$/);
  await expect(page.getByRole('status')).toHaveText(`Transfer ${id} accepted`);

  const persisted = await request.get(`/api/transfers/${id}`);
  expect(persisted.status()).toBe(200);
  expect(await persisted.json()).toEqual({ id, amount: 25000, currency: 'USD', status: 'ACCEPTED' });
});

test('PAY-101-AC2-API | concurrent duplicate requests return one transfer ID', async ({ request }, testInfo) => {
  const options = await test.step('Given a valid amount and a new idempotency key', async () => ({
    headers: { 'Idempotency-Key': randomUUID() },
    data: { amount: 25000 },
  }));
  const responses = await test.step('When two concurrent requests use the same key and amount', () =>
    Promise.all([request.post('/api/transfers', options), request.post('/api/transfers', options)])
  );
  await test.step('Then one response is HTTP 201, one is HTTP 200, and both show the same transfer', async () => {
    const statuses = responses.map(response => response.status()).sort();
    await testInfo.attach('retry-statuses', { body: JSON.stringify(statuses), contentType: 'application/json' });
    expect(statuses).toEqual([200, 201]);
    const [first, second] = await Promise.all(responses.map(response => response.json()));
    expect(first.id).toMatch(/^TR-\d+$/);
    expect(second).toEqual(first);
  });
});

test('PAY-101-AC3-API | same key with a different amount returns a conflict', async ({ request }, testInfo) => {
  const headers = { 'Idempotency-Key': randomUUID() };
  const created = await request.post('/api/transfers', { headers, data: { amount: 25000 } });
  expect(created.status()).toBe(201);
  const { id } = await created.json();
  const conflict = await request.post('/api/transfers', { headers, data: { amount: 50000 } });
  const record = await request.get(`/api/transfers/${id}`);
  const stored = await record.json();
  await testInfo.attach('business-observation', {
    contentType: 'text/plain',
    body: `HTTP ${created.status()} → ${conflict.status()} → ${record.status()}. Stored amount: ${stored.amount} cents (${stored.currency}).`,
  });
  expect(conflict.status()).toBe(409);
  expect(record.status()).toBe(200);
  expect(stored).toMatchObject({ id, amount: 25000, currency: 'USD' });
});

for (const [variant, amount] of Object.entries({ ZERO: 0, NEGATIVE: -1, FRACTIONAL_CENT: 1.5, TEXT: '25000', NULL: null })) {
  test(`PAY-101-AC4-${variant} | rejects invalid amount ${JSON.stringify(amount)}`, async ({ request }) => {
    const result = await request.post('/api/transfers', {
      headers: { 'Idempotency-Key': randomUUID() },
      data: { amount },
    });
    expect(result.status()).toBe(400);
  });
}


test('PAY-101-AC2-BROWSER | browser explains the concurrent retry result', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Scenario', { exact: true }).selectOption('PAY-101-AC2-BROWSER');
  await page.getByRole('button', { name: 'Open browser controls' }).click();
  await page.getByRole('button', { name: 'Run concurrent retry' }).click();
  await expect(page.getByRole('status')).toHaveText('Passed: both responses reference one transfer.');
  const result = await page.locator('#observed').textContent();
  const responses = [...(result ?? '').matchAll(/HTTP (\d+) · (TR-\d+)/g)];
  expect(responses.map(response => response[1]).sort()).toEqual(['200', '201']);
  expect(responses[0][2]).toBe(responses[1][2]);
});

test('PAY-102-AC5-API | independent payments remain isolated during simultaneous retries', async ({ request }) => {
  const submit = (key: string) => request.post('/api/transfers', {
    headers: { 'Idempotency-Key': key }, data: { amount: 25000 },
  });
  const firstKey = randomUUID();
  const secondKey = randomUUID();
  const responses = await Promise.all([submit(firstKey), submit(secondKey), submit(firstKey), submit(secondKey)]);
  const transfers = await Promise.all(responses.map(response => response.json()));
  for (const [created, replay] of [[0, 2], [1, 3]]) {
    expect([responses[created].status(), responses[replay].status()].sort()).toEqual([200, 201]);
    expect(transfers[created]).toEqual(transfers[replay]);
    const stored = await request.get('/api/transfers/' + transfers[created].id);
    expect(stored.ok()).toBeTruthy();
    expect(await stored.json()).toEqual(transfers[created]);
  }
  expect(transfers[0].id).not.toBe(transfers[1].id);
});

test('PAY-102-AC6-API | invalid requests do not reserve the reference for a corrected payment', async ({ request }) => {
  const headers = { 'Idempotency-Key': randomUUID() };
  const send = (amount: number) => request.post('/api/transfers', { headers, data: { amount } });
  expect((await send(0)).status()).toBe(400);
  const corrected = await send(1999);
  expect(corrected.status()).toBe(201);
  const retry = await send(1999);
  expect(retry.status()).toBe(200);
  const original = await corrected.json();
  expect(original).toMatchObject({ amount: 1999, currency: 'USD' });
  expect(await retry.json()).toEqual(original);
});

test('PAY-103-AC7-BROWSER | browser recovers after an isolated simulated provider failure', async ({ page, request }) => {
  await page.goto('/');
  await page.getByLabel('Scenario', { exact: true }).selectOption('PAY-103-AC7-BROWSER');
  await page.getByRole('button', { name: 'Open browser controls' }).click();
  await page.locator('#browser-scenario-controls form').evaluate(form => form.removeAttribute('data-simulate-unavailable'));
  const button = page.getByRole('button', { name: 'Send remittance' });
  // Stub one response in this browser context. No shared service is interrupted.
  await page.route('**/api/transfers', route => route.fulfill({
    status: 503, json: { error: 'The test service is temporarily unavailable.' },
  }), { times: 1 });
  await button.click();
  await expect(page.locator('#observed')).toContainText('HTTP 503');
  await expect(button).toBeEnabled();
  const created = page.waitForResponse(response => response.url().endsWith('/api/transfers') && response.status() === 201);
  await page.getByLabel('Amount in USD').fill('19.99');
  await button.click();
  const { id } = await (await created).json();
  await expect(page.getByRole('status')).toHaveText('Transfer ' + id + ' accepted');
  const stored = await request.get('/api/transfers/' + id);
  expect(await stored.json()).toMatchObject({ amount: 1999, currency: 'USD' });
});

test('PAY-104-AC8-BROWSER | browser blocks extra decimal places before sending and accepts a correction', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Scenario', { exact: true }).selectOption('PAY-104-AC8-BROWSER');
  await page.getByRole('button', { name: 'Open browser controls' }).click();
  const input = page.getByLabel('Amount in USD');
  const button = page.getByRole('button', { name: 'Send remittance' });
  const posts: string[] = [];
  page.on('request', request => { if (request.method() === 'POST') posts.push(request.url()); });
  await input.fill('19.999');
  await button.click();
  await expect(page.locator('#amount-error')).toContainText('Enter a positive USD amount');
  await expect(input).toHaveAttribute('aria-invalid', 'true');
  expect(posts).toHaveLength(0);
  await input.fill('19.99');
  await button.click();
  await expect(page.getByRole('status')).toHaveText(/Transfer TR-\d+ accepted/);
  await expect(page.locator('#amount-error')).toBeHidden();
  expect(posts).toHaveLength(1);
});
