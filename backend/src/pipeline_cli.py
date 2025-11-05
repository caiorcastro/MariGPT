"""
CLI para executar a pipeline via stdin/args (compatível com N8N Execute Command).
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict

from .pipeline import MediaReportPipeline


def main() -> None:
    if len(sys.argv) > 1:
        try:
            input_data: Dict[str, Any] = json.loads(sys.argv[1])
        except json.JSONDecodeError:
            print(json.dumps({"success": False, "error": "Invalid JSON in arguments"}, ensure_ascii=False))
            return
    else:
        try:
            input_data = json.loads(sys.stdin.read())
        except json.JSONDecodeError:
            print(json.dumps({"success": False, "error": "Invalid JSON in stdin"}, ensure_ascii=False))
            return

    briefing = input_data.get("briefing", {})
    file_paths = input_data.get("file_paths", [])
    user_id = input_data.get("user_id")

    pipeline = MediaReportPipeline()
    result = pipeline.process_full_report(briefing=briefing, uploaded_files=file_paths, user_id=user_id)
    # Forçar UTF-8 no stdout quando possível (evita erro cp1252)
    try:
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore[attr-defined]
    except Exception:
        pass
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
