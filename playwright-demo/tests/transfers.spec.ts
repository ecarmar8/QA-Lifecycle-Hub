import { randomUUID } from 'node:crypto';
import { expect, test } from '@playwright/test';

test('PAY-101 AC1 | UI submission is reflected in the API record', async ({ page, request }) => {
  await page.goto('/');
  await page.getByRole('spinbutton', { name: 'Amount in COP' }).fill('25000');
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
  expect(await persisted.json()).toEqual({ id, amount: 25000, currency: 'COP', status: 'ACCEPTED' });
});

test('PAY-101 AC2 | concurrent duplicate requests return one transfer ID', async ({ request }, testInfo) => {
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

test('PAY-101 AC3 | same key with a different amount returns a conflict', async ({ request }) => {
  const headers = { 'Idempotency-Key': randomUUID() };
  const created = await request.post('/api/transfers', { headers, data: { amount: 25000 } });
  expect(created.status()).toBe(201);
  const { id } = await created.json();
  const conflict = await request.post('/api/transfers', { headers, data: { amount: 50000 } });
  expect(conflict.status()).toBe(409);
  const record = await request.get(`/api/transfers/${id}`);
  expect(await record.json()).toMatchObject({ amount: 25000 });
});

for (const amount of [0, -1, 1.5, '25000', null]) {
  test(`PAY-101 AC4 | rejects invalid amount ${JSON.stringify(amount)}`, async ({ request }) => {
    const result = await request.post('/api/transfers', {
      headers: { 'Idempotency-Key': randomUUID() },
      data: { amount },
    });
    expect(result.status()).toBe(400);
  });
}


test('PAY-101 | browser explains the concurrent retry result', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Run concurrent retry' }).click();
  await expect(page.getByRole('status')).toHaveText('Passed: both responses reference one transfer.');
  const result = await page.locator('#observed').textContent();
  const responses = [...(result ?? '').matchAll(/HTTP (\d+) · (TR-\d+)/g)];
  expect(responses.map(response => response[1]).sort()).toEqual(['200', '201']);
  expect(responses[0][2]).toBe(responses[1][2]);
});
