// Load the public SDK with a local Sentry stand-in. No requests or heartbeat timers.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

let beforeSend;
const location = new URL('https://dulus.ai/es/download/?private=1');
vm.runInNewContext(fs.readFileSync('assets/js/dulus-analytics.js', 'utf8'), {
  URL, location, navigator: {}, document: { addEventListener() {} }, setInterval() {},
  window: {
    addEventListener() {},
    DULUS_ANALYTICS_CONFIG: { sentryDsn: 'test' },
    Sentry: { init(options) { beforeSend = options.beforeSend; } }
  }
});

function error(value, ...files) {
  const frames = files.map(file => typeof file === 'string' ? { filename: file } : file);
  return {
    request: { url: location.href },
    exception: { values: [{ value, stacktrace: { frames } }] }
  };
}

const extension = 'chrome-extension://example/executors/200.js';
const rum = 'https://www.datadoghq-browser-agent.com/us5/v6/datadog-rum.js';
const sentry = 'https://browser.sentry-cdn.com/8.42.0/bundle.min.js';
const amplitude = 'https://cdn.amplitude.com/libs/analytics-browser-min.js.gz';
const database = "Failed to execute 'createObjectStore' on 'IDBDatabase'";
const bridge = "undefined is not an object (evaluating 'window.webkit.messageHandlers')";

assert.equal(beforeSend(error('M_ID', extension, sentry, rum)), null);
assert.equal(beforeSend(error('M_ID', extension, 'https://dulus.ai.example/a.js')), null);
assert.equal(beforeSend(error('M_ID', extension, 'https://otherdulus.ai/a.js')), null);
assert.equal(beforeSend(error(database, amplitude, rum)), null);
assert.equal(beforeSend(error(bridge, '<anonymous>')), null);
assert.equal(beforeSend(error(bridge, {
  filename: location.href, function: 'sendPageHideMessage', lineno: 1
})), null);

for (const host of ['dulus.ai', 'www.dulus.online', 'dulus.work:443']) {
  const event = error('M_ID', extension, rum, 'https://' + host + '/app.js');
  assert.equal(beforeSend(event), event);
  assert.equal(event.request.url, 'https://dulus.ai/es/download/');
}

const app = 'https://dulus.ai/app.js';
const chain = error(database, amplitude);
chain.exception.values.push({ stacktrace: { frames: [{ abs_path: app }] } });
for (const event of [chain, error(bridge, app), error(database, app), error('no stack'),
                     error('local', 'http://localhost:8080/app.js'), { message: 'notice' }]) {
  assert.equal(beforeSend(event), event);
}
