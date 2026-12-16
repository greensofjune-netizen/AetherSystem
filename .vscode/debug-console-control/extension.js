const vscode = require('vscode');

function sessionSummary(session) {
  if (session) {
    return `Active debug session: ${session.name} (${session.type})`;
  }

  const runningCount = vscode.debug.sessions.length;
  return runningCount
    ? `${runningCount} debug session(s) running; none is active`
    : 'No active debug session';
}

function activate(context) {
  const statusBar = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    90,
  );
  statusBar.name = 'Aether Debug Console';
  statusBar.command = 'aetherDebugConsole.focus';

  const refreshStatus = () => {
    const activeSession = vscode.debug.activeDebugSession;
    statusBar.text = activeSession
      ? `$(debug) ${activeSession.name}`
      : '$(debug) Debug Console';
    statusBar.tooltip = `${sessionSummary(activeSession)}\nClick to focus the Debug Console`;
  };

  const focusDebugConsole = async () => {
    try {
      await vscode.commands.executeCommand('workbench.debug.action.focusRepl');
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unknown error';
      await vscode.window.showErrorMessage(`Could not focus Debug Console: ${message}`);
      return;
    }

    refreshStatus();
  };

  const reportSession = async () => {
    await vscode.window.showInformationMessage(
      sessionSummary(vscode.debug.activeDebugSession),
    );
  };

  context.subscriptions.push(
    statusBar,
    vscode.commands.registerCommand('aetherDebugConsole.focus', focusDebugConsole),
    vscode.commands.registerCommand('aetherDebugConsole.reportSession', reportSession),
    vscode.debug.onDidStartDebugSession(refreshStatus),
    vscode.debug.onDidTerminateDebugSession(refreshStatus),
    vscode.debug.onDidChangeActiveDebugSession(refreshStatus),
  );

  refreshStatus();
  statusBar.show();
}

function deactivate() {}

module.exports = { activate, deactivate };