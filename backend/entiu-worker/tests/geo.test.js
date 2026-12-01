import {test} from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/index.js';
import {createTestEnv} from './helpers/test-env.js';
test('geo returns only coarse Cloudflare country and no IP',async()=>{const req=new Request('https://entiu.store/api/geo');Object.defineProperty(req,'cf',{value:{country:'PL',city:'Warsaw'}});const r=await worker.fetch(req,createTestEnv());assert.equal(r.status,200);assert.deepEqual(await r.json(),{country:'PL'});});
test('geo does not trust spoofed headers or unknown location',async()=>{const req=new Request('https://entiu.store/api/geo',{headers:{'CF-IPCountry':'PL'}});const r=await worker.fetch(req,createTestEnv());assert.deepEqual(await r.json(),{country:null});});
