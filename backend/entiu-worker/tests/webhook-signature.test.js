import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, signStripe } from './helpers/test-env.js';

const FIXED_NOW_MS = 1700000000 * 1000;
const FIXED_NOW_SEC = 1700000000;

function makeWebhookReq(rawBody, sigHeader) {
  const headers = { 'Content-Type': 'application/json' };
  if (sigHeader !== undefined) headers['Stripe-Signature'] = sigHeader;
  return new Request('https://entiu.store/api/webhooks/stripe', {
    method: 'POST',
    headers,
    body: rawBody,
  });
}

function eventPayload(id = 'evt_sig_test_1', type = 'payment_intent.succeeded') {
  return JSON.stringify({ id, type, data: { object: { id: 'pi_123' } } });
}

describe('Stripe HMAC-SHA256 webhook signature verification', () => {
  it('accepts a valid t=<now>,v1=<hmac> signature with HTTP 200', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const rawBody = eventPayload('evt_valid_1');
    const sig = signStripe(rawBody, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC);

    const res = await worker.fetch(makeWebhookReq(rawBody, sig), env);
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), { received: true });
  });

  it('enforces exact 300s past timestamp boundary (now - 300 passes, now - 301 fails 400)', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();

    const bodyOk = eventPayload('evt_past_300');
    const sigOk = signStripe(bodyOk, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC - 300);
    const resOk = await worker.fetch(makeWebhookReq(bodyOk, sigOk), env);
    assert.equal(resOk.status, 200);

    const bodyExpired = eventPayload('evt_past_301');
    const sigExpired = signStripe(bodyExpired, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC - 301);
    const resExpired = await worker.fetch(makeWebhookReq(bodyExpired, sigExpired), env);
    assert.equal(resExpired.status, 400);
    assert.deepEqual(await resExpired.json(), { error: 'Invalid Stripe signature' });

    const stored = env.DB.sqlite.prepare('SELECT event_id FROM stripe_events WHERE event_id = ?').get('evt_past_301');
    assert.equal(stored, undefined);
  });

  it('enforces exact 300s future timestamp boundary (now + 300 passes, now + 301 fails 400)', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();

    const bodyOk = eventPayload('evt_future_300');
    const sigOk = signStripe(bodyOk, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC + 300);
    const resOk = await worker.fetch(makeWebhookReq(bodyOk, sigOk), env);
    assert.equal(resOk.status, 200);

    const bodyTooFar = eventPayload('evt_future_301');
    const sigTooFar = signStripe(bodyTooFar, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC + 301);
    const resTooFar = await worker.fetch(makeWebhookReq(bodyTooFar, sigTooFar), env);
    assert.equal(resTooFar.status, 400);
    assert.deepEqual(await resTooFar.json(), { error: 'Invalid Stripe signature' });
  });

  it('rejects tampered body with 400 and leaves stripe_events untouched', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const originalBody = eventPayload('evt_tamper_body');
    const sig = signStripe(originalBody, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC);
    const tamperedBody = originalBody.replace('pi_123', 'pi_999');

    const res = await worker.fetch(makeWebhookReq(tamperedBody, sig), env);
    assert.equal(res.status, 400);
    assert.deepEqual(await res.json(), { error: 'Invalid Stripe signature' });

    const count = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM stripe_events').get().c;
    assert.equal(count, 0);
  });

  it('rejects same-length tampered v1 signatures at start, middle, and end positions', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const rawBody = eventPayload('evt_tamper_sig');
    const validHeader = signStripe(rawBody, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC);
    const [, v1] = validHeader.split(',v1=');

    const flipChar = (ch) => (ch === 'a' ? 'b' : 'a');
    const variants = [
      flipChar(v1[0]) + v1.slice(1),
      v1.slice(0, 32) + flipChar(v1[32]) + v1.slice(33),
      v1.slice(0, 63) + flipChar(v1[63]),
      v1.toUpperCase(),
    ];

    for (const badV1 of variants) {
      assert.equal(badV1.length, v1.length);
      const res = await worker.fetch(makeWebhookReq(rawBody, `t=${FIXED_NOW_SEC},v1=${badV1}`), env);
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Invalid Stripe signature' });
    }
  });

  it('rejects signature length mismatches (63 chars, 65 chars, empty v1=)', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const rawBody = eventPayload('evt_len_mismatch');
    const validHeader = signStripe(rawBody, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC);
    const [, v1] = validHeader.split(',v1=');

    for (const badV1 of [v1.slice(0, 63), v1 + '0', '']) {
      const res = await worker.fetch(makeWebhookReq(rawBody, `t=${FIXED_NOW_SEC},v1=${badV1}`), env);
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Invalid Stripe signature' });
    }
  });

  it('rejects missing Stripe-Signature header and malformed headers with 400', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const rawBody = eventPayload('evt_bad_headers');

    const malformed = [
      undefined,
      '',
      'garbage',
      't=notanumber,v1=' + '0'.repeat(64),
      `t=${FIXED_NOW_SEC}`,
      `v1=${'0'.repeat(64)}`,
    ];

    for (const hdr of malformed) {
      const res = await worker.fetch(makeWebhookReq(rawBody, hdr), env);
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Invalid Stripe signature' });
    }
  });

  it('rejects with 400 when STRIPE_WEBHOOK_SECRET is missing from env', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv({ STRIPE_WEBHOOK_SECRET: '' });
    const rawBody = eventPayload('evt_no_secret');
    const sig = signStripe(rawBody, 'whsec_anything', FIXED_NOW_SEC);

    const res = await worker.fetch(makeWebhookReq(rawBody, sig), env);
    assert.equal(res.status, 400);
    assert.deepEqual(await res.json(), { error: 'Invalid Stripe signature' });
  });

  it('rejects multi-= v1 suffix bypass (t=...,v1=<valid>=extra) with 400 and leaves stripe_events untouched', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const rawBody = eventPayload('evt_multi_eq');
    const validHeader = signStripe(rawBody, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC);
    const [, validV1] = validHeader.split(',v1=');

    const bypassHeaders = [
      `t=${FIXED_NOW_SEC},v1=${validV1}=extra`,
      `t=${FIXED_NOW_SEC}=999,v1=${validV1}`,
      `t=${FIXED_NOW_SEC},v1=${validV1},v1=not_64_hex`,
      `t=${FIXED_NOW_SEC},v1=${validV1},`,
    ];

    for (const hdr of bypassHeaders) {
      const res = await worker.fetch(makeWebhookReq(rawBody, hdr), env);
      assert.equal(res.status, 400, `Expected 400 for header: ${hdr}`);
      assert.deepEqual(await res.json(), { error: 'Invalid Stripe signature' });
    }

    const count = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM stripe_events').get().c;
    assert.equal(count, 0);
  });

  it('accepts comma-separated whitespace (t=..., v1=...) and Stripe secret rotation multiple v1 signatures', async (t) => {
    t.mock.timers.enable({ apis: ['Date'], now: FIXED_NOW_MS });
    const env = createTestEnv();
    const old64Zeros = '0'.repeat(64);

    const bodyWs = eventPayload('evt_whitespace_1');
    const [, v1Ws] = signStripe(bodyWs, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC).split(',v1=');
    const resWs = await worker.fetch(makeWebhookReq(bodyWs, `t=${FIXED_NOW_SEC}, v1=${v1Ws}`), env);
    assert.equal(resWs.status, 200);
    assert.deepEqual(await resWs.json(), { received: true });

    const bodyRot1 = eventPayload('evt_rotation_valid_first');
    const [, v1Rot1] = signStripe(bodyRot1, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC).split(',v1=');
    const resRot1 = await worker.fetch(
      makeWebhookReq(bodyRot1, `t=${FIXED_NOW_SEC},v1=${v1Rot1},v1=${old64Zeros}`),
      env
    );
    assert.equal(resRot1.status, 200);
    assert.deepEqual(await resRot1.json(), { received: true });

    const bodyRot2 = eventPayload('evt_rotation_valid_second');
    const [, v1Rot2] = signStripe(bodyRot2, env.STRIPE_WEBHOOK_SECRET, FIXED_NOW_SEC).split(',v1=');
    const resRot2 = await worker.fetch(
      makeWebhookReq(bodyRot2, `t=${FIXED_NOW_SEC}, v1=${old64Zeros}, v1=${v1Rot2}`),
      env
    );
    assert.equal(resRot2.status, 200);
    assert.deepEqual(await resRot2.json(), { received: true });
  });
});
