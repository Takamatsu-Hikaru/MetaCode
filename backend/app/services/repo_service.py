from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from uuid import uuid4

from app.core.db import get_connection
from app.services.task_service import utc_now


def list_repos(workspace_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM repos WHERE workspace_id = ? ORDER BY created_at DESC",
            (workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_repo(repo_id: str) -> dict:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM repos WHERE id = ?",
            (repo_id,),
        ).fetchone()
    if row is None:
        raise KeyError(repo_id)
    return dict(row)


def index_repo(repo_id: str, root_path: str) -> dict:
    repo_path = Path(root_path)
    now = utc_now()
    file_count = 0
    symbol_count = 0
    with get_connection() as connection:
        connection.execute("DELETE FROM code_symbols WHERE repo_id = ?", (repo_id,))
        connection.execute("DELETE FROM code_files WHERE repo_id = ?", (repo_id,))

        for file_path in sorted(repo_path.rglob("*.py")):
            if any(part.startswith(".") for part in file_path.parts):
                continue
            if "__pycache__" in file_path.parts:
                continue
            relative_path = file_path.relative_to(repo_path).as_posix()
            text = file_path.read_text(encoding="utf-8", errors="replace")
            checksum = hashlib.sha256(text.encode("utf-8")).hexdigest()
            file_id = f"file_{uuid4().hex}"
            connection.execute(
                """
                INSERT INTO code_files (
                    id, repo_id, path, language, checksum, size_bytes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    file_id,
                    repo_id,
                    relative_path,
                    "python",
                    checksum,
                    file_path.stat().st_size,
                    now,
                    now,
                ),
            )
            file_count += 1
            symbol_count += _index_python_symbols(
                connection=connection,
                repo_id=repo_id,
                file_id=file_id,
                relative_path=relative_path,
                source=text,
            )

        connection.execute(
            "UPDATE repos SET status = ?, updated_at = ? WHERE id = ?",
            ("indexed", now, repo_id),
        )

    return {"file_count": file_count, "symbol_count": symbol_count}


def _index_python_symbols(
    *,
    connection,
    repo_id: str,
    file_id: str,
    relative_path: str,
    source: str,
) -> int:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return 0

    count = 0

    def walk(nodes: list[ast.stmt], parent_symbol_id: str | None, parent_name: str | None) -> None:
        nonlocal count
        for index, node in enumerate(nodes):
            if isinstance(node, ast.ClassDef):
                symbol_id = f"sym_{uuid4().hex}"
                qualified_name = node.name if parent_name is None else f"{parent_name}.{node.name}"
                connection.execute(
                    """
                    INSERT INTO code_symbols (
                        id, repo_id, file_id, parent_symbol_id, name, qualified_name, kind,
                        start_line, end_line, signature, order_index
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        symbol_id,
                        repo_id,
                        file_id,
                        parent_symbol_id,
                        node.name,
                        qualified_name,
                        "class",
                        node.lineno,
                        getattr(node, "end_lineno", node.lineno),
                        f"class {node.name}",
                        index,
                    ),
                )
                count += 1
                walk(node.body, symbol_id, qualified_name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbol_id = f"sym_{uuid4().hex}"
                qualified_name = node.name if parent_name is None else f"{parent_name}.{node.name}"
                args = [argument.arg for argument in node.args.args]
                prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
                signature = f"{prefix} {node.name}({', '.join(args)})"
                kind = "method" if parent_symbol_id else "function"
                connection.execute(
                    """
                    INSERT INTO code_symbols (
                        id, repo_id, file_id, parent_symbol_id, name, qualified_name, kind,
                        start_line, end_line, signature, order_index
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        symbol_id,
                        repo_id,
                        file_id,
                        parent_symbol_id,
                        node.name,
                        qualified_name,
                        kind,
                        node.lineno,
                        getattr(node, "end_lineno", node.lineno),
                        signature,
                        index,
                    ),
                )
                count += 1

    walk(tree.body, None, None)
    return count


def get_repo_tree(repo_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT path FROM code_files WHERE repo_id = ? ORDER BY path ASC",
            (repo_id,),
        ).fetchall()
    return [
        {
            "path": row["path"],
            "name": Path(row["path"]).name,
            "kind": "file",
        }
        for row in rows
    ]


def get_file_content(repo_id: str, file_path: str) -> dict:
    repo = get_repo(repo_id)
    target_path = Path(repo["root_path"]) / Path(file_path)
    if not target_path.exists() or not target_path.is_file():
        raise FileNotFoundError(file_path)
    content = target_path.read_text(encoding="utf-8", errors="replace")
    return {
        "repo_id": repo_id,
        "path": file_path,
        "language": "python",
        "content": content,
        "line_count": len(content.splitlines()),
    }


def find_enclosing_symbol(repo_id: str, file_path: str, start_line: int, end_line: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT cs.*
            FROM code_symbols cs
            JOIN code_files cf ON cf.id = cs.file_id
            WHERE cs.repo_id = ?
              AND cf.path = ?
              AND cs.start_line <= ?
              AND cs.end_line >= ?
            ORDER BY (cs.end_line - cs.start_line) ASC
            LIMIT 1
            """,
            (repo_id, file_path, start_line, end_line),
        ).fetchone()
    return dict(row) if row is not None else None


def list_symbols_for_file(repo_id: str, file_path: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT cs.*, cf.path AS file_path
            FROM code_symbols cs
            JOIN code_files cf ON cf.id = cs.file_id
            WHERE cs.repo_id = ?
              AND cf.path = ?
            ORDER BY cs.start_line ASC, cs.end_line ASC
            """,
            (repo_id, file_path),
        ).fetchall()
    return [dict(row) for row in rows]


def top_symbols_for_repo(repo_id: str, limit: int = 8) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT cs.*, cf.path AS file_path
            FROM code_symbols cs
            JOIN code_files cf ON cf.id = cs.file_id
            WHERE cs.repo_id = ?
              AND cs.parent_symbol_id IS NULL
            ORDER BY cf.path ASC, cs.start_line ASC
            LIMIT ?
            """,
            (repo_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]
