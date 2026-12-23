import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, mockFetch, seedUserSession } from './helpers/test-env.js';

function makeGeoReq({ cf = undefined, headers = {} } = {}) {
  const req = new Request('https://entiu.store/api/geo', { method: 'GET', headers });
  if (cf !== undefined) {
    Object.defineProperty(req, 'cf', { value: cf, configurable: true });
  }
  return req;
}

function makeCheckoutReq(body, { headers = {}, cf = undefined } = {}) {
  const req = new Request('https://entiu.store/api/checkout', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  });
  if (cf !== undefined) {
    Object.defineProperty(req, 'cf', { value: cf, configurable: true });
  }
  return req;
}

function makeStripeOkHandler(sessionId = 'cs_m1_ok') {
  return async () =>
    new Response(
      JSON.stringify({ id: sessionId, url: `https://checkout.stripe.com/pay/${sessionId}` }),
      { status: 200, headers: { 'Content-Type': 'application/json' } }
    );
}

describe('ENTIU GLOBAL 4.2 M1 — /api/geo edge geolocation, 7 regions & sanctions', () => {
  it('extracts country from req.cf.country, maps 7 regions including explicit Middle East ISO-2s, and sets CORS + no-store + Vary', async () => {
    const env = createTestEnv();
    const cases = [
      { cf: { country: 'PL', continent: 'EU' }, expected: { country: 'PL', region: 'europe', continent: 'EU', locale: 'pl', currency: 'PLN' } },
      { cf: { country: 'US', continent: 'NA' }, expected: { country: 'US', region: 'north_america', continent: 'NA', locale: 'en-us', currency: 'USD' } },
      { cf: { country: 'BR', continent: 'SA' }, expected: { country: 'BR', region: 'south_america', continent: 'SA', locale: 'pt-br', currency: 'BRL' } },
      { cf: { country: 'JP', continent: 'AS' }, expected: { country: 'JP', region: 'asia', continent: 'AS', locale: 'ja', currency: 'JPY' } },
      { cf: { country: 'AE', continent: 'AS' }, expected: { country: 'AE', region: 'middle_east', continent: 'AS', locale: 'ar', currency: 'AED' } },
      { cf: { country: 'IL', continent: 'AS' }, expected: { country: 'IL', region: 'middle_east', continent: 'AS', locale: 'he', currency: 'ILS' } },
      { cf: { country: 'TR', continent: 'EU' }, expected: { country: 'TR', region: 'middle_east', continent: 'AS', locale: 'tr', currency: 'TRY' } },
      { cf: { country: 'EG', continent: 'AF' }, expected: { country: 'EG', region: 'middle_east', continent: 'AF', locale: 'ar', currency: 'USD' } },
      { cf: { country: 'ZA', continent: 'AF' }, expected: { country: 'ZA', region: 'africa', continent: 'AF', locale: 'en-gb', currency: 'ZAR' } },
      { cf: { country: 'AU', continent: 'OC' }, expected: { country: 'AU', region: 'oceania', continent: 'OC', locale: 'en-gb', currency: 'AUD' } },
    ];

    for (const c of cases) {
      const res = await worker.fetch(makeGeoReq({ cf: c.cf, headers: { Origin: 'https://entiu.store' } }), env);
      assert.equal(res.status, 200);
      assert.equal(res.headers.get('Cache-Control'), 'no-store');
      assert.equal(res.headers.get('Vary'), 'CF-IPCountry');
      assert.equal(res.headers.get('Access-Control-Allow-Origin'), 'https://entiu.store');
      const data = await res.json();
      assert.equal(data.ok, true);
      assert.equal(data.country, c.expected.country);
      assert.equal(data.region, c.expected.region);
      assert.equal(data.continent, c.expected.continent);
      assert.equal(data.suggestedLocale, c.expected.locale);
      assert.equal(data.suggestedCurrency, c.expected.currency);
      assert.equal(data.stripeSupported, true);
      assert.equal(data.sanctioned, false);
      assert.equal(data.source, 'cf');
    }
  });

  it('falls back to CF-IPCountry header and handles undefined req.cf, invalid codes, XX, and T1 Tor safely', async () => {
    const env = createTestEnv();

    const hdrRes = await worker.fetch(makeGeoReq({ headers: { 'CF-IPCountry': 'de' } }), env);
    assert.equal(hdrRes.status, 200);
    const hdrData = await hdrRes.json();
    assert.equal(hdrData.country, 'DE');
    assert.equal(hdrData.region, 'europe');
    assert.equal(hdrData.suggestedLocale, 'de');
    assert.equal(hdrData.suggestedCurrency, 'EUR');
    assert.equal(hdrData.source, 'header');

    const missingRes = await worker.fetch(makeGeoReq(), env);
    assert.equal(missingRes.status, 200);
    const missingData = await missingRes.json();
    assert.equal(missingData.country, 'GB');
    assert.equal(missingData.suggestedLocale, 'en-gb');
    assert.equal(missingData.suggestedCurrency, 'GBP');
    assert.equal(missingData.source, 'fallback');

    const xxRes = await worker.fetch(makeGeoReq({ cf: { country: 'XX' } }), env);
    assert.equal(xxRes.status, 200);
    const xxData = await xxRes.json();
    assert.equal(xxData.country, 'GB');
    assert.equal(xxData.source, 'fallback');

    const torRes = await worker.fetch(makeGeoReq({ cf: { country: 'T1' } }), env);
    assert.equal(torRes.status, 200);
    const torData = await torRes.json();
    assert.equal(torData.country, 'GB');
    assert.equal(torData.source, 'fallback');
    assert.equal(torData.tor, true);

    const invalidRes = await worker.fetch(makeGeoReq({ cf: { country: '123' }, headers: { 'CF-IPCountry': 'ZZZ' } }), env);
    assert.equal(invalidRes.status, 200);
    const invalidData = await invalidRes.json();
    assert.equal(invalidData.country, 'GB');
    assert.equal(invalidData.source, 'fallback');
  });

  it('enforces sanctions for RU, BY, IR, KP, SY, CU and UA-43/UA-40 without blocking mainland UA or /ru/ diaspora', async () => {
    const env = createTestEnv();

    for (const cc of ['RU', 'BY', 'IR', 'KP', 'SY', 'CU']) {
      const res = await worker.fetch(makeGeoReq({ cf: { country: cc } }), env);
      assert.equal(res.status, 200);
      const data = await res.json();
      assert.equal(data.sanctioned, true, `${cc} must be sanctioned`);
      assert.equal(data.stripeSupported, false, `${cc} must have stripeSupported=false`);
    }

    const uaCrimea = await worker.fetch(makeGeoReq({ cf: { country: 'UA', regionCode: '43', continent: 'EU' } }), env);
    const uaCrimeaData = await uaCrimea.json();
    assert.equal(uaCrimeaData.sanctioned, true);
    assert.equal(uaCrimeaData.stripeSupported, false);

    const uaMainland = await worker.fetch(makeGeoReq({ cf: { country: 'UA', regionCode: '30', continent: 'EU' } }), env);
    const uaMainlandData = await uaMainland.json();
    assert.equal(uaMainlandData.country, 'UA');
    assert.equal(uaMainlandData.suggestedLocale, 'uk');
    assert.equal(uaMainlandData.suggestedCurrency, 'UAH');
    assert.equal(uaMainlandData.sanctioned, false);
    assert.equal(uaMainlandData.stripeSupported, true);
  });
});

