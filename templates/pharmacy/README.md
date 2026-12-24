# قالب صيدليتي — Sahl Template: pharmacy

قالب صيدلية: جرعات يومية وأقراص متبقية ونسبة التزام وعد تنازلي لانتهاء دواء محفوظ محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-pharmacy --template pharmacy
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/pharmacy.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/medicine.sahl` ومنطق
  وحسابات نقية في `src/services/pharmacy.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تذكير ومتابعة محلي، مش نصيحة طبية ولا طلب دواء ولا بديل عن دكتور أو صيدلي؛ أي جرعة أو تغيير علاج من المختص بس.

التفاصيل في [docs/README.md](docs/README.md).
