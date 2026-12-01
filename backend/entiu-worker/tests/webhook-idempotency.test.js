import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, signStripe } from './helpers/test-env.js';

function seedPendingOrder(db, {
  orderId = 'ENT-20261127-IDEMP1',
  sessionId = 'cs_test_idemp_1',
  items = [
    { id: 'ITM-1', templateId: 'ENTIU-AUTO-001', pkg: 'zip', unit: 1500, qty: 1 },
    { id: 'ITM-2', templateId: 'ENTIU-LAW-001', pkg: 'turnkey', unit: 6000, qty: 1 },
  ],
} = {}) {
  const subtotal = items.reduce((sum, it) => sum + it.unit * it.qty, 0);
  db.sqlite.prepare(
    `INSERT INTO orders (id, customer_email, currency, subtotal_minor, discount_minor, total_minor, stripe_session_id)
     VALUES (?, ?, 'GBP', ?, 0, ?, ?)`
  ).run(orderId, 'buyer@entiu.store', subtotal, subtotal, sessionId);

  const insertItem = db.sqlite.prepare(
    `INSERT INTO order_items (id, order_id, template_id, package_type, unit_price_minor, quantity)
     VALUES (?, ?, ?, ?, ?, ?)`
  );
  for (const it of items) {
    insertItem.run(it.id, orderId, it.templateId, it.pkg, it.unit, it.qty);
  }
}

function sendSignedWebhook(env, eventObj) {
  const rawBody = JSON.stringify(eventObj);
  const sig = signStripe(rawBody, env.STRIPE_WEBHOOK_SECRET);
  return worker.fetch(
    new Request('https://entiu.store/api/webhooks/stripe', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Stripe-Signature': sig,
      },
      body: rawBody,
    }),
    env
  );
}

