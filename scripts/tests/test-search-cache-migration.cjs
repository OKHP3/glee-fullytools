const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { once } = require('node:events');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '../..');
const app = fs.readFileSync(path.join(root, 'assets/js/app.js'), 'utf8');

test('search metadata is a hash only and preserves locale routing', async t => {
  const base = 'https://glee.test';
  const english = '/assets/data/search-index.json';
  const versioned = english + '?v=1234abcd';
  const invalid = [null, '', 'https://foreign.example/index.json', '1234ABCD', '1234abcd&x=1'];
  const browser = await chromium.launch();
  try {
    for (const [lang, content, expected] of [
      ['en-US', '1234abcd', versioned],
      ['de-DE', '1234abcd', versioned],
      ['es-MX', '1234abcd', versioned],
      ['fr-FR', '1234abcd', '/assets/data/search-index.fr.json'],
      ...invalid.map(value => ['en-US', value, english]),
    ]) {
      await t.test(`${lang} metadata ${JSON.stringify(content)}`, async () => {
        const page = await browser.newPage({ serviceWorkers: 'block' });
        try {
          const requests = [];
          const meta = content === null ? '' : `<meta name="search-index-version" content="${content}">`;
          await page.route('**/*', route => {
            const request = route.request();
            if (request.url() === base + '/search/?q=probe') {
              return route.fulfill({ contentType: 'text/html', body: `<!doctype html>
                <html lang="${lang}"><head>${meta}<script defer src="/assets/js/app.js"></script></head>
                <body class="glee-main"><main><input data-glee-search-inline-input>
                <p data-glee-search-inline-status></p><ul data-glee-search-inline-results></ul></main></body></html>` });
            }
            if (request.url() === base + '/assets/js/app.js') {
              return route.fulfill({ contentType: 'text/javascript', body: app });
            }
            if (request.resourceType() === 'fetch') {
              requests.push(request.url());
              return route.fulfill({ json: { pages: [{ title: 'Catalog probe', url: '/foundry/' }] } });
            }
            return route.abort();
          });
          await page.goto(base + '/search/?q=probe');
          await page.locator('[data-glee-search-inline-results] a[href="/foundry/"]').waitFor({ timeout: 5000 });
          assert.deepEqual(requests, [base + expected]);
        } finally {
          await page.close();
        }
      });
    }
  } finally {
    await browser.close();
  }
});

