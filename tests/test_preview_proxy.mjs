import assert from 'node:assert/strict';
import test from 'node:test';

import worker from '../frontend/aether-web/public/_worker.js';

test('preview proxy strips service credentials while forwarding the Access assertion', async () => {
  const originalFetch = globalThis.fetch;
  let upstreamRequest;
  globalThis.fetch = async (target, options) => {
    upstreamRequest = { target, ...options };
    return new Response('{}', { status: 200 });
  };
  try {
    const request = new Request('https://preview.example.com/api/internal/job', {
      headers: {
        'CF-Access-Client-Id': 'example-client',
        'CF-Access-Client-Secret': 'example-secret',
        'Cf-Access-Jwt-Assertion': 'example-assertion',
        'X-Aether-Preview-Token': 'example-job-token',
      },
    });
    const response = await worker.fetch(request, { AETHER_API_ORIGIN: 'https://origin.example.com' });
    assert.equal(response.status, 200);
    assert.equal(upstreamRequest.headers.has('CF-Access-Client-Id'), false);
    assert.equal(upstreamRequest.headers.has('CF-Access-Client-Secret'), false);
    assert.equal(upstreamRequest.headers.get('Cf-Access-Jwt-Assertion'), 'example-assertion');
    assert.equal(upstreamRequest.headers.get('X-Aether-Preview-Token'), 'example-job-token');
  } finally {
    globalThis.fetch = originalFetch;
  }
});