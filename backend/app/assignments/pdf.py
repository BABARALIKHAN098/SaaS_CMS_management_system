import io

import filetype
from pypdf import PdfReader
from pypdf.generic import IndirectObject


class InvalidPDF(ValueError):
    pass


_FORBIDDEN_KEYS = {"/JS", "/JavaScript", "/Launch", "/EmbeddedFiles", "/EF", "/AF"}
_FORBIDDEN_ACTIONS = {"/JavaScript", "/Launch"}


def _contains_forbidden_action(value, seen: set[tuple[int, int]]) -> bool:
    if isinstance(value, IndirectObject):
        reference = (value.idnum, value.generation)
        if reference in seen:
            return False
        seen.add(reference)
        value = value.get_object()
    if isinstance(value, dict):
        if any(str(key) in _FORBIDDEN_KEYS for key in value):
            return True
        if str(value.get("/S", "")) in _FORBIDDEN_ACTIONS:
            return True
        return any(_contains_forbidden_action(child, seen) for child in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains_forbidden_action(child, seen) for child in value)
    return False


def validate_pdf(content: bytes) -> None:
    detected = filetype.guess(content)
    if detected is None or detected.mime != "application/pdf":
        raise InvalidPDF("not_pdf")
    if b"%%EOF" not in content[-2048:]:
        raise InvalidPDF("invalid_pdf")
    try:
        reader = PdfReader(io.BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise InvalidPDF("encrypted_pdf")
        if not reader.pages:
            raise InvalidPDF("invalid_pdf")
        if _contains_forbidden_action(reader.trailer, set()):
            raise InvalidPDF("active_pdf_content")
    except InvalidPDF:
        raise
    except Exception as exc:
        raise InvalidPDF("invalid_pdf") from exc