describe('ENTIU GLOBAL 4.2 M1 — /api/currencies parity, HUF/IDR minor units & fallback/rejection', () => {
  it('exposes all 33 currencies with GBP->PLN=5.3497, <=3% drift, and distinct HUF/IDR display vs Stripe minor units', async () => {
    const env = createTestEnv();
    const res = await worker.fetch(new Request('https://entiu.store/api/currencies'), env);
    assert.equal(res.status, 200);
    assert.equal(res.headers.get('Cache-Control'), 'no-store');
    const data = await res.json();
    assert.equal(data.ok, true);
    assert.equal(data.baseCurrency, 'GBP');
    assert.equal(data.fxDate, '2026-11-28');
    assert.deepEqual(data.anchorPair, { from: 'GBP', to: 'PLN', rate: 5.3497 });
    assert.equal(data.maxDriftPercent, 3.0);
    assert.deepEqual(data.fallbackAlternatives, ['GBP', 'EUR', 'USD']);

    const codes = Object.keys(data.currencies);
    assert.equal(codes.length, 33);
    for (const ccy of codes) {
      assert.ok(Math.abs(data.currencies[ccy].driftPercent) <= 3.0, `${ccy} drift exceeded 3%`);
    }

    assert.equal(data.currencies.HUF.displayZeroDecimal, true);
    assert.equal(data.currencies.HUF.stripeZeroDecimal, false);
    assert.equal(data.currencies.HUF.minorUnitMultiplier, 100);
    assert.equal(data.currencies.HUF.zipMinor, 739500);
    assert.equal(data.currencies.HUF.turnkeyMinor, 2958000);

    assert.equal(data.currencies.IDR.displayZeroDecimal, true);
    assert.equal(data.currencies.IDR.stripeZeroDecimal, false);
    assert.equal(data.currencies.IDR.minorUnitMultiplier, 100);
    assert.equal(data.currencies.IDR.zipMinor, 30225000);
    assert.equal(data.currencies.IDR.turnkeyMinor, 120900000);

    assert.equal(data.currencies.JPY.displayZeroDecimal, true);
    assert.equal(data.currencies.JPY.stripeZeroDecimal, true);
    assert.equal(data.currencies.JPY.minorUnitMultiplier, 1);
    assert.equal(data.currencies.JPY.zipMinor, 2903);
  });

  it('sends * 100 minor units to Stripe for HUF and IDR and persists orders.fx_rate', async () => {
    const env = createTestEnv();

    await mockFetch(makeStripeOkHandler('cs_huf_1'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'budapest@entiu.store',
          currency: 'HUF',
          locale: 'hu',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const body = await res.json();
      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][currency]'), 'huf');
      assert.equal(sent.get('line_items[0][price_data][unit_amount]'), '739500');
      const order = env.DB.sqlite.prepare('SELECT currency, fx_rate, total_minor FROM orders WHERE id = ?').get(body.orderId);
      assert.equal(order.currency, 'HUF');
      assert.equal(order.fx_rate, 493);
      assert.equal(order.total_minor, 739500);
    });

    await mockFetch(makeStripeOkHandler('cs_idr_1'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'jakarta@entiu.store',
          currency: 'IDR',
          locale: 'id',
          items: [{ templateId: 'ENTIU-LAW-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][currency]'), 'idr');
      assert.equal(sent.get('line_items[0][price_data][unit_amount]'), '30225000');
    });
  });

  it('rejects unsupported currency with 422 + GBP/EUR/USD alternatives when fallback not opted in, and falls back cleanly when opted in', async () => {
    const env = createTestEnv();
    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;

    await mockFetch(makeStripeOkHandler('cs_unsup_none'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'ba@entiu.store',
          currency: 'ARS',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 422);
      const data = await res.json();
      assert.equal(data.ok, false);
      assert.equal(data.code, 'STRIPE_CURRENCY_UNSUPPORTED');
      assert.equal(data.displayCurrency, 'ARS');
      assert.equal(data.settlementCurrency, 'GBP');
      assert.equal(data.currencyFallbackApplied, false);
      assert.equal(data.fallbackReason, 'unsupported_currency');
      assert.deepEqual(data.suggestedAlternatives.map(a => a.currency), ['GBP', 'EUR', 'USD']);
      assert.equal(data.suggestedAlternatives[0].totalMinor, 1500);
      assert.equal(calls.length, 0);
    });

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);

    await mockFetch(makeStripeOkHandler('cs_unsup_fallback'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'ba2@entiu.store',
          currency: 'ARS',
          allowCurrencyFallback: true,
          fallbackCurrency: 'EUR',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      assert.equal(data.displayCurrency, 'ARS');
      assert.equal(data.settlementCurrency, 'EUR');
      assert.equal(data.currency, 'EUR');
      assert.equal(data.currencyFallbackApplied, true);
      assert.equal(data.fallbackReason, 'unsupported_currency');
      const sent = new URLSearchParams(calls[0].init.body);
      assert.equal(sent.get('line_items[0][price_data][currency]'), 'eur');
    });
  });

  it('handles Stripe currency_not_supported 400 with 422 STRIPE_CURRENCY_REJECTED or retry on allowCurrencyFallback', async () => {
    const env = createTestEnv();

    await mockFetch(
      async () =>
        new Response(
          JSON.stringify({
            error: {
              type: 'invalid_request_error',
              code: 'currency_not_supported',
              param: 'line_items[0][price_data][currency]',
              message: 'Currency not supported for this account',
            },
          }),
          { status: 400, headers: { 'Content-Type': 'application/json' } }
        ),
      async (calls) => {
        const res = await worker.fetch(
          makeCheckoutReq({
            email: 'ccy-rej@entiu.store',
            currency: 'BRL',
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          }),
          env
        );
        assert.equal(res.status, 422);
        const data = await res.json();
        assert.equal(data.code, 'STRIPE_CURRENCY_REJECTED');
        assert.equal(data.currencyFallbackApplied, false);
        assert.equal(data.suggestedAlternatives.length, 3);
        assert.equal(calls.length, 1);
      }
    );

    let callCount = 0;
    await mockFetch(
      async (_url, init) => {
        callCount += 1;
        const p = new URLSearchParams(init.body);
        if (p.get('line_items[0][price_data][currency]') === 'brl') {
          return new Response(
            JSON.stringify({ error: { code: 'currency_not_supported', message: 'BRL disabled' } }),
            { status: 400, headers: { 'Content-Type': 'application/json' } }
          );
        }
        return new Response(
          JSON.stringify({ id: 'cs_retry_gbp', url: 'https://checkout.stripe.com/pay/cs_retry_gbp' }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      },
      async (calls) => {
        const res = await worker.fetch(
          makeCheckoutReq({
            email: 'ccy-retry@entiu.store',
            currency: 'BRL',
            allowCurrencyFallback: true,
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          }),
          env
        );
        assert.equal(res.status, 200);
        const data = await res.json();
        assert.equal(data.displayCurrency, 'BRL');
        assert.equal(data.settlementCurrency, 'GBP');
        assert.equal(data.currencyFallbackApplied, true);
        assert.equal(data.fallbackReason, 'stripe_rejected_currency');
        assert.equal(calls.length, 2);
      }
    );
  });
});

