// عميل LSP للغة سهل: بيشغل `python3 sahlc.py lsp` على stdio.
// التلوين والمقتطفات بيشتغلوا من غيره؛ الخادم بيضيف التشخيص
// العربي والإكمال والتلميحات ورموز المستند.
const vscode = require("vscode");

let client;

function activate(context) {
  const config = vscode.workspace.getConfiguration("sahl");
  if (!config.get("lsp.enabled", true)) return;

  let LanguageClient, TransportKind;
  try {
    ({ LanguageClient, TransportKind } =
      require("vscode-languageclient/node"));
  } catch (err) {
    vscode.window.showWarningMessage(
      "سهل: مكتبة vscode-languageclient مش مثبتة — التلوين والمقتطفات شغالين، " +
        "والتشخيص/الإكمال محتاجين npm install جوه editors/vscode"
    );
    return;
  }

  const folders = vscode.workspace.workspaceFolders;
  const cwd =
    config.get("lsp.cwd") ||
    (folders && folders.length ? folders[0].uri.fsPath : undefined);
  const serverOptions = {
    command: config.get("lsp.command", "python3"),
    args: config.get("lsp.args", ["sahlc.py", "lsp"]),
    transport: TransportKind.stdio,
    options: { cwd },
  };
  const clientOptions = {
    documentSelector: [{ scheme: "file", language: "sahl" }],
  };
  client = new LanguageClient(
    "sahl-lsp",
    "Sahl Language Server خادم لغة سهل",
    serverOptions,
    clientOptions
  );
  client.start();
  context.subscriptions.push({ dispose: () => client && client.stop() });
}

function deactivate() {
  return client ? client.stop() : undefined;
}

module.exports = { activate, deactivate };