describe('Stripe webhook fulfillment, R2 download tokens, and idempotency', () => {
  it('fulfills paid checkout order, creates 7-day download_tokens per item, logs audit, and enables R2 download', async () => {
    const env = createTestEnv();
    seedPendingOrder(env.DB);

    const event = {
      id: 'evt_checkout_fresh_1',
      type: 'checkout.session.completed',
      data: {
        object: {
          id: 'cs_test_idemp_1',
          payment_intent: 'pi_confirmed_100', payment_status: 'paid', amount_total: 7500, currency: 'gbp',
        },
      },
    };

    const res = await sendSignedWebhook(env, event);
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), { received: true });

    const order = env.DB.sqlite.prepare('SELECT * FROM orders WHERE id = ?').get('ENT-20261127-IDEMP1');
    assert.equal(order.payment_status, 'payment_confirmed');
    assert.equal(order.fulfillment_status, 'awaiting_information');
    assert.equal(order.stripe_payment_intent, 'pi_confirmed_100');

    const tokens = env.DB.sqlite
      .prepare("SELECT *, (julianday(expires_at) - julianday(created_at)) AS ttl_days FROM download_tokens WHERE order_id = ? ORDER BY template_id")
      .all('ENT-20261127-IDEMP1');
    assert.equal(tokens.length, 1);
    assert.deepEqual(tokens.map(t => t.template_id), ['ENTIU-AUTO-001']);
    for (const tok of tokens) {
      assert.match(tok.token, /^[a-f0-9]{48}$/);
      assert.equal(tok.r2_object_key, `zips/${tok.template_id}.zip`);
      assert.equal(tok.download_count, 0);
      assert.ok(Math.abs(tok.ttl_days - 7) < 0.05, `Expected ~7d TTL, got ${tok.ttl_days}`);
    }

    const audits = env.DB.sqlite.prepare('SELECT * FROM audit_logs WHERE target_id = ?').all('ENT-20261127-IDEMP1');
    assert.equal(audits.length, 1);
    assert.equal(audits[0].actor_user_id, 'stripe_webhook');
    assert.equal(audits[0].action, 'order.paid');
    assert.deepEqual(JSON.parse(audits[0].meta_json), { stripe_event: 'evt_checkout_fresh_1' });

    const dlRes = await worker.fetch(
      new Request(`https://entiu.store/api/downloads/${tokens[0].token}`),
      env
    );
    assert.equal(dlRes.status, 200);
    assert.equal(dlRes.headers.get('Content-Type'), 'application/zip');
    assert.equal(dlRes.headers.get('Content-Disposition'), 'attachment; filename="ENTIU-AUTO-001.zip"');
    assert.equal(dlRes.headers.get('Cache-Control'), 'private, no-store');
    const bytes = new Uint8Array(await dlRes.arrayBuffer());
    assert.deepEqual(Array.from(bytes.slice(0, 4)), [0x50, 0x4b, 0x03, 0x04]);

    const afterDl = env.DB.sqlite.prepare('SELECT download_count FROM download_tokens WHERE token = ?').get(tokens[0].token);
    assert.equal(afterDl.download_count, 1);
  });

  it('blocks download token if order is unpaid or token is expired', async () => {
    const env = createTestEnv();
    seedPendingOrder(env.DB, { orderId: 'ENT-20261127-UNPAID', sessionId: 'cs_unpaid' });
    env.DB.sqlite.prepare(
      `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at)
       VALUES (?, ?, ?, ?, datetime('now', '+7 days'))`
    ).run('a'.repeat(48), 'ENT-20261127-UNPAID', 'ENTIU-AUTO-001', 'zips/ENTIU-AUTO-001.zip');

    const unpaidRes = await worker.fetch(new Request(`https://entiu.store/api/downloads/${'a'.repeat(48)}`), env);
    assert.equal(unpaidRes.status, 403);

    env.DB.sqlite.prepare("UPDATE orders SET payment_status = 'payment_confirmed' WHERE id = ?").run('ENT-20261127-UNPAID');
    env.DB.sqlite.prepare("UPDATE download_tokens SET expires_at = datetime('now', '-1 minute') WHERE token = ?").run('a'.repeat(48));

    const expiredRes = await worker.fetch(new Request(`https://entiu.store/api/downloads/${'a'.repeat(48)}`), env);
    assert.equal(expiredRes.status, 403);
  });

  it('enforces download_tokens.max_downloads boundary (9 -> 200 and increments to 10, 10 -> 403)', async () => {
    const env = createTestEnv();
    seedPendingOrder(env.DB, { orderId: 'ENT-20261127-MAXDL', sessionId: 'cs_maxdl' });
    env.DB.sqlite.prepare("UPDATE orders SET payment_status = 'payment_confirmed' WHERE id = ?").run('ENT-20261127-MAXDL');

    const tok = 'b'.repeat(48);
    env.DB.sqlite.prepare(
      `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at, download_count, max_downloads)
       VALUES (?, ?, ?, ?, datetime('now', '+7 days'), 9, 10)`
    ).run(tok, 'ENT-20261127-MAXDL', 'ENTIU-AUTO-001', 'zips/ENTIU-AUTO-001.zip');

    const ninthRes = await worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env);
    assert.equal(ninthRes.status, 200);
    const afterNinth = env.DB.sqlite.prepare('SELECT download_count FROM download_tokens WHERE token = ?').get(tok);
    assert.equal(afterNinth.download_count, 10);

    const tenthRes = await worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env);
    assert.equal(tenthRes.status, 403);
    assert.deepEqual(await tenthRes.json(), { error: 'Unauthorized or expired download token.' });
    const afterTenth = env.DB.sqlite.prepare('SELECT download_count FROM download_tokens WHERE token = ?').get(tok);
    assert.equal(afterTenth.download_count, 10);
  });

  it('treats duplicate event_id as idempotent with zero DB mutation', async () => {
    const env = createTestEnv();
    seedPendingOrder(env.DB);

    const firstEvent = {
      id: 'evt_dup_1',
      type: 'checkout.session.completed',
      data: { object: { id: 'cs_test_idemp_1', payment_intent: 'pi_original', payment_status: 'paid', amount_total: 7500, currency: 'gbp' } },
    };
    const res1 = await sendSignedWebhook(env, firstEvent);
    assert.equal(res1.status, 200);
    assert.deepEqual(await res1.json(), { received: true });

    const snapOrders = env.DB.sqlite.prepare('SELECT * FROM orders').all();
    const snapTokens = env.DB.sqlite.prepare('SELECT * FROM download_tokens ORDER BY token').all();
    const snapAudits = env.DB.sqlite.prepare('SELECT * FROM audit_logs ORDER BY id').all();
    const snapEvents = env.DB.sqlite.prepare('SELECT * FROM stripe_events ORDER BY event_id').all();

    const replayEvent = {
      id: 'evt_dup_1',
      type: 'checkout.session.completed',
      data: { object: { id: 'cs_test_idemp_1', payment_intent: 'pi_tampered_replay' } },
    };
    const res2 = await sendSignedWebhook(env, replayEvent);
    assert.equal(res2.status, 200);
    assert.deepEqual(await res2.json(), { received: true, duplicate: true });

    assert.deepEqual(env.DB.sqlite.prepare('SELECT * FROM orders').all(), snapOrders);
    assert.deepEqual(env.DB.sqlite.prepare('SELECT * FROM download_tokens ORDER BY token').all(), snapTokens);
    assert.deepEqual(env.DB.sqlite.prepare('SELECT * FROM audit_logs ORDER BY id').all(), snapAudits);
    assert.deepEqual(env.DB.sqlite.prepare('SELECT * FROM stripe_events ORDER BY event_id').all(), snapEvents);
  });

  it('never fulfills unpaid completion, rejects wrong amount/currency, then accepts async success exactly once', async () => {
    const env = createTestEnv();
    seedPendingOrder(env.DB);
    const object = { id: 'cs_test_idemp_1', payment_intent: 'pi_async', amount_total: 7500, currency: 'gbp' };
    const send = (id, type, patch) => sendSignedWebhook(env, { id, type, data: { object: {...object, ...patch} } });
    assert.equal((await send('evt_wait', 'checkout.session.completed', {payment_status:'unpaid'})).status, 200);
    assert.equal(env.DB.sqlite.prepare('SELECT payment_status FROM orders').get().payment_status, 'pending_payment');
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM download_tokens').get().c, 0);
    assert.equal((await send('evt_wrong_amount', 'checkout.session.async_payment_succeeded', {payment_status:'paid',amount_total:1})).status, 400);
    assert.equal((await send('evt_wrong_currency', 'checkout.session.async_payment_succeeded', {payment_status:'paid',currency:'usd'})).status, 400);
    assert.equal(env.DB.sqlite.prepare('SELECT payment_status FROM orders').get().payment_status, 'pending_payment');
    assert.equal((await send('evt_paid', 'checkout.session.async_payment_succeeded', {payment_status:'paid'})).status, 200);
    assert.equal(env.DB.sqlite.prepare('SELECT payment_status FROM orders').get().payment_status, 'payment_confirmed');
    const count = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM download_tokens').get().c;
    assert.equal(count, 1);
    assert.equal((await send('evt_paid_again', 'checkout.session.completed', {payment_status:'paid'})).status, 200);
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM download_tokens').get().c, count);
  });

  it('revokes downloads on a verified full refund but not a partial refund', async () => {
    const env=createTestEnv();
    seedPendingOrder(env.DB);
    await sendSignedWebhook(env,{id:'evt_paid_refund',type:'checkout.session.completed',data:{object:{id:'cs_test_idemp_1',payment_intent:'pi_refund',payment_status:'paid',amount_total:7500,currency:'gbp'}}});
    const tok=env.DB.sqlite.prepare('SELECT token FROM download_tokens').get().token;
    for(const [id,refunded,amount_refunded] of [['evt_partial',false,100],['evt_full',true,7500]]) {
      const r=await sendSignedWebhook(env,{id,type:'charge.refunded',data:{object:{payment_intent:'pi_refund',refunded,amount_refunded,amount:7500,currency:'gbp'}}});
      assert.equal(r.status,200);
      assert.equal(env.DB.sqlite.prepare('SELECT payment_status FROM orders').get().payment_status,refunded?'refunded':'payment_confirmed');
    }
    const dl=await worker.fetch(new Request('https://entiu.store/api/downloads/'+tok),env);
    assert.equal(dl.status,403);
  });
  it('handles non-checkout events and unknown sessions idempotently without creating tokens', async () => {
    const env = createTestEnv();

    const nonCheckout = {
      id: 'evt_pi_only_1',
      type: 'payment_intent.succeeded',
      data: { object: { id: 'pi_unrelated' } },
    };
    const r1 = await sendSignedWebhook(env, nonCheckout);
    assert.equal(r1.status, 200);
    assert.deepEqual(await r1.json(), { received: true });

    const r2 = await sendSignedWebhook(env, nonCheckout);
    assert.equal(r2.status, 200);
    assert.deepEqual(await r2.json(), { received: true, duplicate: true });

    const unknownSession = {
      id: 'evt_unknown_sess_1',
      type: 'checkout.session.completed',
      data: { object: { id: 'cs_does_not_exist', payment_intent: 'pi_none' } },
    };
    const r3 = await sendSignedWebhook(env, unknownSession);
    assert.equal(r3.status, 200);
    assert.deepEqual(await r3.json(), { received: true });

    const r4 = await sendSignedWebhook(env, unknownSession);
    assert.equal(r4.status, 200);
    assert.deepEqual(await r4.json(), { received: true, duplicate: true });

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM download_tokens').get().c, 0);
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM audit_logs').get().c, 0);
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM stripe_events').get().c, 2);
  });
});
