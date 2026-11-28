import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, mockFetch, seedUserSession, signStripe } from './helpers/test-env.js';

function postRaw(path, rawBody, headers = {}) {
  return new Request(`https://entiu.store${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: rawBody,
  });
}

function postJson(path, body, headers = {}) {
  return postRaw(path, JSON.stringify(body), headers);
}

function makeStripeOkHandler(sessionId = 'cs_adv_1') {
  return async () =>
    new Response(
      JSON.stringify({ id: sessionId, url: `https://checkout.stripe.com/pay/${sessionId}` }),
      { status: 200, headers: { 'Content-Type': 'application/json' } }
    );
}

describe('GAP-02: template_id validation & R2/Content-Disposition sanitization', () => {
  it('rejects path traversal, CRLF/header-injection, non-string, and unknown template codes with 400 and 0 Stripe/DB writes', async () => {
    const env = createTestEnv();
    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;
    const itemsBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM order_items').get().c;

    const badCodes = [
      '../../secret"\r\nX-Injected: 1',
      '../etc/passwd',
      'ENTIU-AUTO-999',
      'ENTIU-AUTO-004',
      'UK-123',
      12345,
      ['ENTIU-AUTO-001'],
      { id: 'ENTIU-AUTO-001' },
    ];

    for (const badCode of badCodes) {
      await mockFetch(makeStripeOkHandler('cs_bad_tid'), async (calls) => {
        const res = await worker.fetch(
          postJson('/api/checkout', {
            email: 'adv@entiu.store',
            items: [{ code: badCode, plan: 'zip', qty: 1 }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for code ${JSON.stringify(badCode)}, got ${res.status}`);
        assert.deepEqual(await res.json(), { error: 'Invalid template code' });
        assert.equal(calls.length, 0);
      });
    }

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM order_items').get().c, itemsBefore);
  });

  it('defaults omitted/empty code to ENTIU-AUTO-001 and accepts valid V4/UK codes', async () => {
    const env = createTestEnv();
    let idx = 0;
    for (const [rawCode, expected] of [
      [undefined, 'ENTIU-AUTO-001'],
      ['', 'ENTIU-AUTO-001'],
      ['entiu-plumb-002', 'ENTIU-PLUMB-002'],
      ['UK-00001', 'UK-00001'],
    ]) {
      idx += 1;
      await mockFetch(makeStripeOkHandler(`cs_ok_${idx}_${expected}`), async (calls) => {
        const item = { plan: 'zip', qty: 1 };
        if (rawCode !== undefined) item.code = rawCode;
        const res = await worker.fetch(
          postJson('/api/checkout', { email: 'validcode@entiu.store', items: [item] }),
          env
        );
        assert.equal(res.status, 200);
        assert.equal(calls.length, 1);
        const body = await res.json();
        const row = env.DB.sqlite.prepare('SELECT template_id FROM order_items WHERE order_id = ?').get(body.orderId);
        assert.equal(row.template_id, expected);
      });
    }
  });

  it('sanitizes dirty template_id in /api/downloads/:tok before R2 lookup and Content-Disposition', async () => {
    const env = createTestEnv();
    env.ZIPS_BUCKET.store.set('zips/ENTIU-AUTO-001X-Evil1.zip', new Uint8Array([0x50, 0x4b, 0x03, 0x04]));

    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, payment_status)
       VALUES ('ENT-20261128-DLSEC1', 'dlsec@entiu.store', 1500, 0, 1500, 'payment_confirmed')`
    ).run();

    const tok = 'c'.repeat(48);
    env.DB.sqlite.prepare(
      `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at)
       VALUES (?, 'ENT-20261128-DLSEC1', '../../ENTIU-AUTO-001"\r\nX-Evil: 1', 'zips/../../secret.zip', datetime('now', '+7 days'))`
    ).run(tok);

    const res = await worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env);
    assert.equal(res.status, 200);
    const cd = res.headers.get('Content-Disposition');
    assert.equal(cd, 'attachment; filename="ENTIU-AUTO-001X-Evil1.zip"');
    assert.ok(!cd.includes('\r') && !cd.includes('\n') && !cd.includes('..'));
  });
});

describe('GAP-03: WELCOME10 first_order_only guest-to-auth bypass prevention', () => {
  it('blocks WELCOME10 when authenticated user has a prior confirmed guest order under user.email even if body.email differs', async () => {
    const env = createTestEnv();
    const user = seedUserSession(env.DB, { id: 'USR-BYPASS1', email: 'realuser@entiu.store' });

    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, user_id, customer_email, subtotal_minor, discount_minor, total_minor, coupon_code, payment_status)
       VALUES ('ENT-20261128-GUEST1', NULL, 'realuser@entiu.store', 1500, 0, 1500, NULL, 'payment_confirmed')`
    ).run();

    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;

    await mockFetch(makeStripeOkHandler('cs_bypass_attempt'), async (calls) => {
      const res = await worker.fetch(
        postJson(
          '/api/checkout',
          {
            email: 'alt2@entiu.store',
            coupon: 'WELCOME10',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
          },
          { Cookie: user.cookie }
        ),
        env
      );
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Coupon is valid for first orders only' });
      assert.equal(calls.length, 0);
    });

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);
  });
});

describe('GAP-04: Input validation, malformed JSON, webhook schema, and ticket FK handling', () => {
  it('rejects non-finite qty ("Infinity", ["Infinity"], ["1e500"], {}, [1]) and non-string plans ([], {}, 123) with 400', async () => {
    const env = createTestEnv();

    for (const badQty of ['Infinity', '-Infinity', '+Infinity', '1e500', '+.1e500', '-.1e500', ['Infinity'], ['-Infinity'], ['1e500'], [], [1], {}]) {
      await mockFetch(makeStripeOkHandler('cs_inf'), async (calls) => {
        const res = await worker.fetch(
          postJson('/api/checkout', {
            email: 'qtyinf@entiu.store',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: badQty }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for qty=${JSON.stringify(badQty)}, got ${res.status}`);
        assert.deepEqual(await res.json(), { error: 'Quantity must be a finite integer' });
        assert.equal(calls.length, 0);
      });
    }

    for (const badPlan of [[], {}, 123, true]) {
      await mockFetch(makeStripeOkHandler('cs_plan'), async (calls) => {
        const res = await worker.fetch(
          postJson('/api/checkout', {
            email: 'badplan@entiu.store',
            items: [{ code: 'ENTIU-AUTO-001', plan: badPlan, qty: 1 }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for plan=${JSON.stringify(badPlan)}, got ${res.status}`);
        assert.deepEqual(await res.json(), { error: 'Invalid plan' });
        assert.equal(calls.length, 0);
      });
    }
  });

  it('returns 400 (never 500) on malformed JSON across register, login, checkout, tickets, and signed webhook', async () => {
    const env = createTestEnv();

    for (const ep of ['/api/auth/register', '/api/auth/login', '/api/checkout', '/api/tickets']) {
      const res = await worker.fetch(postRaw(ep, '{invalid-json'), env);
      assert.equal(res.status, 400, `Expected 400 on ${ep}, got ${res.status}`);
      assert.deepEqual(await res.json(), { error: 'Invalid JSON body' });
    }

    const badRaw = '{invalid-json';
    const sig = signStripe(badRaw, env.STRIPE_WEBHOOK_SECRET);
    const whRes = await worker.fetch(postRaw('/api/webhooks/stripe', badRaw, { 'Stripe-Signature': sig }), env);
    assert.equal(whRes.status, 400);
    assert.deepEqual(await whRes.json(), { error: 'Invalid JSON body' });
  });

  it('returns 400 (never 500) on signed Stripe webhook missing id, type, or checkout.session.completed data.object.id', async () => {
    const env = createTestEnv();
    const badEvents = [
      { type: 'checkout.session.completed', data: { object: { id: 'cs_1' } } },
      { id: 'evt_notype' },
      { id: 'evt_nodata', type: 'checkout.session.completed' },
      { id: 'evt_noobjid', type: 'checkout.session.completed', data: { object: {} } },
    ];

    for (const ev of badEvents) {
      const raw = JSON.stringify(ev);
      const sig = signStripe(raw, env.STRIPE_WEBHOOK_SECRET);
      const res = await worker.fetch(postRaw('/api/webhooks/stripe', raw, { 'Stripe-Signature': sig }), env);
      assert.equal(res.status, 400, `Expected 400 for webhook ${raw}, got ${res.status}`);
    }
  });

  it('returns 400 (never 500) on POST /api/tickets with nonexistent order_id and rejects loose email / whitespace password', async () => {
    const env = createTestEnv();

    const tktRes = await worker.fetch(
      postJson('/api/tickets', {
        email: 'support@entiu.store',
        subject: 'Help',
        description: 'Need help',
        order_id: 'ENT-NONEXISTENT',
      }),
      env
    );
    assert.equal(tktRes.status, 400);

    for (const [email, password] of [
      ['@', 'ValidPass123'],
      ['a@b', 'ValidPass123'],
      ['valid@entiu.store', '        '],
    ]) {
      const regRes = await worker.fetch(
        postJson('/api/auth/register', { email, password }),
        env
      );
      assert.equal(regRes.status, 400, `Expected 400 for ${email}/${JSON.stringify(password)}, got ${regRes.status}`);
    }
  });
});

describe('R3-GAP-01: { toString: null } and { toString: "x" } object coercion 400 guards across all POST endpoints', () => {
  it('returns 400 (never 500) on { toString: null } and { toString: "x" } across register, login, checkout, and tickets', async () => {
    const env = createTestEnv();

    for (const poison of [{ toString: null }, { toString: 'x' }]) {
      const regEmailRes = await worker.fetch(
        postJson('/api/auth/register', { email: poison, password: 'Password123' }),
        env
      );
      assert.equal(regEmailRes.status, 400, `register email poison returned ${regEmailRes.status}`);

      const regNameRes = await worker.fetch(
        postJson('/api/auth/register', { email: 'p1@entiu.store', password: 'Password123', full_name: poison }),
        env
      );
      assert.equal(regNameRes.status, 400, `register full_name poison returned ${regNameRes.status}`);

      const regPassRes = await worker.fetch(
        postJson('/api/auth/register', { email: 'p2@entiu.store', password: poison }),
        env
      );
      assert.equal(regPassRes.status, 400, `register password poison returned ${regPassRes.status}`);

      const loginEmailRes = await worker.fetch(
        postJson('/api/auth/login', { email: poison, password: 'Password123' }),
        env
      );
      assert.equal(loginEmailRes.status, 400, `login email poison returned ${loginEmailRes.status}`);

      const loginPassRes = await worker.fetch(
        postJson('/api/auth/login', { email: 'p1@entiu.store', password: poison }),
        env
      );
      assert.equal(loginPassRes.status, 400, `login password poison returned ${loginPassRes.status}`);

      await mockFetch(makeStripeOkHandler('cs_poison'), async (calls) => {
        for (const payload of [
          { email: poison, items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }] },
          { email: 'p3@entiu.store', coupon: poison, items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }] },
        ]) {
          const coRes = await worker.fetch(postJson('/api/checkout', payload), env);
          assert.equal(coRes.status, 400, `checkout poison returned ${coRes.status}`);
          assert.equal(calls.length, 0);
        }
      });

      const baseTicket = {
        email: 'tkt@entiu.store',
        subject: 'Subject',
        description: 'Description',
        category: 'general',
      };
      for (const field of ['email', 'subject', 'description', 'category', 'order_id']) {
        const tktRes = await worker.fetch(
          postJson('/api/tickets', { ...baseTicket, [field]: poison }),
          env
        );
        assert.equal(tktRes.status, 400, `tickets ${field} poison returned ${tktRes.status}`);
      }
    }
  });
});
