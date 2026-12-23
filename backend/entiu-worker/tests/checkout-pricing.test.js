import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, mockFetch, seedUserSession } from './helpers/test-env.js';

function checkoutReq(body, headers = {}) {
  return new Request('https://entiu.store/api/checkout', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  });
}

function makeStripeOkHandler(sessionId = 'cs_test_checkout_1') {
  return async (_url, init) => {
    const params = new URLSearchParams(init.body);
    return new Response(
      JSON.stringify({
        id: sessionId,
        url: `https://checkout.stripe.com/pay/${sessionId}`,
        echo_unit_amount: params.get('line_items[0][price_data][unit_amount]'),
      }),
      { status: 200, headers: { 'Content-Type': 'application/json' } }
    );
  };
}

describe('Server-side checkout pricing, quantity clamping, and WELCOME10 -10% math', () => {
  it('enforces authoritative GBP prices (zip=1500, turnkey=6000) and ignores tampered client prices', async () => {
    const env = createTestEnv();

    await mockFetch(makeStripeOkHandler('cs_tamper_1'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'Client@Example.com',
          items: [
            { code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1, price: 1, unit_amount: 1, total: 1 },
            { code: 'ENTIU-LAW-001', plan: 'turnkey', qty: 1, price: 0, discount: 9999 },
          ],
          total: 1,
          subtotal: 1,
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      assert.equal(data.ok, true);
      assert.match(data.orderId, /^ENT-\d{8}-[A-F0-9]{6}$/);

      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][currency]'), 'gbp');
      assert.equal(sent.get('line_items[0][price_data][unit_amount]'), '7500');
      assert.equal(sent.get('customer_email'), 'client@example.com');

      const order = env.DB.sqlite.prepare('SELECT * FROM orders WHERE id = ?').get(data.orderId);
      assert.equal(order.subtotal_minor, 7500);
      assert.equal(order.discount_minor, 0);
      assert.equal(order.total_minor, 7500);
      assert.equal(order.coupon_code, null);

      const items = env.DB.sqlite.prepare('SELECT * FROM order_items WHERE order_id = ? ORDER BY package_type').all(data.orderId);
      assert.equal(items.length, 2);
      assert.equal(items[0].package_type, 'turnkey');
      assert.equal(items[0].unit_price_minor, 6000);
      assert.equal(items[1].package_type, 'zip');
      assert.equal(items[1].unit_price_minor, 1500);
    });
  });

  it('rejects non-integer, zero, negative, boolean, string, and oversized (>20) qty with 400 while accepting integers 1..20', async () => {
    const env = createTestEnv();

    for (const badQty of [0, -5, 'abc', 'NaN', true, null, 1.5, 99, 999999]) {
      await mockFetch(makeStripeOkHandler('cs_qty_bad'), async (calls) => {
        const res = await worker.fetch(
          checkoutReq({
            email: 'qty@entiu.store',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: badQty }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for qty=${JSON.stringify(badQty)}, got ${res.status}`);
        assert.equal(calls.length, 0);
      });
    }

    for (const [goodQty, expectedTotal] of [[3, 4500], [20, 30000]]) {
      await mockFetch(makeStripeOkHandler(`cs_qty_ok_${goodQty}`), async (calls) => {
        const res = await worker.fetch(
          checkoutReq({
            email: 'qty@entiu.store',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: goodQty }],
          }),
          env
        );
        assert.equal(res.status, 200);
        const body = await res.json();
        const sent = new URLSearchParams(calls[0].init.body);
        assert.equal(sent.get('line_items[0][price_data][unit_amount]'), String(expectedTotal));

        const item = env.DB.sqlite.prepare('SELECT quantity FROM order_items WHERE order_id = ?').get(body.orderId);
        assert.equal(item.quantity, goodQty);
      });
    }
  });

  it('computes WELCOME10 -10% discount accurately for ZIP (1350), Turnkey (5400), and combined (6750)', async () => {
    const env = createTestEnv();
    const cases = [
      {
        coupon: 'WELCOME10',
        items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        subtotal: 1500,
        discount: 150,
        total: 1350,
      },
      {
        coupon: ' welcome10 ',
        items: [{ code: 'ENTIU-LAW-001', plan: 'turnkey', qty: 1 }],
        subtotal: 6000,
        discount: 600,
        total: 5400,
      },
      {
        coupon: 'WELCOME10',
        items: [
          { code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 },
          { code: 'ENTIU-LAW-001', plan: 'turnkey', qty: 1 },
        ],
        subtotal: 7500,
        discount: 750,
        total: 6750,
      },
    ];

    let idx = 0;
    for (const c of cases) {
      idx += 1;
      await mockFetch(makeStripeOkHandler(`cs_welcome_${idx}`), async (calls) => {
        const res = await worker.fetch(
          checkoutReq({ email: `promo-${idx}@entiu.store`, coupon: c.coupon, items: c.items }),
          env
        );
        assert.equal(res.status, 200);
        const body = await res.json();

        const sent = new URLSearchParams(calls[0].init.body);
        assert.equal(sent.get('line_items[0][price_data][unit_amount]'), String(c.total));

        const order = env.DB.sqlite.prepare('SELECT * FROM orders WHERE id = ?').get(body.orderId);
        assert.equal(order.subtotal_minor, c.subtotal);
        assert.equal(order.discount_minor, c.discount);
        assert.equal(order.total_minor, c.total);
        assert.equal(order.coupon_code, 'WELCOME10');
      });
    }
  });

  it('rejects inactive (active=0) and unknown coupons with 400 BEFORE calling Stripe and without DB writes', async () => {
    const env = createTestEnv();
    env.DB.sqlite.prepare(
      "INSERT INTO coupons (code, discount_percent, first_order_only, active) VALUES ('EXPIRED20', 20, 1, 0)"
    ).run();

    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;
    const itemsBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM order_items').get().c;

    for (const badCoupon of ['EXPIRED20', 'FAKE10', 'NONEXISTENT']) {
      await mockFetch(makeStripeOkHandler(`cs_bad_${badCoupon}`), async (calls) => {
        const res = await worker.fetch(
          checkoutReq({
            email: 'badcoupon@entiu.store',
            coupon: badCoupon,
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for coupon ${badCoupon}, got ${res.status}`);
        assert.deepEqual(await res.json(), { error: 'Invalid or inactive coupon code' });
        assert.equal(calls.length, 0, `Expected 0 Stripe API calls for coupon ${badCoupon}`);
      });
    }

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM order_items').get().c, itemsBefore);
  });

  it('enforces WELCOME10 first_order_only=1 across active discounted pending orders, customer_email, and user_id', async () => {
    const env = createTestEnv();
    const user = seedUserSession(env.DB, { id: 'USR-REPEAT1', email: 'repeat@entiu.store' });

    // A prior pending_payment order WITHOUT coupon does NOT block WELCOME10
    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, user_id, customer_email, subtotal_minor, discount_minor, total_minor, coupon_code, payment_status)
       VALUES ('ENT-20261127-PEND0', ?, ?, 1500, 0, 1500, NULL, 'pending_payment')`
    ).run(user.userId, user.email);

    await mockFetch(makeStripeOkHandler('cs_first_ok'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq(
          {
            email: user.email,
            coupon: 'WELCOME10',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
          },
          { Cookie: user.cookie }
        ),
        env
      );
      assert.equal(res.status, 200);
      assert.equal(calls.length, 1);
      const body = await res.json();
      const order = env.DB.sqlite.prepare('SELECT * FROM orders WHERE id = ?').get(body.orderId);
      assert.equal(order.discount_minor, 150);
      assert.equal(order.total_minor, 1350);

      // Active pending_payment order WITH WELCOME10 blocks a second WELCOME10 checkout immediately
      const secondPending = await worker.fetch(
        checkoutReq(
          {
            email: user.email,
            coupon: 'WELCOME10',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
          },
          { Cookie: user.cookie }
        ),
        env
      );
      assert.equal(secondPending.status, 400);
      assert.equal(calls.length, 1);
    });

    // Mark prior order as payment_confirmed -> subsequent WELCOME10 must be rejected with 400 and 0 Stripe calls
    env.DB.sqlite.prepare(
      "UPDATE orders SET payment_status = 'payment_confirmed' WHERE id = 'ENT-20261127-PEND0'"
    ).run();
    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;
    const itemsBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM order_items').get().c;

    // Blocked by matching customer_email (guest checkout)
    await mockFetch(makeStripeOkHandler('cs_repeat_email'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'REPEAT@entiu.store',
          coupon: 'WELCOME10',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Coupon is valid for first orders only' });
      assert.equal(calls.length, 0);
    });

    // Blocked by matching authenticated user_id even when using a different email
    await mockFetch(makeStripeOkHandler('cs_repeat_uid'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq(
          {
            email: 'alt-email@entiu.store',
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
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM order_items').get().c, itemsBefore);
  });

  it('normalizes plan casing (ZIP -> zip, Turnkey -> turnkey) and rejects invalid plan or fractional qty with 400 before Stripe', async () => {
    const env = createTestEnv();

    await mockFetch(makeStripeOkHandler('cs_norm_plan'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'norm@entiu.store',
          items: [
            { code: 'ENTIU-AUTO-001', plan: ' ZIP ', qty: 1 },
            { code: 'ENTIU-LAW-001', plan: 'Turnkey', qty: 1 },
          ],
        }),
        env
      );
      assert.equal(res.status, 200);
      assert.equal(calls.length, 1);
      const body = await res.json();
      const order = env.DB.sqlite.prepare('SELECT * FROM orders WHERE id = ?').get(body.orderId);
      assert.equal(order.subtotal_minor, 7500);
      assert.equal(order.total_minor, 7500);

      const items = env.DB.sqlite.prepare('SELECT * FROM order_items WHERE order_id = ? ORDER BY package_type').all(body.orderId);
      assert.equal(items[0].package_type, 'turnkey');
      assert.equal(items[0].unit_price_minor, 6000);
      assert.equal(items[1].package_type, 'zip');
      assert.equal(items[1].unit_price_minor, 1500);
    });

    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;

    await mockFetch(makeStripeOkHandler('cs_bad_plan'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'badplan@entiu.store',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'enterprise', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 400);
      assert.deepEqual(await res.json(), { error: 'Invalid plan' });
      assert.equal(calls.length, 0);
    });

    for (const fracQty of [1.5, '2.5']) {
      await mockFetch(makeStripeOkHandler('cs_bad_qty'), async (calls) => {
        const res = await worker.fetch(
          checkoutReq({
            email: 'badqty@entiu.store',
            items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: fracQty }],
          }),
          env
        );
        assert.equal(res.status, 400);
        assert.deepEqual(await res.json(), { error: 'Quantity must be an integer' });
        assert.equal(calls.length, 0);
      });
    }

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);
  });

  it('enforces Math.max(50, subtotal - discount) 50p floor when a 99% coupon is returned by DB', async () => {
    const env = createTestEnv();
    // schema.sql CHECK limits persisted discount_percent to 90; seed valid FK row then mock coupon lookup returning 99%
    env.DB.sqlite.prepare(
      "INSERT INTO coupons (code, discount_percent, first_order_only, active) VALUES ('MEGA99', 90, 1, 1)"
    ).run();

    const realPrepare = env.DB.prepare.bind(env.DB);
    env.DB.prepare = (sql) => {
      if (sql.includes('FROM coupons WHERE code = ?')) {
        return {
          bind: () => ({
            first: async () => ({ code: 'MEGA99', discount_percent: 99, active: 1 }),
          }),
        };
      }
      return realPrepare(sql);
    };

    await mockFetch(makeStripeOkHandler('cs_floor_50'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'floor@entiu.store',
          coupon: 'MEGA99',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const body = await res.json();
      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][unit_amount]'), '50');

      const order = env.DB.sqlite.prepare('SELECT * FROM orders WHERE id = ?').get(body.orderId);
      assert.equal(order.subtotal_minor, 1500);
      assert.equal(order.discount_minor, 1485);
      assert.equal(order.total_minor, 50);
    });
  });

  it('returns 400 on invalid payload, 503 when STRIPE_SECRET_KEY is missing, and 502 on Stripe error', async () => {
    const noKeyEnv = createTestEnv({ STRIPE_SECRET_KEY: '' });
    const res503 = await worker.fetch(
      checkoutReq({ email: 'a@b.com', items: [{ code: 'ENTIU-AUTO-001', plan: 'zip' }] }),
      noKeyEnv
    );
    assert.equal(res503.status, 503);

    const env = createTestEnv();
    const res400Empty = await worker.fetch(checkoutReq({ email: 'a@b.com', items: [] }), env);
    assert.equal(res400Empty.status, 400);

    const res400Email = await worker.fetch(
      checkoutReq({ email: 'invalid', items: [{ code: 'ENTIU-AUTO-001', plan: 'zip' }] }),
      env
    );
    assert.equal(res400Email.status, 400);

    await mockFetch(
      async () =>
        new Response(JSON.stringify({ error: { message: 'Stripe rate limit' } }), {
          status: 429,
          headers: { 'Content-Type': 'application/json' },
        }),
      async () => {
        const res502 = await worker.fetch(
          checkoutReq({ email: 'a@b.com', items: [{ code: 'ENTIU-AUTO-001', plan: 'zip' }] }),
          env
        );
        assert.equal(res502.status, 502);
        assert.deepEqual(await res502.json(), { error: 'Stripe rate limit' });
      }
    );
  });

  it('supports 33-currency Stripe presentment (PLN/EUR/JPY), localized Stripe UI, lang return URLs, tax ID & invoice creation', async () => {
    const env = createTestEnv();

    // Polish buyer paying in PLN (£15 * 5.3497 = 80 PLN -> 8000 groszy)
    await mockFetch(makeStripeOkHandler('cs_pln_1'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'klient@firma.pl',
          currency: 'PLN',
          locale: 'pl',
          template_locale: 'pl',
          items: [{ code: 'ENTIU-AGENCY-002', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      assert.equal(data.currency, 'PLN');
      assert.equal(data.locale, 'pl');

      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][currency]'), 'pln');
      assert.equal(sent.get('line_items[0][price_data][unit_amount]'), '8000');
      assert.equal(sent.get('locale'), 'pl');
      assert.equal(sent.get('tax_id_collection[enabled]'), 'true');
      assert.equal(sent.get('invoice_creation[enabled]'), 'true');
      assert.equal(sent.get('billing_address_collection'), 'auto');
      assert.match(sent.get('success_url'), /&lang=pl$/);
      assert.match(sent.get('cancel_url'), /&lang=pl$/);
      assert.equal(sent.get('metadata[template_locale]'), 'pl');

      const order = env.DB.sqlite.prepare('SELECT currency, total_minor FROM orders WHERE id = ?').get(data.orderId);
      assert.equal(order.currency, 'PLN');
      assert.equal(order.total_minor, 8000);
    });

    // Japanese buyer paying in zero-decimal JPY (£15 * 193.50 = 2903 JPY)
    await mockFetch(makeStripeOkHandler('cs_jpy_1'), async (calls) => {
      const res = await worker.fetch(
        checkoutReq({
          email: 'buyer@tokyo.jp',
          currency: 'JPY',
          locale: 'ja',
          template_locale: 'ja',
          items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][currency]'), 'jpy');
      assert.equal(sent.get('line_items[0][price_data][unit_amount]'), '2903');
      assert.equal(sent.get('locale'), 'ja');
      assert.match(sent.get('success_url'), /&lang=ja$/);
    });
  });
});
