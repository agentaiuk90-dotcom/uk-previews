import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import worker from '../src/index.js';
import { createD1FromSchema, createTestEnv, mockFetch, seedUserSession, signStripe } from './helpers/test-env.js';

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

function wrapAsyncDelayDb(db, delayMs = 8) {
  const origPrepare = db.prepare.bind(db);
  const pause = () => new Promise((r) => setTimeout(r, delayMs));
  db.prepare = (sql) => {
    const stmt = origPrepare(sql);
    const wrapExec = (execObj) => ({
      async first() {
        await pause();
        return execObj.first();
      },
      async all() {
        await pause();
        return execObj.all();
      },
      async run() {
        await pause();
        return execObj.run();
      },
    });
    return {
      bind: (...params) => wrapExec(stmt.bind(...params)),
      first: () => wrapExec(stmt).first(),
      all: () => wrapExec(stmt).all(),
      run: () => wrapExec(stmt).run(),
    };
  };
}

describe('M5-T5 Concurrency & Strict Validation Hardening (GAP-02, GAP-03, GAP-04, GAP-08, GAP-09)', () => {
  it('GAP-02: prevents concurrent /api/downloads/:token race from exceeding max_downloads', async () => {
    const env = createTestEnv();
    wrapAsyncDelayDb(env.DB, 10);

    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, payment_status)
       VALUES ('ENT-RACE-DL', 'racedl@entiu.store', 1500, 0, 1500, 'payment_confirmed')`
    ).run();

    const tok = 'd'.repeat(48);
    env.DB.sqlite.prepare(
      `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at, download_count, max_downloads)
       VALUES (?, 'ENT-RACE-DL', 'ENTIU-AUTO-001', 'zips/ENTIU-AUTO-001.zip', datetime('now', '+7 days'), 9, 10)`
    ).run(tok);

    const [r1, r2] = await Promise.all([
      worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env),
      worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env),
    ]);
    const statuses = [r1.status, r2.status].sort((a, b) => a - b);
    assert.deepEqual(statuses, [200, 410]);

    const row = env.DB.sqlite.prepare('SELECT download_count FROM download_tokens WHERE token = ?').get(tok);
    assert.equal(row.download_count, 10);
  });

  it('GAP-03: enforces atomic single-use password reset token under concurrent requests', async () => {
    const env = createTestEnv({ ALLOW_TEST_TOKENS: '1' });
    wrapAsyncDelayDb(env.DB, 10);

    await worker.fetch(
      postJson('/api/auth/register', { email: 'racereset@entiu.store', password: 'OldPassword123!' }),
      env
    );
    const reqReset = await worker.fetch(
      postJson('/api/auth/request-reset', { email: 'racereset@entiu.store' }),
      env
    );
    const { reset_token: resetToken } = await reqReset.json();

    const [r1, r2] = await Promise.all([
      worker.fetch(postJson('/api/auth/reset-password', { token: resetToken, new_password: 'NewPassword123!' }), env),
      worker.fetch(postJson('/api/auth/reset-password', { token: resetToken, new_password: 'OtherPassword123!' }), env),
    ]);
    const statuses = [r1.status, r2.status].sort((a, b) => a - b);
    assert.deepEqual(statuses, [200, 400]);
  });

  it('GAP-04: claims stripe_events atomically under async DB delay so concurrent webhooks fulfill only once', async () => {
    const env = createTestEnv();
    wrapAsyncDelayDb(env.DB, 12);

    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, stripe_session_id)
       VALUES ('ENT-RACE-WH', 'racewh@entiu.store', 1500, 0, 1500, 'cs_race_wh_1')`
    ).run();
    env.DB.sqlite.prepare(
      `INSERT INTO order_items (id, order_id, template_id, package_type, unit_price_minor, quantity)
       VALUES ('ITM-RACE-1', 'ENT-RACE-WH', 'ENTIU-AUTO-001', 'zip', 1500, 1)`
    ).run();

    const event = {
      id: 'evt_race_async_1',
      type: 'checkout.session.completed',
      data: { object: { id: 'cs_race_wh_1', payment_intent: 'pi_race_1' } },
    };
    const raw = JSON.stringify(event);
    const sig = signStripe(raw, env.STRIPE_WEBHOOK_SECRET);

    const [r1, r2] = await Promise.all([
      worker.fetch(postRaw('/api/webhooks/stripe', raw, { 'Stripe-Signature': sig }), env),
      worker.fetch(postRaw('/api/webhooks/stripe', raw, { 'Stripe-Signature': sig }), env),
    ]);
    assert.equal(r1.status, 200);
    assert.equal(r2.status, 200);
    const bodies = [await r1.json(), await r2.json()];
    const dupCount = bodies.filter((b) => b.duplicate === true).length;
    assert.equal(dupCount, 1);

    const tokenCount = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM download_tokens WHERE order_id = ?').get('ENT-RACE-WH').c;
    assert.equal(tokenCount, 1);
  });

  it('GAP-08: blocks concurrent WELCOME10 first-order checkouts for the same email', async () => {
    const env = createTestEnv();
    wrapAsyncDelayDb(env.DB, 8);

    await mockFetch(makeStripeOkHandler('cs_w10_race'), async (calls) => {
      const payload = {
        email: 'w10_race@entiu.store',
        couponCode: 'WELCOME10',
        items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
      };
      const [r1, r2] = await Promise.all([
        worker.fetch(postJson('/api/checkout', payload), env),
        worker.fetch(postJson('/api/checkout', payload), env),
      ]);
      const statuses = [r1.status, r2.status].sort((a, b) => a - b);
      assert.deepEqual(statuses, [200, 400]);
      assert.equal(calls.length, 1);

      const orderCount = env.DB.sqlite.prepare(
        "SELECT COUNT(*) AS c FROM orders WHERE customer_email = 'w10_race@entiu.store'"
      ).get().c;
      assert.equal(orderCount, 1);
    });
  });

  it('GAP-09: strictly rejects 0, -5, "NaN", "abc", true, 1.5, and 999999 qty with 400 and 0 DB writes', async () => {
    const env = createTestEnv();
    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;

    for (const badQty of [0, -5, 'NaN', 'abc', true, 1.5, 999999]) {
      await mockFetch(makeStripeOkHandler('cs_bad_qty_adv'), async (calls) => {
        const res = await worker.fetch(
          postJson('/api/checkout', {
            email: 'strictqty@entiu.store',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: badQty }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for qty=${JSON.stringify(badQty)}, got ${res.status}`);
        assert.equal(calls.length, 0);
      });
    }

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);
  });

  it('GAP-23: cancels stale >24h abandoned WELCOME10 pending_payment orders without orphaned Stripe calls and rejects active <=24h pending WELCOME10 with 0 Stripe calls', async () => {
    const env = createTestEnv();

    // 1. Stale -25h abandoned pending_payment WELCOME10 order -> cancelled cleanly, new checkout succeeds (1 Stripe call, 0 orphaned sessions)
    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, coupon_code, stripe_session_id, payment_status, created_at)
       VALUES ('ENT-STALE-W10', 'stalew10@entiu.store', 1500, 150, 1350, 'WELCOME10', 'cs_stale_w10', 'pending_payment', datetime('now', '-25 hours'))`
    ).run();

    await mockFetch(makeStripeOkHandler('cs_fresh_after_stale'), async (calls) => {
      const res = await worker.fetch(
        postJson('/api/checkout', {
          email: 'stalew10@entiu.store',
          couponCode: 'WELCOME10',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      assert.equal(calls.length, 1);
      const oldRow = env.DB.sqlite.prepare("SELECT payment_status, fulfillment_status FROM orders WHERE id = 'ENT-STALE-W10'").get();
      assert.equal(oldRow.payment_status, 'cancelled');
      assert.equal(oldRow.fulfillment_status, 'cancelled');
    });

    // 2. Active -1h pending_payment WELCOME10 order -> rejected with 400 and 0 Stripe calls
    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, coupon_code, stripe_session_id, payment_status, created_at)
       VALUES ('ENT-ACTIVE-W10', 'activew10@entiu.store', 1500, 150, 1350, 'WELCOME10', 'cs_active_w10', 'pending_payment', datetime('now', '-1 hour'))`
    ).run();

    await mockFetch(makeStripeOkHandler('cs_should_not_be_called'), async (calls) => {
      const res = await worker.fetch(
        postJson('/api/checkout', {
          email: 'activew10@entiu.store',
          couponCode: 'WELCOME10',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Coupon is valid for first orders only' });
      assert.equal(calls.length, 0);
    });
  });

  it('GAP-23 (D1 backward compatibility): cancels stale -25h pending_payment WELCOME10 order and returns 200 on exact pre-Phase-2 HEAD orders CHECK constraint + idx_orders_first_coupon_email', async () => {
    const currentSchema = fs.readFileSync(new URL('../schema.sql', import.meta.url), 'utf8');
    const prePhase2Schema = currentSchema.replace(
      /CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_first_coupon_email[\s\S]*?;\s*$/,
      ''
    );
    const db = createD1FromSchema(prePhase2Schema);
    // Simulate re-applying current schema.sql onto existing pre-Phase-2 live D1 entiu-db
    db.sqlite.exec(currentSchema);

    const ordersDdl = db.sqlite.prepare("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'orders'").get()?.sql || '';
    assert.ok(
      ordersDdl.includes("CHECK (payment_status IN ('pending_payment','payment_confirmed','failed','refunded','cancelled'))"),
      `Expected exact pre-Phase-2 orders payment_status CHECK constraint, got: ${ordersDdl}`
    );
    assert.equal(ordersDdl.includes('expired'), false);

    const idxRow = db.sqlite.prepare("SELECT name FROM sqlite_master WHERE type = 'index' AND name = 'idx_orders_first_coupon_email'").get();
    assert.equal(idxRow?.name, 'idx_orders_first_coupon_email');

    const env = createTestEnv({ DB: db });
    db.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, coupon_code, stripe_session_id, payment_status, fulfillment_status, created_at)
       VALUES ('ENT-LIVE-STALE', 'live-stale@entiu.store', 1500, 150, 1350, 'WELCOME10', 'cs_live_stale', 'pending_payment', 'pending_payment', datetime('now', '-25 hours'))`
    ).run();

    await mockFetch(makeStripeOkHandler('cs_live_fresh'), async (calls) => {
      const res = await worker.fetch(
        postJson('/api/checkout', {
          email: 'live-stale@entiu.store',
          couponCode: 'WELCOME10',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      assert.equal(calls.length, 1);

      const oldRow = db.sqlite.prepare("SELECT payment_status, fulfillment_status FROM orders WHERE id = 'ENT-LIVE-STALE'").get();
      assert.equal(oldRow.payment_status, 'cancelled');
      assert.equal(oldRow.fulfillment_status, 'cancelled');

      const activeCount = db.sqlite.prepare(
        "SELECT COUNT(*) AS c FROM orders WHERE customer_email = 'live-stale@entiu.store' AND coupon_code = 'WELCOME10' AND payment_status = 'pending_payment'"
      ).get().c;
      assert.equal(activeCount, 1);
    });
  });

  it('GAP-24: handles concurrent duplicate POST /api/auth/register with [201, 409] instead of 500', async () => {
    const env = createTestEnv();
    wrapAsyncDelayDb(env.DB, 10);

    const reqPayload = {
      email: 'concurrent-reg@entiu.store',
      password: 'Password123!',
      full_name: 'Concurrent User',
    };
    const [r1, r2] = await Promise.all([
      worker.fetch(postJson('/api/auth/register', reqPayload), env),
      worker.fetch(postJson('/api/auth/register', reqPayload), env),
    ]);
    const statuses = [r1.status, r2.status].sort((a, b) => a - b);
    assert.deepEqual(statuses, [201, 409]);

    const userCount = env.DB.sqlite.prepare(
      "SELECT COUNT(*) AS c FROM users WHERE email = 'concurrent-reg@entiu.store'"
    ).get().c;
    assert.equal(userCount, 1);
  });
});
