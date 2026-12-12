"""Раздача собранного фронтенда из того же приложения, что и API.

Один процесс отдаёт и API, и страницы, поэтому сайт и API живут на одном
домене, а cookie с сессией не требует настройки CORS. Подробнее
в ``docs/02-deploy.md``.
"""

from pathlib import Path

from fastapi import FastAPI, status
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

INDEX_FILE = "index.html"

# Vite кладёт файлы с хешем в имени в ``assets/``. Их содержимое никогда
# не меняется под тем же именем, поэтому браузер может хранить их год.
_IMMUTABLE_DIR = "assets"
_IMMUTABLE_CACHE = "public, max-age=31536000, immutable"
# ``index.html`` ссылается на свежие ассеты, его нужно проверять каждый раз.
_REVALIDATE_CACHE = "no-cache"


def resolve_static_file(root: Path, path: str) -> Path | None:
    """Найти файл внутри каталога статики, не выходя за его пределы.

    Args:
        root: Каталог со сборкой фронтенда.
        path: Путь из адреса запроса без ведущего ``/``.

    Returns:
        Путь к существующему файлу или ``None``, если файла нет или путь
        ведёт за пределы каталога (например, через ``..``).
    """
    root = root.resolve()
    candidate = (root / path).resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file():
        return None
    return candidate


def mount_frontend(app: FastAPI, static_dir: Path, api_prefix: str) -> None:
    """Подключить раздачу фронтенда и SPA-fallback.

    Существующий файл отдаётся как есть. Любой другой путь получает
    ``index.html``, чтобы маршруты фронтенда вроде ``/login`` открывались
    при прямом заходе и после перезагрузки. Пути под префиксом API в
    fallback не попадают и отвечают JSON-ошибкой 404, как раньше.

    Маршрут нужно регистрировать после роутеров API, иначе он перехватит
    их запросы.

    Args:
        app: Приложение, к которому подключается раздача.
        static_dir: Каталог со сборкой фронтенда, где лежит ``index.html``.
        api_prefix: Префикс API, например ``/api``.

    Raises:
        FileNotFoundError: Если в каталоге нет ``index.html``.
    """
    index = static_dir / INDEX_FILE
    if not index.is_file():
        msg = f"Не найден {index}. Соберите фронтенд: cd frontend && npm run build"
        raise FileNotFoundError(msg)

    api_root = api_prefix.strip("/")

    @app.get("/{path:path}", include_in_schema=False)
    async def serve_frontend(path: str) -> FileResponse:
        """Отдать файл сборки или ``index.html`` для маршрутов фронтенда."""
        if path == api_root or path.startswith(f"{api_root}/"):
            raise StarletteHTTPException(status_code=status.HTTP_404_NOT_FOUND)

        file = resolve_static_file(static_dir, path)
        if file is None:
            return FileResponse(index, headers={"Cache-Control": _REVALIDATE_CACHE})

        immutable = path.startswith(f"{_IMMUTABLE_DIR}/")
        cache = _IMMUTABLE_CACHE if immutable else _REVALIDATE_CACHE
        return FileResponse(file, headers={"Cache-Control": cache})
