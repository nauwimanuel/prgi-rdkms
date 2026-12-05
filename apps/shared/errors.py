class BusinessRuleError(Exception):
    """Pelanggaran aturan bisnis (T1-T7) atau aturan domain lain.

    `code` menunjuk aturan yang dilanggar (mis. "T1"), `field` (opsional)
    menunjuk kolom formulir yang perlu diperbaiki.
    """

    def __init__(self, code, message, field=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field

    def __str__(self):
        return f"[{self.code}] {self.message}"


class PermissionDenied(BusinessRuleError):
    def __init__(self, message, code="AKSES"):
        super().__init__(code, message)
