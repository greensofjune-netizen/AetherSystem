const assert = require('node:assert/strict');
const Module = require('node:module');
const path = require('node:path');
const test = require('node:test');

const extensionPath = path.join(__dirname, 'extension.js');

function loadExtension(vscode) {
  const extensionModule = new Module(extensionPath, module);
  extensionModule.filename = extensionPath;
  extensionModule.paths = Module._nodeModulePaths(__dirname);
  const originalLoad = Module._load;
  Module._load = function (request, parent, isMain) {
    return request === 'vscode'
      ? vscode
      : originalLoad.call(this, request, parent, isMain);
  };
  try {
    extensionModule.load(extensionPath);
    return extensionModule.exports;
  } finally {
    Module._load = originalLoad;
  }
}

test('activation reports no active session without relying on unsupported APIs', () => {
  const statusBar = { text: '', tooltip: '', show() {} };
  const disposable = { dispose() {} };
  const vscode = {
    StatusBarAlignment: { Right: 2 },
    debug: {
      activeDebugSession: undefined,
      onDidStartDebugSession: () => disposable,
      onDidTerminateDebugSession: () => disposable,
      onDidChangeActiveDebugSession: () => disposable,
    },
    window: {
      createStatusBarItem: () => statusBar,
      async showErrorMessage() {},
      async showInformationMessage() {},
    },
    commands: {
      registerCommand: () => disposable,
      async executeCommand() {},
    },
  };
  const context = { subscriptions: [] };

  loadExtension(vscode).activate(context);

  assert.equal(statusBar.text, '$(debug) Debug Console');
  assert.match(statusBar.tooltip, /No active debug session/);
  assert.equal(context.subscriptions.length, 6);
});