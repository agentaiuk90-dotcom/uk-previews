import fs from 'node:fs';
import { createHmac, createHash, randomBytes } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';

const SCHEMA_SQL = fs.readFileSync(new URL('../../schema.sql', import.meta.url), 'utf8');

/**
 * Creates an in-memory SQLite database initialized with backend/entiu-worker/schema.sql
 * wrapped in a Cloudflare D1-compatible async `.prepare(sql)` interface.
 * Supports both `.prepare(sql).bind(...params).first()/all()/run()` and direct
 * `.prepare(sql).first()/all()/run()` (used by /api/admin/overview).
 */
export function createD1FromSchema() {
  const sqlite = new DatabaseSync(':memory:');
  sqlite.exec(SCHEMA_SQL);

  const execWith = (stmt, params) => ({
    async first() {
      const row = stmt.get(...params);
      return row === undefined ? null : row;
    },
    async all() {
      return { results: stmt.all(...params), success: true, meta: {} };
    },
    async run() {
      const info = stmt.run(...params);
      return {
        success: true,
        meta: {
          changes: info.changes,
          last_row_id: info.lastInsertRowid,
        },
      };
    },
  });

  return {
    sqlite,
    async batch(statements) {
      sqlite.exec("BEGIN");
      try {
        const results = [];
        for (const statement of statements) results.push(await statement.run());
        sqlite.exec("COMMIT");
        return results;
      } catch (error) {
        sqlite.exec("ROLLBACK");
        throw error;
      }
    },
    prepare(sql) {
      const stmt = sqlite.prepare(sql);
      return {
        bind: (...params) => execWith(stmt, params),
        first: () => execWith(stmt, []).first(),
        all: () => execWith(stmt, []).all(),
        run: () => execWith(stmt, []).run(),
      };
    },
  };
}

/**
 * In-memory R2 bucket mock supporting `.put()` and `.get()`.
 */
export function createR2Mock(initialEntries = {}) {
  const store = new Map();
  for (const [key, value] of Object.entries(initialEntries)) {
    store.set(key, value instanceof Uint8Array ? value : new TextEncoder().encode(String(value)));
  }
  return {
    store,
    async put(key, body) {
      store.set(key, body);
    },
    async head(key) { return store.has(key) ? { key, size: store.get(key).length } : null; },
    async get(key) {
      if (!store.has(key)) return null;
      return { body: store.get(key) };
    },
  };
}

/**
 * Creates a full Worker `env` object with fresh SQLite D1, R2 bucket, and Stripe secrets.
 */
export function createTestEnv(overrides = {}) {
  const DB = overrides.DB || createD1FromSchema();
  const ZIPS_BUCKET = overrides.ZIPS_BUCKET || createR2Mock({
    'zips/ENTIU-AUTO-001.zip': new Uint8Array([0x50, 0x4b, 0x03, 0x04, 0x14, 0x00]),
    'zips/ENTIU-LAW-001.zip': new Uint8Array([0x50, 0x4b, 0x03, 0x04, 0x14, 0x00]),
    'zips/ENTIU-PLUMB-002.zip': new Uint8Array([0x50,0x4b,3,4]),
    'zips/pl/ENTIU-AGENCY-002.zip': new Uint8Array([0x50,0x4b,3,4]),
    'zips/ja/ENTIU-AUTO-001.zip': new Uint8Array([0x50,0x4b,3,4]),
  });
  return {
    DB,
    ZIPS_BUCKET,
    STRIPE_SECRET_KEY: 'sk_test_entiu_unit_key',
    STRIPE_WEBHOOK_SECRET: 'whsec_entiu_unit_secret',
    ALLOWED_ORIGIN: 'https://entiu.store',
    ...overrides,
  };
}

/**
 * Generates a valid Stripe `Stripe-Signature` header (`t=<ts>,v1=<hmac_sha256_hex>`).
 */
export function signStripe(rawBody, secret, ts = Math.floor(Date.now() / 1000)) {
  const sig = createHmac('sha256', secret)
    .update(`${ts}.${rawBody}`)
    .digest('hex');
  return `t=${ts},v1=${sig}`;
}

/**
 * Temporarily overrides `globalThis.fetch` for a single test callback and restores it safely.
 */
export async function mockFetch(handler, fn) {
  const originalFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    return handler(String(url), init, calls);
  };
  try {
    return await fn(calls);
  } finally {
    globalThis.fetch = originalFetch;
  }
}

/**
 * Inserts a user with an arbitrary role and active session directly into SQLite,
 * returning `{ userId, rawToken, cookie }`.
 */
export function seedUserSession(db, {
  id = `USR-${randomBytes(4).toString('hex')}`,
  email = `user-${randomBytes(4).toString('hex')}@entiu.store`,
  role = 'customer',
  expired = false,
} = {}) {
  const sqlite = db.sqlite || db;
  const salt = randomBytes(16).toString('hex');
  const hash = randomBytes(32).toString('hex');
  sqlite.prepare(
    'INSERT INTO users (id, email, password_hash, password_salt, full_name, role) VALUES (?, ?, ?, ?, ?, ?)'
  ).run(id, email, hash, salt, `Test ${role}`, role);

  const rawToken = randomBytes(32).toString('hex');
  const tokenHash = createHash('sha256').update(rawToken).digest('hex');
  const expiresExpr = expired ? "datetime('now', '-1 hour')" : "datetime('now', '+14 days')";
  sqlite.prepare(
    `INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ${expiresExpr})`
  ).run(tokenHash, id);

  return {
    userId: id,
    email,
    role,
    rawToken,
    tokenHash,
    cookie: `entiu_sid=${rawToken}`,
  };
}
