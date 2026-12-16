import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { runInNewContext } from 'node:vm';

test('speech recognition explains network and permission errors', () => {
  let recognition;
  class MockRecognition {
    constructor() {
      recognition = this;
    }
  }
  const browser = { SpeechRecognition: MockRecognition, isSecureContext: true };
  const button = { addEventListener() {} };
  const status = { textContent: '' };
  runInNewContext(readFileSync('frontend/speech.js', 'utf8'), {
    window: browser,
    navigator: { language: 'en-US' },
  });
  browser.AetherSpeech.attachRecognition(button, {}, status);

  recognition.onerror({ error: 'network' });
  assert.match(status.textContent, /speech service could not connect/);
  assert.match(status.textContent, /Chrome or Edge/);

  recognition.onerror({ error: 'not-allowed' });
  assert.equal(status.textContent, 'Microphone access was denied.');

  recognition.onerror({ error: 'no-speech' });
  assert.equal(status.textContent, 'Voice input failed: no-speech.');
});

test('local speech records only on request, stops the microphone, and inserts a transcript', async () => {
  let processor;
  let request;
  const track = { stopped: false, stop() { this.stopped = true; } };
  const stream = { getTracks: () => [track] };
  class MockAudioContext {
    constructor() { this.sampleRate = 16000; this.destination = {}; }
    createMediaStreamSource() { return { connect() {}, disconnect() {} }; }
    createScriptProcessor() { processor = { connect() {}, disconnect() {} }; return processor; }
    createGain() { return { gain: {}, connect() {}, disconnect() {} }; }
    async resume() {}
    async close() {}
  }
  class MockEvent { constructor(type, options = {}) { this.type = type; this.detail = options.detail; } }
  const handlers = {};
  const browser = {
    isSecureContext: true,
    AudioContext: MockAudioContext,
    dispatchEvent() {},
    addEventListener(name, callback) { handlers[name] = callback; },
  };
  const navigator = { mediaDevices: { getUserMedia: async () => stream } };
  const button = { addEventListener(name, callback) { this.click = callback; }, textContent: '' };
  const input = {
    value: '', selectionStart: 0, selectionEnd: 0,
    setRangeText(text) { this.value = text; }, dispatchEvent() {},
  };
  const status = { textContent: '' };
  runInNewContext(readFileSync('frontend/speech.js', 'utf8'), {
    window: browser, navigator, CustomEvent: MockEvent,
    Event: MockEvent, Float32Array, Uint8Array, DataView, AbortController, setTimeout, clearTimeout,
    btoa: (value) => Buffer.from(value, 'binary').toString('base64'),
    fetch: async (url, options) => {
      request = { url, body: JSON.parse(options.body) };
      return { ok: true, json: async () => ({ text: 'hello darma' }) };
    },
  });
  browser.AetherSpeech.attachLocalRecognition(button, input, status);
  assert.equal(processor, undefined);
  await button.click();
  processor.onaudioprocess({ inputBuffer: { getChannelData: () => new Float32Array([0, 0.5]) } });
  await button.click();
  await new Promise(setImmediate);
  assert.equal(track.stopped, true);
  assert.equal(request.url, '/api/speech/transcribe');
  assert.equal(request.body.sample_rate, 16000);
  assert.equal(input.value, 'hello darma');
  assert.match(status.textContent, /Review it before sending/);
  assert.equal(button.textContent, 'Start local voice');
  assert.equal(typeof handlers.pagehide, 'function');
});

test('stopping local synthesis prevents late audio and browser fallback', async () => {
  let finishRequest;
  let browserSpoke = false;
  let audioCreated = false;
  const browser = { speechSynthesis: { cancel() {}, speak() { browserSpoke = true; } } };
  runInNewContext(readFileSync('frontend/speech.js', 'utf8'), {
    window: browser, navigator: {}, AbortController,
    fetch: () => new Promise((resolve) => { finishRequest = resolve; }),
    URL: { createObjectURL() { audioCreated = true; return 'blob:test'; }, revokeObjectURL() {} },
    Audio: class {},
  });
  const pending = browser.AetherSpeech.speakLocal('A private sentence');
  browser.AetherSpeech.stopSpeaking();
  finishRequest({ ok: true, blob: async () => ({}) });
  await pending;
  assert.equal(audioCreated, false);
  assert.equal(browserSpoke, false);
});

test('local synthesis forwards the selected Darma voice profile', async () => {
  let requestBody;
  const browser = {};
  runInNewContext(readFileSync('frontend/speech.js', 'utf8'), {
    window: browser, navigator: {}, AbortController,
    fetch: async (url, options) => {
      requestBody = JSON.parse(options.body);
      return { ok: false, json: async () => ({ detail: 'Stop after request inspection.' }) };
    },
  });
  await assert.rejects(browser.AetherSpeech.speakLocal('Hello', 0.9, () => {}, 'darma'), /Stop after request inspection/);
  assert.deepEqual(requestBody, { text: 'Hello', rate: 0.9, voice: 'darma' });
});

test('local synthesis failure is reported without using browser speech', async () => {
  let browserSpoke = false;
  const browser = { speechSynthesis: { cancel() {}, speak() { browserSpoke = true; } } };
  runInNewContext(readFileSync('frontend/speech.js', 'utf8'), {
    window: browser, navigator: {}, AbortController,
    fetch: async () => ({ ok: false, json: async () => ({ detail: 'Local voice is unavailable.' }) }),
  });
  await assert.rejects(browser.AetherSpeech.speakLocal('Hello'), /Local voice is unavailable/);
  assert.equal(browserSpoke, false);
});

test('stopping playback pauses audio and releases its URL', async () => {
  let audio;
  let revoked;
  const browser = { speechSynthesis: { cancel() {} } };
  runInNewContext(readFileSync('frontend/speech.js', 'utf8'), {
    window: browser, navigator: {}, AbortController,
    fetch: async () => ({ ok: true, blob: async () => ({}) }),
    URL: { createObjectURL: () => 'blob:test', revokeObjectURL(value) { revoked = value; } },
    Audio: class { constructor() { audio = this; } play() { return Promise.resolve(); } pause() { this.paused = true; } },
  });
  const pending = browser.AetherSpeech.speakLocal('Hello');
  await new Promise(setImmediate);
  browser.AetherSpeech.stopSpeaking();
  await pending;
  assert.equal(audio.paused, true);
  assert.equal(revoked, 'blob:test');
});