test('returning visitors bypass an old unversioned index and search offline after worker activation',
  { timeout: 90000 }, async () => {
    const payload = label => JSON.stringify({ pages: [{
      title: `Cache probe ${label}`, url: '/foundry/', description: 'Cache probe fixture',
      body: 'Cache probe fixture', headings: [], category: 'Page',
    }] });
    const oldIndex = payload('old');
    const newIndex = payload('new');
    const version = createHash('sha256').update(newIndex).digest('hex').slice(0, 8);
    const key = `/assets/data/search-index.json?v=${version}`;
    const worker = fs.readFileSync(path.join(root, 'sw.js'), 'utf8');
    const oldCache = 'glee-fully-shell-v101';
    const newCache = 'glee-fully-shell-v102';
    const requests = [];
    let currentIndex = false;
    let currentWorker = false;
    const server = http.createServer((request, response) => {
      const url = new URL(request.url, 'http://localhost');
      requests.push(url.pathname + url.search);
      response.setHeader('Cache-Control', 'no-store');
      if (url.pathname === '/assets/data/search-index.json') {
        response.setHeader('Content-Type', 'application/json');
        response.end(currentIndex ? newIndex : oldIndex);
        return;
      }
      if (url.pathname === '/sw.js') {
        response.setHeader('Content-Type', 'text/javascript');
        // Exercise the real handler with a prior unversioned cache key.
        // Only the test server changes these two fixture identities.
        response.end(worker.replace(/glee-fully-shell-v\d+/, currentWorker ? newCache : oldCache)
          .replace(/\/assets\/data\/search-index\.json\?v=[a-f0-9]{8}/g,
            currentWorker ? key : '/assets/data/search-index.json'));
        return;
      }
      let file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
      if (file !== root && !file.startsWith(root + path.sep)) { response.writeHead(403).end(); return; }
      try {
        if (fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
        const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
          '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml',
          '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2' };
        response.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
        let bytes = fs.readFileSync(file);
        if (file.endsWith('.html')) {
          bytes = bytes.toString().replace(/<meta name="search-index-version" content="[^"]*">/,
            currentIndex && process.env.SEARCH_CACHE_FAULT !== 'metadata'
              ? `<meta name="search-index-version" content="${version}">` : '');
        }
        response.end(bytes);
      } catch { response.writeHead(404).end(); }
    });
    await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
    const base = `http://127.0.0.1:${server.address().port}`;
    let browser;
    let page;
    const stopServer = () => new Promise(resolve => {
      if (!server.listening) { resolve(); return; }
      server.closeAllConnections();
      server.close(resolve);
    });
    try {
      browser = await chromium.launch();
      console.log(`Cache migration browser: ${browser.version()}; Node ${process.version}`);
      const context = await browser.newContext();
      await context.route('**/*', route => route.request().url().startsWith(base + '/')
        ? route.continue() : route.abort());
      page = await context.newPage();
      page.setDefaultTimeout(15000);
      const results = () => page.locator('[data-glee-search-inline-results]');
      await page.goto(base + '/search/?q=probe');
      await results().getByText('Cache probe old', { exact: true }).waitFor();
      await page.waitForFunction(async () => {
        const registration = await navigator.serviceWorker.getRegistration();
        return registration?.active?.state === 'activated' &&
          navigator.serviceWorker.controller === registration.active && !registration.waiting;
      });
      await page.reload();
      await results().getByText('Cache probe old', { exact: true }).waitFor();
      assert.equal(await page.evaluate(async cache => {
        const response = await (await caches.open(cache)).match('/assets/data/search-index.json');
        return (await response.json()).pages[0].title;
      }, oldCache), 'Cache probe old');

      currentIndex = true;
      await page.reload();
      await results().getByText('Cache probe new', { exact: true }).waitFor();
      assert.ok(requests.includes(key), 'current metadata selects the new network cache key');
      assert.equal(await page.evaluate(async cache => (await caches.keys()).includes(cache), oldCache), true,
        'the old worker remains installed while the new index is fetched');

      const oldWorker = context.serviceWorkers().find(worker => worker.url() === base + '/sw.js');
      assert.equal(await oldWorker.evaluate('CACHE_NAME'), oldCache);
      const nextWorkerStarted = context.waitForEvent('serviceworker');
      currentWorker = true;
      await page.evaluate(async () => (await navigator.serviceWorker.getRegistration()).update());
      const nextWorker = await nextWorkerStarted;
      assert.equal(await nextWorker.evaluate('CACHE_NAME'), newCache);
      await page.waitForFunction(async () => !!(await navigator.serviceWorker.getRegistration()).waiting);
      // Let the previous controlled client and worker finish closing before
      // opening another client. Reopening immediately can keep it in control.
      const oldWorkerClosed = once(oldWorker, 'close', { signal: AbortSignal.timeout(15000) });
      await page.close();
      await oldWorkerClosed;
      page = await context.newPage();
      page.setDefaultTimeout(15000);
      await page.goto(base + '/search/?q=probe');
      await page.waitForFunction(async old => !(await caches.keys()).includes(old), oldCache);
      await page.waitForFunction(async () => {
        const registration = await navigator.serviceWorker.getRegistration();
        return registration?.active?.state === 'activated' &&
          navigator.serviceWorker.controller === registration.active && !registration.waiting;
      });
      assert.equal(await page.evaluate(async ({ cache, key }) => {
        const response = await (await caches.open(cache)).match(key);
        return (await response.json()).pages[0].title;
      }, { cache: newCache, key }), 'Cache probe new');
      await context.setOffline(true);
      // Stop the test server too: browser offline emulation alone can leave
      // localhost reachable to service-worker fetches in some environments.
      await stopServer();
      await page.reload();
      await results().getByText('Cache probe new', { exact: true }).waitFor();
    } catch (error) {
      if (page && !page.isClosed()) {
        try {
          console.error('Cache migration diagnostic:', JSON.stringify(await page.evaluate(async () => {
            const registration = await navigator.serviceWorker.getRegistration();
            const names = await caches.keys();
            return {
              metadata: document.querySelector('meta[name="search-index-version"]')?.content,
              status: document.querySelector('[data-glee-search-inline-status]')?.textContent,
              results: document.querySelector('[data-glee-search-inline-results]')?.textContent,
              controller: navigator.serviceWorker.controller?.state,
              active: registration?.active?.state,
              sameController: navigator.serviceWorker.controller === registration?.active,
              waiting: registration?.waiting?.state,
              caches: await Promise.all(names.map(async name => ({
                name, keys: (await (await caches.open(name)).keys()).map(request => request.url),
              }))),
            };
          })));
        } catch (diagnosticError) { console.error('Diagnostic unavailable:', diagnosticError.message); }
      }
      throw error;
    } finally {
      await browser?.close();
      await stopServer();
    }
  });
