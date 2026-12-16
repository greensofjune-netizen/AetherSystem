export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith('/api/')) {
      return env.ASSETS.fetch(request);
    }

    const origin = env.AETHER_API_ORIGIN || 'https://aetheria-preview-api.blueriver-57f847d3.eastus.azurecontainerapps.io';
    if (!origin) {
      return new Response(JSON.stringify({ error: { code: 'NOT_CONFIGURED', message: 'Aether API origin is not configured.' } }), {
        status: 503,
        headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
      });
    }

    let target;
    try {
      target = new URL(url.pathname + url.search, origin);
    } catch {
      return new Response(JSON.stringify({ error: { code: 'NOT_CONFIGURED', message: 'Aether API origin is invalid.' } }), {
        status: 503,
        headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
      });
    }

    const headers = new Headers(request.headers);
    headers.delete('host');
    headers.delete('cf-access-client-id');
    headers.delete('cf-access-client-secret');
    headers.set('accept', 'application/json');

    let response;
    try {
      response = await fetch(target, {
        method: request.method,
        headers,
        body: request.method === 'GET' || request.method === 'HEAD' ? undefined : request.body,
        redirect: 'manual',
      });
    } catch {
      return new Response(JSON.stringify({ error: { code: 'ORIGIN_UNREACHABLE', message: 'Aether API origin could not be reached.' } }), {
        status: 502,
        headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
      });
    }

    const output = new Headers(response.headers);
    output.set('Cache-Control', 'no-store');
    return new Response(response.body, { status: response.status, headers: output });
  },
};
