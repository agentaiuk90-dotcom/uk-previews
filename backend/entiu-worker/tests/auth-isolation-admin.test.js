import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import worker from '../src/index.js';
import { createTestEnv, seedUserSession } from './helpers/test-env.js';

function reqJson(method, path, body, headers = {}) {
  const init = {
    method,
    headers: { 'Content-Type': 'application/json', ...headers },
  };
  if (body !== undefined) init.body = JSON.stringify(body);
  return new Request(`https://entiu.store${path}`, init);
}

describe('ENTIU 4.2 Auth Isolation, Session Lifecycle, Password Reset, Profile PATCH, GDPR & Admin Translations', () => {
  it('enforces strict two-account isolation: User A cannot read User B orders, tickets, domains, sessions, or GDPR export', async () => {
    const env = createTestEnv();

    const regA = await worker.fetch(
      reqJson('POST', '/api/auth/register', { email: 'alice@entiu.store', password: 'AlicePassword99!', full_name: 'Alice A' }),
      env
    );
    const regB = await worker.fetch(
      reqJson('POST', '/api/auth/register', { email: 'bob@entiu.store', password: 'BobPassword99!', full_name: 'Bob B' }),
      env
    );
    assert.equal(regA.status, 201);
    assert.equal(regB.status, 201);

    const userA = (await regA.json()).user;
    const userB = (await regB.json()).user;
    const sidA = regA.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{64})/)[1];
    const sidB = regB.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{64})/)[1];
    const cookieA = `entiu_sid=${sidA}`;
    const cookieB = `entiu_sid=${sidB}`;

    // Seed private records belonging strictly to User B
    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, user_id, customer_email, subtotal_minor, discount_minor, total_minor, payment_status)
       VALUES ('ENT-20261128-BOB01', ?, 'bob@entiu.store', 6000, 0, 6000, 'payment_confirmed')`
    ).run(userB.id);
    env.DB.sqlite.prepare(
      `INSERT INTO tickets (id, user_id, customer_email, category, subject, description)
       VALUES ('TKT-BOB01', ?, 'bob@entiu.store', 'billing', 'Bob Secret Ticket', 'Private billing note')`
    ).run(userB.id);
    env.DB.sqlite.prepare(
      `INSERT INTO domains (id, user_id, domain_name, tld, status)
       VALUES ('DOM-BOB01', ?, 'bob-private.co.uk', 'co.uk', 'active')`
    ).run(userB.id);

    // Seed one order for User A
    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, user_id, customer_email, subtotal_minor, discount_minor, total_minor, payment_status)
       VALUES ('ENT-20261128-ALC01', ?, 'alice@entiu.store', 1500, 0, 1500, 'payment_confirmed')`
    ).run(userA.id);

    // User A /api/me must NOT contain any of User B's data
    const meA = await (await worker.fetch(new Request('https://entiu.store/api/me', { headers: { Cookie: cookieA } }), env)).json();
    assert.equal(meA.user.id, userA.id);
    assert.deepEqual(meA.orders.map(o => o.id), ['ENT-20261128-ALC01']);
    assert.equal(meA.tickets.length, 0);
    assert.equal(meA.domains.length, 0);

    // User A /api/gdpr/export must NOT leak User B's orders, tickets, or domains
    const gdprA = await (await worker.fetch(new Request('https://entiu.store/api/gdpr/export', { headers: { Cookie: cookieA } }), env)).json();
    assert.equal(gdprA.profile.email, 'alice@entiu.store');
    assert.deepEqual(gdprA.orders.map(o => o.id), ['ENT-20261128-ALC01']);
    assert.equal(gdprA.tickets.length, 0);
    assert.equal(gdprA.domains.length, 0);

    // User A /api/auth/sessions must only list User A's session, and CANNOT revoke User B's session
    const sessBHash = createHash('sha256').update(sidB).digest('hex');
    const sessBPrefix = sessBHash.slice(0, 12);

    const listA = await (await worker.fetch(new Request('https://entiu.store/api/auth/sessions', { headers: { Cookie: cookieA } }), env)).json();
    assert.equal(listA.sessions.length, 1);
    assert.notEqual(listA.sessions[0].prefix, sessBPrefix);
    assert.equal(listA.sessions[0].is_current, true);

    const crossRevoke = await worker.fetch(
      new Request(`https://entiu.store/api/auth/sessions/${sessBPrefix}`, { method: 'DELETE', headers: { Cookie: cookieA } }),
      env
    );
    assert.equal(crossRevoke.status, 404);

    // Confirm User B's session is still completely valid
    const meB = await worker.fetch(new Request('https://entiu.store/api/me', { headers: { Cookie: cookieB } }), env);
    assert.equal(meB.status, 200);
  });

  it('POST /api/auth/logout deletes session from D1, clears cookie, and subsequent /api/me returns 401 immediately', async () => {
    const env = createTestEnv();
    const reg = await worker.fetch(
      reqJson('POST', '/api/auth/register', { email: 'logout@entiu.store', password: 'LogoutPass123!' }),
      env
    );
    const sid = reg.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{64})/)[1];
    const cookie = `entiu_sid=${sid}`;

    const before = await worker.fetch(new Request('https://entiu.store/api/me', { headers: { Cookie: cookie } }), env);
    assert.equal(before.status, 200);

    const logoutRes = await worker.fetch(
      new Request('https://entiu.store/api/auth/logout', { method: 'POST', headers: { Cookie: cookie } }),
      env
    );
    assert.equal(logoutRes.status, 200);
    const clearedCookie = logoutRes.headers.get('Set-Cookie') || '';
    assert.ok(clearedCookie.includes('entiu_sid=;'));
    assert.ok(clearedCookie.includes('Max-Age=0'));

    const after = await worker.fetch(new Request('https://entiu.store/api/me', { headers: { Cookie: cookie } }), env);
    assert.equal(after.status, 401);
  });

  it('password reset token lifecycle: re-hashes password, invalidates prior sessions, rejects old password, accepts new password, and blocks token reuse', async () => {
    const env = createTestEnv({ ALLOW_TEST_TOKENS: '1' });
    const reg = await worker.fetch(
      reqJson('POST', '/api/auth/register', { email: 'reset@entiu.store', password: 'OldPassword123!' }),
      env
    );
    const oldSid = reg.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{64})/)[1];
    const oldCookie = `entiu_sid=${oldSid}`;

    // Request password reset
    const reqReset = await worker.fetch(
      reqJson('POST', '/api/auth/request-reset', { email: 'reset@entiu.store' }),
      env
    );
    assert.equal(reqReset.status, 200);
    const resetData = await reqReset.json();
    assert.equal(resetData.ok, true);
    assert.match(resetData.reset_token, /^[a-f0-9]{64}$/);

    // Complete password reset
    const doReset = await worker.fetch(
      reqJson('POST', '/api/auth/reset-password', { token: resetData.reset_token, new_password: 'BrandNewPassword99!' }),
      env
    );
    assert.equal(doReset.status, 200);

    // Old session MUST be invalidated immediately
    const oldSessRes = await worker.fetch(new Request('https://entiu.store/api/me', { headers: { Cookie: oldCookie } }), env);
    assert.equal(oldSessRes.status, 401);

    // Old password MUST be rejected
    const oldPwLogin = await worker.fetch(
      reqJson('POST', '/api/auth/login', { email: 'reset@entiu.store', password: 'OldPassword123!' }),
      env
    );
    assert.equal(oldPwLogin.status, 401);

    // New password MUST succeed
    const newPwLogin = await worker.fetch(
      reqJson('POST', '/api/auth/login', { email: 'reset@entiu.store', password: 'BrandNewPassword99!' }),
      env
    );
    assert.equal(newPwLogin.status, 200);

    // Reusing the same reset token MUST fail with 400
    const reuseRes = await worker.fetch(
      reqJson('POST', '/api/auth/reset-password', { token: resetData.reset_token, new_password: 'AnotherPassword88!' }),
      env
    );
    assert.equal(reuseRes.status, 400);
  });

  it('POST /api/auth/verify-email marks email_verified = 1 and blocks token reuse', async () => {
    const env = createTestEnv({ ALLOW_TEST_TOKENS: '1' });
    const reg = await worker.fetch(
      reqJson('POST', '/api/auth/register', { email: 'verify@entiu.store', password: 'VerifyPass123!' }),
      env
    );
    const regJson = await reg.json();
    assert.equal(regJson.user.email_verified, 0);
    assert.match(regJson.verify_token, /^[a-f0-9]{64}$/);

    const verRes = await worker.fetch(reqJson('POST', '/api/auth/verify-email', { token: regJson.verify_token }), env);
    assert.equal(verRes.status, 200);
    const row = env.DB.sqlite.prepare('SELECT email_verified FROM users WHERE id = ?').get(regJson.user.id);
    assert.equal(row.email_verified, 1);

    const reuseRes = await worker.fetch(reqJson('POST', '/api/auth/verify-email', { token: regJson.verify_token }), env);
    assert.equal(reuseRes.status, 400);
  });

  it('PATCH /api/me updates locale/currency/profile safely and blocks role/privilege mass-assignment', async () => {
    const env = createTestEnv();
    const reg = await worker.fetch(
      reqJson('POST', '/api/auth/register', { email: 'profile@entiu.store', password: 'ProfilePass123!', full_name: 'Initial Name' }),
      env
    );
    const sid = reg.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{64})/)[1];
    const cookie = `entiu_sid=${sid}`;

    const patchRes = await worker.fetch(
      reqJson(
        'PATCH',
        '/api/me',
        {
          full_name: 'Updated Name',
          company_name: 'ENTIU Client Ltd',
          city: 'Warsaw',
          country_code: 'PL',
          locale: 'pl',
          currency: 'USD',
          // Mass-assignment escalation attempts — MUST be ignored!
          role: 'owner',
          email_verified: 1,
          mfa_enabled: 1,
          email: 'hijacked@entiu.store',
        },
        { Cookie: cookie }
      ),
      env
    );
    assert.equal(patchRes.status, 200);
    const patched = await patchRes.json();
    assert.equal(patched.user.full_name, 'Updated Name');
    assert.equal(patched.user.company_name, 'ENTIU Client Ltd');
    assert.equal(patched.user.city, 'Warsaw');
    assert.equal(patched.user.country_code, 'PL');
    assert.equal(patched.user.locale, 'pl');
    assert.equal(patched.user.currency, 'USD');
    // Escalation fields remain untouched
    assert.equal(patched.user.role, 'customer');
    assert.equal(patched.user.email_verified, 0);
    assert.equal(patched.user.mfa_enabled, 0);
    assert.equal(patched.user.email, 'profile@entiu.store');
  });

  it('POST /api/gdpr/delete-request records pending deletion request + audit log for authenticated user only', async () => {
    const env = createTestEnv();
    const unauth = await worker.fetch(reqJson('POST', '/api/gdpr/delete-request', { reason: 'Leaving' }), env);
    assert.equal(unauth.status, 401);

    const user = seedUserSession(env.DB, { role: 'customer' });
    const res = await worker.fetch(
      reqJson('POST', '/api/gdpr/delete-request', { reason: 'No longer needed' }, { Cookie: user.cookie }),
      env
    );
    assert.equal(res.status, 201);
    const data = await res.json();
    assert.equal(data.ok, true);
    assert.equal(data.status, 'pending');
    assert.match(data.request_id, /^GDPR-[A-F0-9]{12}$/);

    const dbReq = env.DB.sqlite.prepare('SELECT * FROM gdpr_requests WHERE id = ?').get(data.request_id);
    assert.equal(dbReq.user_id, user.userId);
    assert.equal(dbReq.request_type, 'account_deletion');

    const audit = env.DB.sqlite.prepare("SELECT * FROM audit_logs WHERE action = 'gdpr.delete_requested' AND target_id = ?").get(data.request_id);
    assert.ok(audit);
  });

  it('enforces RBAC + optional MFA on /api/admin/translations/:locale and /api/admin/{orders,users,tickets}', async () => {
    const env = createTestEnv();
    const customer = seedUserSession(env.DB, { role: 'customer' });
    const support = seedUserSession(env.DB, { role: 'support' });
    const contentMgr = seedUserSession(env.DB, { role: 'content_manager' });
    const admin = seedUserSession(env.DB, { role: 'admin' });

    // Customer -> 403 on translations PUT/GET and admin orders/users/tickets
    for (const req of [
      reqJson('PUT', '/api/admin/translations/pl', { key: 'hero_badge', value: 'Hacked' }, { Cookie: customer.cookie }),
      new Request('https://entiu.store/api/admin/translations/pl', { headers: { Cookie: customer.cookie } }),
      new Request('https://entiu.store/api/admin/orders', { headers: { Cookie: customer.cookie } }),
      new Request('https://entiu.store/api/admin/users', { headers: { Cookie: customer.cookie } }),
      new Request('https://entiu.store/api/admin/tickets', { headers: { Cookie: customer.cookie } }),
    ]) {
      const r = await worker.fetch(req, env);
      assert.equal(r.status, 403);
    }

    // Support -> 403 on translations (not in owner/super_admin/admin/content_manager), 200 on admin orders/tickets
    const supTrans = await worker.fetch(
      new Request('https://entiu.store/api/admin/translations/pl', { headers: { Cookie: support.cookie } }),
      env
    );
    assert.equal(supTrans.status, 403);
    const supOrders = await worker.fetch(
      new Request('https://entiu.store/api/admin/orders', { headers: { Cookie: support.cookie } }),
      env
    );
    assert.equal(supOrders.status, 200);

    // Content Manager -> 200 on translations PUT & GET
    const putRes = await worker.fetch(
      reqJson('PUT', '/api/admin/translations/pl', { key: 'nav_portal', value: 'Panel Klienta ENTIU' }, { Cookie: contentMgr.cookie }),
      env
    );
    assert.equal(putRes.status, 200);

    const getRes = await worker.fetch(
      new Request('https://entiu.store/api/admin/translations/pl', { headers: { Cookie: admin.cookie } }),
      env
    );
    assert.equal(getRes.status, 200);
    const getBody = await getRes.json();
    assert.equal(getBody.overrides.nav_portal, 'Panel Klienta ENTIU');

    // Admin with mfa_enabled = 1 rejects unverified client-supplied MFA headers
    env.DB.sqlite.prepare('UPDATE users SET mfa_enabled = 1 WHERE id = ?').run(admin.userId);
    const noMfa = await worker.fetch(
      reqJson('PUT', '/api/admin/translations/pl', { key: 'nav_portal', value: 'Should Fail' }, { Cookie: admin.cookie }),
      env
    );
    assert.equal(noMfa.status, 403);

    const withMfa = await worker.fetch(
      reqJson(
        'PUT',
        '/api/admin/translations/pl',
        { key: 'nav_portal', value: 'Panel Klienta MFA' },
        { Cookie: admin.cookie, 'X-MFA-Code': '123456' }
      ),
      env
    );
    assert.equal(withMfa.status, 403);
    const forged = await worker.fetch(new Request("https://entiu.store/api/admin/users", { headers: {Cookie: admin.cookie, "X-MFA-Verified":"1"} }),env);
    assert.equal(forged.status,403);
    // Use a non-enrolled administrator to independently test the data minimization guarantee.
    const nonEnrolled = seedUserSession(env.DB,{role:"admin"});

    // Admin /api/admin/users never exposes password_hash or password_salt
    const usersRes = await worker.fetch(
      new Request('https://entiu.store/api/admin/users', { headers: { Cookie: nonEnrolled.cookie } }),
      env
    );
    assert.equal(usersRes.status, 200);
    const usersJson = await usersRes.json();
    assert.ok(usersJson.users.length >= 4);
    for (const u of usersJson.users) {
      assert.equal('password_hash' in u, false);
      assert.equal('password_salt' in u, false);
    }
  });
});
