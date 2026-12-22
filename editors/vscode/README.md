# إضافة سهل لـ VS Code

دعم لغة سهل (`.sahl`) في VS Code:

- **تلوين** كلمات عربية وإنجليزية محجوزة، نصوص، أرقام، تعليقات،
  ومكونات الواجهة (`syntaxes/sahl.tmLanguage.json`).
- **مقتطفات** عربية: تطبيق، دالة، لو، كرر، صنف، حاول، صفحة، زر…
  (`snippets/sahl.json`).
- **خادم لغة LSP** (`python3 sahlc.py lsp`): تشخيص عربي أثناء
  الكتابة، إكمال كلمات/مدمجات/مكتبات، تلميحات توثيق، رموز مستند.

## التشغيل للتطوير

1. افتح مجلد `editors/vscode` في VS Code.
2. `npm install` (بيثبت `vscode-languageclient` لعميل LSP؛
   التلوين والمقتطفات بيشتغلوا من غيرها).
3. F5 لتشغيل نافذة Extension Development Host، وافتح ملف `.sahl`.
4. خادم اللغة بيشتغل افتراضياً بـ `python3 sahlc.py lsp` من جذر
   مساحة العمل — عدّل `sahl.lsp.command` / `sahl.lsp.args` /
   `sahl.lsp.cwd` في الإعدادات لو المترجم في مكان تاني، أو عطّله
   بـ `sahl.lsp.enabled: false`.
