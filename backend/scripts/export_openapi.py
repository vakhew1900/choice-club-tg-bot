import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def main() -> None:
    settings = Settings(
        _env_file=None,
        env="dev",
        dev_auth_bypass=True,
        database_url="sqlite+aiosqlite:///:memory:",
    )
    app = create_app(settings=settings, start_background_tasks=False)
    schema = app.openapi()
    output_path = REPO_ROOT / "frontend" / "openapi.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exported OpenAPI schema to {output_path}")


if __name__ == "__main__":
    main()
