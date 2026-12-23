"""Adapt browser worker messages to conversion operations."""
import json
from pathlib import Path

from conversion import ConversionSession, Download, MAX_PROJECT_UPLOAD, MAX_UPLOAD
from messages import UserError, error_payload

session = ConversionSession()
upload_file = Path("/tmp/color2mesh-upload")
download_file = Path("/tmp/color2mesh-download")


def handle_request(operation, payload, filename):
    try:
        if operation == "upload":
            result = session.upload(upload_file.read_bytes(), filename)
        elif operation == "open-project":
            result = session.open_project(upload_file.read_bytes())
        else:
            result = session.request(operation, json.loads(payload))
        if isinstance(result, Download):
            download_file.write_bytes(result.data)
            return json.dumps({"contentType": result.content_type, "headers": result.headers})
        if result is None:
            return json.dumps(error_payload(UserError("unknownOperation")), ensure_ascii=False)
        return json.dumps({"result": result}, ensure_ascii=False)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        return json.dumps(error_payload(exc), ensure_ascii=False)
