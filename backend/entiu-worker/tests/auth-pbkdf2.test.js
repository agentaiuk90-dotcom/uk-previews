import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { createHash, pbkdf2Sync } from 'node:crypto';
import worker from '../src/index.js';
import { createTestEnv } from './helpers/test-env.js';

function postJson(path, body, headers = {}) {
  return new Request(`https://entiu.store${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  });
}

describe('PBKDF2-SHA256 authentication, sessions, and /api/me', () => {
  it('registers user with 100k-iteration PBKDF2-SHA256 hash, 16-byte hex salt, and secure session cookie', async () => {
    const env = createTestEnv();
    const password = 'CorrectHorseBattery99!';
    const res = await worker.fetch(
      postJson('/api/auth/register', {
        email: '  Alice.Smith@Example.COM ',
        password,
        full_name: 'Alice Smith',
      }),
      env
    );

    assert.equal(res.status, 201);
    const body = await res.json();
    assert.equal(body.ok, true);
    assert.equal(body.promo, 'WELCOME10');
    assert.equal(body.user.email, 'alice.smith@example.com');
    assert.equal(body.user.full_name, 'Alice Smith');
    assert.equal(body.user.role, 'customer');
    assert.match(body.user.id, /^USR-[a-f0-9]{16}$/);

    const setCookie = res.headers.get('Set-Cookie');
    assert.ok(setCookie, 'Expected Set-Cookie header');
    const sidMatch = setCookie.match(/^entiu_sid=([a-f0-9]{64});/);
    assert.ok(sidMatch, `Unexpected Set-Cookie format: ${setCookie}`);
    assert.ok(setCookie.includes('HttpOnly'));
    assert.ok(setCookie.includes('Secure'));
    assert.ok(setCookie.includes('SameSite=Lax'));
    assert.ok(setCookie.includes('Path=/'));
    assert.ok(setCookie.includes('Max-Age=1209600'));

    const dbUser = env.DB.sqlite.prepare('SELECT * FROM users WHERE id = ?').get(body.user.id);
    assert.match(dbUser.password_salt, /^[a-f0-9]{32}$/);
    assert.match(dbUser.password_hash, /^[a-f0-9]{64}$/);

    // Verify exact compatibility with Node crypto.pbkdf2Sync(password, salt, 100000, 32, 'sha256')
    const expectedHash = pbkdf2Sync(password, dbUser.password_salt, 100000, 32, 'sha256').toString('hex');
    assert.equal(dbUser.password_hash, expectedHash);

    const expectedTokenHash = createHash('sha256').update(sidMatch[1]).digest('hex');
    const dbSession = env.DB.sqlite.prepare('SELECT * FROM sessions WHERE token_hash = ?').get(expectedTokenHash);
    assert.ok(dbSession);
    assert.equal(dbSession.user_id, body.user.id);
  });

  it('produces unique salts and hashes when two users register with the same password', async () => {
    const env = createTestEnv();
    const sharedPassword = 'IdenticalPassword123!';

    const r1 = await worker.fetch(postJson('/api/auth/register', { email: 'one@entiu.store', password: sharedPassword }), env);
    const r2 = await worker.fetch(postJson('/api/auth/register', { email: 'two@entiu.store', password: sharedPassword }), env);
    assert.equal(r1.status, 201);
    assert.equal(r2.status, 201);

    const u1 = env.DB.sqlite.prepare('SELECT password_salt, password_hash FROM users WHERE email = ?').get('one@entiu.store');
    const u2 = env.DB.sqlite.prepare('SELECT password_salt, password_hash FROM users WHERE email = ?').get('two@entiu.store');
    assert.notEqual(u1.password_salt, u2.password_salt);
    assert.notEqual(u1.password_hash, u2.password_hash);
  });

  it('validates registration input (400) and prevents duplicate email registration (409)', async () => {
    const env = createTestEnv();

    const badEmail = await worker.fetch(postJson('/api/auth/register', { email: 'not-an-email', password: 'password123' }), env);
    assert.equal(badEmail.status, 400);

    const shortPw = await worker.fetch(postJson('/api/auth/register', { email: 'valid@entiu.store', password: '1234567' }), env);
    assert.equal(shortPw.status, 400);

    const ok = await worker.fetch(postJson('/api/auth/register', { email: 'dup@entiu.store', password: 'password123' }), env);
    assert.equal(ok.status, 201);

    const dup = await worker.fetch(postJson('/api/auth/register', { email: ' DUP@entiu.store ', password: 'password123' }), env);
    assert.equal(dup.status, 409);
  });

  it('logs in with valid credentials (200 + cookie) and rejects wrong password or unknown email (401)', async () => {
    const env = createTestEnv();
    const password = 'LoginSecretPass88';
    await worker.fetch(postJson('/api/auth/register', { email: 'login@entiu.store', password, full_name: 'Login User' }), env);

    const okLogin = await worker.fetch(
      postJson('/api/auth/login', { email: ' LOGIN@entiu.store ', password }),
      env
    );
    assert.equal(okLogin.status, 200);
    const loginBody = await okLogin.json();
    assert.equal(loginBody.ok, true);
    assert.equal(loginBody.user.email, 'login@entiu.store');
    assert.equal(loginBody.user.role, 'customer');

    const cookie = okLogin.headers.get('Set-Cookie');
    assert.match(cookie, /^entiu_sid=[a-f0-9]{64};/);
    assert.ok(cookie.includes('HttpOnly'));
    assert.ok(cookie.includes('Secure'));
    assert.ok(cookie.includes('SameSite=Lax'));

    const wrongPw = await worker.fetch(
      postJson('/api/auth/login', { email: 'login@entiu.store', password: 'WrongPassword99' }),
      env
    );
    assert.equal(wrongPw.status, 401);

    const unknownUser = await worker.fetch(
      postJson('/api/auth/login', { email: 'ghost@entiu.store', password }),
      env
    );
    assert.equal(unknownUser.status, 401);
  });

  it('/api/me returns profile without password hash/salt when authenticated, and 401 when unauthenticated or expired', async () => {
    const env = createTestEnv();
    const reg = await worker.fetch(
      postJson('/api/auth/register', { email: 'me@entiu.store', password: 'MySecretPassword9', full_name: 'Me Tester' }),
      env
    );
    const sid = reg.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{64})/)[1];

    const meRes = await worker.fetch(
      new Request('https://entiu.store/api/me', {
        headers: { Cookie: `entiu_sid=${sid}` },
      }),
      env
    );
    assert.equal(meRes.status, 200);
    const meJson = await meRes.json();
    assert.equal(meJson.user.email, 'me@entiu.store');
    assert.equal('password_hash' in meJson.user, false);
    assert.equal('password_salt' in meJson.user, false);
    assert.ok(Array.isArray(meJson.orders));
    assert.ok(Array.isArray(meJson.tickets));
    assert.ok(Array.isArray(meJson.domains));

    const noCookieRes = await worker.fetch(new Request('https://entiu.store/api/me'), env);
    assert.equal(noCookieRes.status, 401);

    const badFormatRes = await worker.fetch(
      new Request('https://entiu.store/api/me', { headers: { Cookie: 'entiu_sid=not_64_hex' } }),
      env
    );
    assert.equal(badFormatRes.status, 401);

    const tokenHash = createHash('sha256').update(sid).digest('hex');
    env.DB.sqlite.prepare("UPDATE sessions SET expires_at = datetime('now', '-1 minute') WHERE token_hash = ?").run(tokenHash);
    const expiredRes = await worker.fetch(
      new Request('https://entiu.store/api/me', { headers: { Cookie: `entiu_sid=${sid}` } }),
      env
    );
    assert.equal(expiredRes.status, 401);
  });
});