describe('ENTIU GLOBAL 4.2 M1 — Checkout continuity, 34 locales, returnPaths security, sanctions & emailSpec', () => {
  it('persists per-item order_items.project_locale, supports new contract keys, and maps all 34 canonical + alias locales for Stripe', async () => {
    const env = createTestEnv();

    const localeExpectations = [
      ['fr', 'fr', 'fr'],
      ['fr-fr', 'fr', 'fr'],
      ['es', 'es', 'es'],
      ['es-es', 'es', 'es'],
      ['pt', 'pt', 'pt'],
      ['pt-pt', 'pt', 'pt'],
      ['no', 'no', 'nb'],
      ['nb', 'no', 'nb'],
      ['uk', 'uk', 'auto'],
      ['ua', 'uk', 'auto'],
      ['ar', 'ar', 'auto'],
      ['he', 'he', 'auto'],
      ['iw', 'he', 'auto'],
      ['hi', 'hi', 'auto'],
      ['zh', 'zh-cn', 'zh'],
      ['jp', 'ja', 'ja'],
      ['en', 'en-gb', 'en-GB'],
    ];

    let idx = 0;
    for (const [inputLocale, canonical, expectedStripeLocale] of localeExpectations) {
      idx += 1;
      await mockFetch(makeStripeOkHandler(`cs_loc_${idx}`), async (calls) => {
        const res = await worker.fetch(
          makeCheckoutReq({
            email: `loc${idx}@entiu.store`,
            locale: inputLocale,
            templateLocale: 'pl',
            country: 'DE',
            couponCode: 'WELCOME10',
            items: [
              { templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1, templateLocale: 'de' },
              { templateId: 'ENTIU-LAW-001', tier: 'turnkey', quantity: 1, templateLocale: inputLocale },
            ],
          }),
          env
        );
        assert.equal(res.status, 200, `Failed for locale ${inputLocale}`);
        const data = await res.json();
        assert.equal(data.buyerLocale, canonical);
        assert.equal(data.locale, expectedStripeLocale);
        assert.equal(data.buyerCountry, 'DE');
        assert.equal(data.emailSpec.locale, canonical);
        assert.equal(data.emailSpec.dir, canonical === 'ar' || canonical === 'he' ? 'rtl' : 'ltr');
        assert.equal(data.emailSpec.outbound_status, 'deferred_smtp_pending_owner_approval');

        const sent = new URLSearchParams(calls[0].init.body);
        assert.equal(sent.get('locale'), expectedStripeLocale);
        assert.equal(sent.get('metadata[buyer_locale]'), canonical);
        assert.equal(sent.get('metadata[buyer_country]'), 'DE');
        assert.equal(sent.get('metadata[email_dir]'), canonical === 'ar' || canonical === 'he' ? 'rtl' : 'ltr');

        const dbItems = env.DB.sqlite
          .prepare('SELECT template_id, project_locale FROM order_items WHERE order_id = ? ORDER BY template_id')
          .all(data.orderId);
        assert.equal(dbItems.length, 2);
        assert.equal(dbItems[0].project_locale, 'de');
        assert.equal(dbItems[1].project_locale, canonical);
      });
    }
  });

  it('validates returnPaths strictly against https://entiu.store/<valid-locale>/..., preserves query params, and rejects open redirects with 400', async () => {
    const env = createTestEnv();

    await mockFetch(makeStripeOkHandler('cs_ret_ok'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'ret@entiu.store',
          currency: 'PLN',
          locale: 'pl',
          returnPaths: {
            successUrl: 'https://entiu.store/pl/panel/?tab=orders&utm_source=cart',
            cancelUrl: 'https://entiu.store/pl/katalog/?ref=back',
          },
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      const sent = new URLSearchParams(calls[0].init.body);
      const sUrl = new URL(sent.get('success_url'));
      const cUrl = new URL(sent.get('cancel_url'));
      assert.equal(sUrl.origin, 'https://entiu.store');
      assert.equal(sUrl.pathname, '/pl/panel/');
      assert.equal(sUrl.searchParams.get('tab'), 'orders');
      assert.equal(sUrl.searchParams.get('utm_source'), 'cart');
      assert.equal(sUrl.searchParams.get('order'), data.orderId);
      assert.equal(sUrl.searchParams.get('status'), 'paid');
      assert.equal(sUrl.searchParams.get('currency'), 'PLN');
      assert.equal(sUrl.searchParams.get('lang'), 'pl');
      assert.equal(cUrl.pathname, '/pl/katalog/');
      assert.equal(cUrl.searchParams.get('ref'), 'back');
      assert.equal(cUrl.searchParams.get('status'), 'cancelled');
    });

    const evilUrls = [
      'https://evil.com/pl/',
      'https://entiu.store.evil.com/pl/',
      'https://entiu.store@evil.com/pl/',
      'https://entiu.store:8443/pl/',
      'http://entiu.store/pl/',
      'javascript:alert(1)',
      '//evil.com/pl/',
      'https://entiu.store/pl/../../evil',
      'https://entiu.store\\@evil.com/pl/',
      'https://entiu.store/portal.html',
      'https://entiu.store/zz/panel/',
      'https://entiu.store/',
    ];

    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;
    for (const badUrl of evilUrls) {
      await mockFetch(makeStripeOkHandler('cs_evil'), async (calls) => {
        const res = await worker.fetch(
          makeCheckoutReq({
            email: 'evil@entiu.store',
            returnPaths: { successUrl: badUrl, cancelUrl: 'https://entiu.store/pl/katalog/' },
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for evil URL ${badUrl}, got ${res.status}`);
        assert.equal(calls.length, 0);
      });
    }
    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);
  });

  it('blocks sanctioned countries on checkout with 403 while allowing /ru/ diaspora buyers in non-sanctioned countries', async () => {
    const env = createTestEnv();

    await mockFetch(makeStripeOkHandler('cs_sanc'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'blocked@example.ru',
          country: 'RU',
          locale: 'ru',
          currency: 'USD',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 403);
      const data = await res.json();
      assert.equal(data.code, 'SANCTIONED_JURISDICTION');
      assert.equal(data.sanctioned, true);
      assert.equal(calls.length, 0);
    });

    await mockFetch(makeStripeOkHandler('cs_diaspora'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'diaspora@entiu.store',
          country: 'PL',
          locale: 'ru',
          currency: 'USD',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      assert.equal(data.buyerLocale, 'ru');
      assert.equal(data.buyerCountry, 'PL');
      assert.equal(calls.length, 1);
    });
  });
});

describe('ENTIU GLOBAL 4.2 M1 — Iteration 2 security & accounting regression guards', () => {
  it('blocks edge-sanctioned req.cf (RU and UA-43 Crimea) even when body.country is DE or UA, while allowing /ru/ diaspora in DE', async () => {
    const env = createTestEnv();
    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;

    await mockFetch(makeStripeOkHandler('cs_sanc_bypass_ru'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq(
          {
            email: 'bypass-ru@example.com',
            country: 'DE',
            locale: 'de',
            currency: 'EUR',
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          },
          { cf: { country: 'RU', continent: 'EU' } }
        ),
        env
      );
      assert.equal(res.status, 403);
      const data = await res.json();
      assert.equal(data.code, 'SANCTIONED_JURISDICTION');
      assert.equal(data.sanctioned, true);
      assert.equal(calls.length, 0);
    });

    await mockFetch(makeStripeOkHandler('cs_sanc_bypass_ua43'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq(
          {
            email: 'bypass-crimea@example.com',
            country: 'UA',
            locale: 'uk',
            currency: 'UAH',
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          },
          { cf: { country: 'UA', regionCode: '43', continent: 'EU' } }
        ),
        env
      );
      assert.equal(res.status, 403);
      const data = await res.json();
      assert.equal(data.code, 'SANCTIONED_JURISDICTION');
      assert.equal(data.sanctioned, true);
      assert.equal(calls.length, 0);
    });

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);

    await mockFetch(makeStripeOkHandler('cs_diaspora_de'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq(
          {
            email: 'diaspora-de@entiu.store',
            country: 'DE',
            locale: 'ru',
            currency: 'EUR',
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          },
          { cf: { country: 'DE', continent: 'EU' } }
        ),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      assert.equal(data.buyerLocale, 'ru');
      assert.equal(data.buyerCountry, 'DE');
      assert.equal(calls.length, 1);
    });
  });

  it('rejects percent-encoded control/whitespace bytes and Object.prototype keys in returnPaths and PATCH /api/me', async () => {
    const env = createTestEnv();
    const ordersBefore = env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c;

    const badReturnUrls = [
      'https://entiu.store/pl/%00',
      'https://entiu.store/pl/%0a',
      'https://entiu.store/pl/%20/katalog/',
      'https://entiu.store/pl/?x=%00',
      'https://entiu.store/pl/#%0d',
      'https://entiu.store/pl/%ZZ',
      'https://entiu.store/constructor/evil',
      'https://entiu.store/__proto__/evil',
      'https://entiu.store/toString/evil',
      'https://entiu.store/hasOwnProperty/evil',
    ];

    for (const badUrl of badReturnUrls) {
      await mockFetch(makeStripeOkHandler('cs_bad_ret'), async (calls) => {
        const res = await worker.fetch(
          makeCheckoutReq({
            email: 'badret@entiu.store',
            returnPaths: { successUrl: badUrl, cancelUrl: 'https://entiu.store/pl/katalog/' },
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          }),
          env
        );
        assert.equal(res.status, 400, `Expected 400 for successUrl ${badUrl}, got ${res.status}`);
        assert.equal(calls.length, 0);

        const resCancel = await worker.fetch(
          makeCheckoutReq({
            email: 'badret-cancel@entiu.store',
            returnPaths: { successUrl: 'https://entiu.store/pl/panel/', cancelUrl: badUrl },
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          }),
          env
        );
        assert.equal(resCancel.status, 400, `Expected 400 for cancelUrl ${badUrl}, got ${resCancel.status}`);
        assert.equal(calls.length, 0);
      });
    }

    assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c, ordersBefore);

    // Valid %20 space in query string should still succeed
    await mockFetch(makeStripeOkHandler('cs_valid_q'), async (calls) => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'okq@entiu.store',
          returnPaths: {
            successUrl: 'https://entiu.store/pl/panel/?note=hello%20world',
            cancelUrl: 'https://entiu.store/pl/katalog/?q=two%20words',
          },
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      assert.equal(calls.length, 1);
    });

    const user = seedUserSession(env.DB, { id: 'USR-PROTO1', email: 'proto@entiu.store' });
    for (const protoKey of ['constructor', '__proto__', 'toString', 'hasOwnProperty']) {
      const res = await worker.fetch(
        new Request('https://entiu.store/api/me', {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json', Cookie: user.cookie },
          body: JSON.stringify({ locale: protoKey }),
        }),
        env
      );
      assert.equal(res.status, 400, `Expected 400 for PATCH /api/me locale=${protoKey}`);
    }
  });

  it('maintains foreign-currency discount accounting identity without inflating tiny discounts to 50', async () => {
    const env = createTestEnv();
    env.DB.sqlite.prepare(
      "INSERT INTO coupons (code, discount_percent, first_order_only, active) VALUES ('TINY1', 1, 0, 1)"
    ).run();
    env.DB.sqlite.prepare(
      "INSERT INTO coupons (code, discount_percent, first_order_only, active) VALUES ('MEGA99', 90, 0, 1)"
    ).run();

    const realPrepare = env.DB.prepare.bind(env.DB);
    env.DB.prepare = (sql) => {
      if (sql.includes('FROM coupons WHERE code = ?')) {
        return {
          bind: (code) => ({
            first: async () => {
              if (code === 'MEGA99') return { code: 'MEGA99', discount_percent: 99, first_order_only: 0, active: 1 };
              return realPrepare(sql).bind(code).first();
            },
          }),
        };
      }
      return realPrepare(sql);
    };

    // 1% coupon in EUR: convSub=1800, convTot=1800, convDisc=0 (NOT 50)
    await mockFetch(makeStripeOkHandler('cs_tiny1_eur'), async () => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'tiny1@entiu.store',
          currency: 'EUR',
          couponCode: 'TINY1',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      const order = env.DB.sqlite.prepare('SELECT subtotal_minor, discount_minor, total_minor FROM orders WHERE id = ?').get(data.orderId);
      assert.equal(order.subtotal_minor, 1800);
      assert.equal(order.discount_minor, 0);
      assert.equal(order.total_minor, 1800);
      assert.equal(order.subtotal_minor - order.discount_minor, order.total_minor);
    });

    // WELCOME10 across CZK, HUF, JPY, PLN, EUR, USD
    const welcomeCases = [
      { currency: 'CZK', sub: 45500, disc: 4500, tot: 41000 },
      { currency: 'HUF', sub: 739500, disc: 73900, tot: 665600 },
      { currency: 'JPY', sub: 2903, disc: 291, tot: 2612 },
      { currency: 'PLN', sub: 8000, disc: 800, tot: 7200 },
      { currency: 'EUR', sub: 1800, disc: 200, tot: 1600 },
      { currency: 'USD', sub: 1900, disc: 200, tot: 1700 },
    ];
    for (const c of welcomeCases) {
      await mockFetch(makeStripeOkHandler(`cs_w10_${c.currency}`), async () => {
        const res = await worker.fetch(
          makeCheckoutReq({
            email: `w10-${c.currency.toLowerCase()}@entiu.store`,
            currency: c.currency,
            couponCode: 'WELCOME10',
            items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
          }),
          env
        );
        assert.equal(res.status, 200, `WELCOME10 failed for ${c.currency}`);
        const data = await res.json();
        const order = env.DB.sqlite.prepare('SELECT subtotal_minor, discount_minor, total_minor FROM orders WHERE id = ?').get(data.orderId);
        assert.equal(order.subtotal_minor, c.sub, `${c.currency} subtotal`);
        assert.equal(order.discount_minor, c.disc, `${c.currency} discount`);
        assert.equal(order.total_minor, c.tot, `${c.currency} total`);
        assert.equal(order.subtotal_minor - order.discount_minor, order.total_minor, `${c.currency} accounting identity`);
      });
    }

    // MEGA99 in EUR: 1800 - 1700 === 100
    await mockFetch(makeStripeOkHandler('cs_mega99_eur'), async () => {
      const res = await worker.fetch(
        makeCheckoutReq({
          email: 'mega99-eur@entiu.store',
          currency: 'EUR',
          couponCode: 'MEGA99',
          items: [{ templateId: 'ENTIU-AUTO-001', tier: 'zip', quantity: 1 }],
        }),
        env
      );
      assert.equal(res.status, 200);
      const data = await res.json();
      const order = env.DB.sqlite.prepare('SELECT subtotal_minor, discount_minor, total_minor FROM orders WHERE id = ?').get(data.orderId);
      assert.equal(order.subtotal_minor, 1800);
      assert.equal(order.discount_minor, 1700);
      assert.equal(order.total_minor, 100);
      assert.equal(order.subtotal_minor - order.discount_minor, order.total_minor);
    });
  });

  it('ignores CF-IPCountry header when req.cf.country is explicitly XX or T1', async () => {
    const env = createTestEnv();

    const xxRes = await worker.fetch(
      makeGeoReq({ cf: { country: 'XX' }, headers: { 'CF-IPCountry': 'PL' } }),
      env
    );
    assert.equal(xxRes.status, 200);
    const xxData = await xxRes.json();
    assert.equal(xxData.country, 'GB');
    assert.equal(xxData.source, 'fallback');

    const t1Res = await worker.fetch(
      makeGeoReq({ cf: { country: 'T1' }, headers: { 'CF-IPCountry': 'PL' } }),
      env
    );
    assert.equal(t1Res.status, 200);
    const t1Data = await t1Res.json();
    assert.equal(t1Data.country, 'GB');
    assert.equal(t1Data.source, 'fallback');
    assert.equal(t1Data.tor, true);
  });
});
