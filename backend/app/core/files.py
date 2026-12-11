from pathlib import PurePath
from urllib.parse import quote

from fastapi import Response


def pdf_attachment(content: bytes, supplied_name: str) -> Response:
    filename = PurePath(supplied_name.replace(chr(92), "/")).name
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename, safe='')}",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )
