import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, seedUserSession } from './helpers/test-env.js';

const ALL_11_ROLES = [
  'customer',
  'support',
  'designer',
  'content_manager',
  'seo_manager',
  'finance',
  'developer',
  'quality_reviewer',
  'admin',
  'super_admin',
  'owner',
];

const ADMIN_ROLES = ['owner', 'super_admin', 'admin', 'support', 'finance'];
const NON_ADMIN_ROLES = ['customer', 'designer', 'content_manager', 'seo_manager', 'developer', 'quality_reviewer'];

describe('11-role RBAC enforcement and schema.sql role CHECK constraint', () => {
  it('enforces schema.sql CHECK constraint: accepts all 11 valid roles and rejects unauthorized role strings', () => {
    const env = createTestEnv();

    for (const role of ALL_11_ROLES) {
      const seeded = seedUserSession(env.DB, { role });
      const row = env.DB.sqlite.prepare('SELECT role FROM users WHERE id = ?').get(seeded.userId);
      assert.equal(row.role, role);
    }

    for (const invalidRole of ['hacker', 'root', 'ADMIN', '']) {
      assert.throws(
        () => {
          env.DB.sqlite
            .prepare('INSERT INTO users (id, email, password_hash, password_salt, role) VALUES (?, ?, ?, ?, ?)')
            .run(`USR-BAD-${invalidRole}`, `bad-${invalidRole}@entiu.store`, 'a'.repeat(64), 'b'.repeat(32), invalidRole);
        },
        /CHECK constraint failed/
      );
    }
  });

  it('grants HTTP 200 on GET /api/admin/overview to all 5 ADMIN_ROLES', async () => {
    const env = createTestEnv();
    env.DB.sqlite.prepare(
      `INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, payment_status)
       VALUES ('ENT-20261127-PAID1', 'c@entiu.store', 1500, 0, 1500, 'payment_confirmed')`
    ).run();

    for (const role of ADMIN_ROLES) {
      const { cookie } = seedUserSession(env.DB, { role });
      const res = await worker.fetch(
        new Request('https://entiu.store/api/admin/overview', {
          headers: { Cookie: cookie },
        }),
        env
      );
      assert.equal(res.status, 200, `Expected 200 for admin role ${role}, got ${res.status}`);
      const body = await res.json();
      assert.equal(body.stats.paid_orders, 1);
      assert.equal(body.stats.revenue_minor, 1500);
      assert.ok(Array.isArray(body.recentOrders));
      assert.ok(Array.isArray(body.auditLogs));
    }
  });

  it('returns HTTP 403 on GET /api/admin/overview for all 6 non-admin roles', async () => {
    const env = createTestEnv();

    for (const role of NON_ADMIN_ROLES) {
      const { cookie } = seedUserSession(env.DB, { role });
      const res = await worker.fetch(
        new Request('https://entiu.store/api/admin/overview', {
          headers: { Cookie: cookie },
        }),
        env
      );
      assert.equal(res.status, 403, `Expected 403 for non-admin role ${role}, got ${res.status}`);
      assert.deepEqual(await res.json(), { error: 'Forbidden — Admin role required.' });
    }
  });

  it('returns HTTP 403 on GET /api/admin/overview for unauthenticated and expired sessions', async () => {
    const env = createTestEnv();

    const unauth = await worker.fetch(new Request('https://entiu.store/api/admin/overview'), env);
    assert.equal(unauth.status, 403);

    const expiredOwner = seedUserSession(env.DB, { role: 'owner', expired: true });
    const expiredRes = await worker.fetch(
      new Request('https://entiu.store/api/admin/overview', {
        headers: { Cookie: expiredOwner.cookie },
      }),
      env
    );
    assert.equal(expiredRes.status, 403);
  });
});
