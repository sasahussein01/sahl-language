"""أخطاء لغة سهل + اقتراح «قصدك؟» للأسماء القريبة (عربي/إنجليزي)."""
import difflib

# تطبيع حروف عربية متقاربة عشان الاقتراح يلقط الغلطات الشائعة
_NORMALIZE = str.maketrans({
    "إ": "ا", "أ": "ا", "آ": "ا", "ة": "ه", "ى": "ي", "ؤ": "و",
    "ئ": "ي", "ـ": "",
})


def _normalize(name):
    return str(name).translate(_NORMALIZE).strip("_").lower()


def suggest_name(name, candidates):
    """أقرب اسم معروف لـ name أو None. قصدك «العداد»؟ لما تكتب «العدادد»."""
    if not name or not candidates:
        return None
    target = _normalize(name)
    best, best_score = None, 0.0
    for cand in candidates:
        if not isinstance(cand, str) or cand == name:
            continue
        norm = _normalize(cand)
        if norm == target:
            return cand
        score = difflib.SequenceMatcher(None, target, norm).ratio()
        # بادئة مشتركة أو احتواء = غالباً غلطة كتابة، بس لاسم قصير
        # (حرف/حرفين) أي اسم طويل بيبدأ بيه مش اقتراح: «س» مش
        # قصدها «سطح_مكتب_جيكو». الاسم القصير محتاج قرب حقيقي.
        if min(len(target), len(norm)) >= 3:
            if norm.startswith(target) or target.startswith(norm):
                score = max(score, 0.82)
            elif target in norm or norm in target:
                score = max(score, 0.72)
        if score > best_score:
            best, best_score = cand, score
    # عتبة أخف للأسماء الطويلة، وأشد للقصيرة (حرف واحد مش اقتراح)
    threshold = 0.55 if len(target) >= 4 else 0.75
    return best if best_score >= threshold else None


def did_you_mean(name, candidates):
    """« — قصدك «س»؟» أو نص فاضي، جاهز يتلزق في رسالة الخطأ."""
    found = suggest_name(name, candidates)
    return f" — قصدك «{found}»؟" if found else ""


class SahlError(Exception):
    def __init__(self, msg, line=None, filename=None, column=None):
        self.msg, self.line, self.filename = msg, line, filename
        self.column = column
        # مكدس نداء سهل (بيتملى من المفسر): [(اسم الدالة، سطر النداء)]
        self.sahl_stack = []
        where = f"{filename}:" if filename else ""
        if line and column:
            text = f"{where}سطر {line}، عمود {column}: {msg}"
        elif line:
            text = f"{where}سطر {line}: {msg}"
        else:
            text = f"{where}{msg}"
        super().__init__(text)

    def with_stack(self, stack):
        """يلزق مكدس النداء العربي في الرسالة مرة واحدة بس."""
        if stack and not self.sahl_stack:
            self.sahl_stack = list(stack)
            frames = "\n".join(
                f"    في دالة «{name}» (سطر {line})" if line
                else f"    في دالة «{name}»"
                for name, line in self.sahl_stack)
            self.args = (f"{self.args[0]}\nمكدس النداء:\n{frames}",)
        return self
