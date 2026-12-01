import { test } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import { createTestEnv, mockFetch } from './helpers/test-env.js';
const request = locale => new Request('https://entiu.store/api/checkout', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:'buyer@example.com',items:[{code:'ENTIU-AUTO-001',plan:'zip',qty:1,template_locale:locale}]})});
test('checkout cannot charge for a missing localized archive or absent R2', async () => {
  for (const env of [createTestEnv({ZIPS_BUCKET:null}),createTestEnv()]) {
    await mockFetch(async()=>{throw new Error('Stripe must not be called')},async calls=>{
      const response=await worker.fetch(request('de'),env);
      assert.equal(response.status,503);
      assert.equal(calls.length,0);
      assert.equal(env.DB.sqlite.prepare('SELECT COUNT(*) AS c FROM orders').get().c,0);
    });
  }
});
test('selected project locale is persisted before returning checkout URL', async () => {
  const env=createTestEnv();
  await mockFetch(async()=>new Response(JSON.stringify({id:'cs_locale',url:'https://checkout.stripe.com/pay/cs_locale'}),{status:200}),async()=>{
    const response=await worker.fetch(request('ja'),env);
    assert.equal(response.status,200);
    assert.equal(env.DB.sqlite.prepare('SELECT project_locale FROM order_items').get().project_locale,'ja');
  });
});
