"""أخطاء لغة سهل."""


class SahlError(Exception):
    def __init__(self, msg, line=None, filename=None):
        self.msg, self.line, self.filename = msg, line, filename
        where = f"{filename}:" if filename else ""
        super().__init__(f"{where}سطر {line}: {msg}" if line else f"{where}{msg}")
