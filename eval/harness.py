"""Shared harness for the v2 eval runners (regression, lexical spike, answering v2).

What every runner needs, in one place:
- ``select_corpus``: the documents a run ingests, restricted to the scored questions;
- ``overridden_settings``: temporary global config that is ALWAYS restored, even on failure;
- ``SyntheticWorkspace``: a throwaway workspace on the verified test database plus a
  throwaway Qdrant collection, with login and ingest helpers; leaving it always deletes
  every row, point and file it created and records ``cleanup_completed`` in the report.

The M1 runners (final_runner, run_answering_eval, ingestion_smoke, ...) keep their own copies
on purpose: they produced the M1 numbers and stay frozen (K-126, K-133).
Heavy imports (app, SQLAlchemy, worker) happen inside functions so `plan` commands stay light.
"""

from __future__ import annotations

import subprocess
import threading
import time
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from eval.validate_dataset import require

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / "backend/.cache/regression"
PASSWORD = "regression-synthetic-password"
ACTIVE_JOB_STATES = ("queued", "running", "retry_wait")


def select_corpus(manifest: dict, mapping: dict, document_ids=None) -> list[dict]:
    """Documents to ingest: those the scored questions map to, optionally narrowed (tests).

    Narrows ``mapping["documents"]`` in place to the same set, like the runners always did.
    """
    corpus = [
        d
        for d in manifest["documents"]
        if d["document_id"] in mapping["documents"]
        and (document_ids is None or d["document_id"] in document_ids)
    ]
    mapping["documents"] = {
        d["document_id"]: mapping["documents"][d["document_id"]] for d in corpus
    }
    return corpus


def git_state() -> dict:
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    return {
        "git_commit": git("rev-parse", "HEAD"),
        "working_tree_dirty": bool(git("status", "--porcelain")),
    }


def dataset_label(dataset: Path) -> str:
    return str(dataset.relative_to(ROOT)) if dataset.is_relative_to(ROOT) else str(dataset)


@contextmanager
def overridden_settings(settings, **values):
    """Set attributes on the global settings for one run and always put the old values back."""
    saved = {name: getattr(settings, name) for name in values}
    try:
        for name, value in values.items():
            setattr(settings, name, value)
        yield settings
    finally:
        for name, value in saved.items():
            setattr(settings, name, value)


def open_test_engine(settings):
    """Engine on TEST_DATABASE_URL only after it is verified to differ from the dev database."""
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    from tests.database_safety import validate_test_database_url

    target = validate_test_database_url(settings.test_database_url, settings.database_url)
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username=target.username,
            password=target.password,
            host="127.0.0.1" if target.host == "localhost" else target.host,
            port=target.port,
            database=target.database,
        ),
        connect_args={"connect_timeout": 5},
    )


class SyntheticWorkspace:
    """Throwaway workspace, users, collection and storage for one eval run.

    Use as ``with SyntheticWorkspace(...) as ws:``. Entering refuses to run next to other
    active ingest jobs, creates the collection (with the BM25 layer when the profile has one),
    the app wired to the test database, and one user per role. Leaving runs any extra cleanup
    the runner registered, then deletes chats, documents, users, the workspace, the collection
    and the stored files; only then is ``report["cleanup_completed"]`` set to True.
    """

    def __init__(
        self,
        settings,
        runtime,
        report: dict,
        *,
        name: str,
        username_prefix: str,
        roles=("knowledge_admin",),
    ):
        from sqlalchemy.orm import sessionmaker

        from app.services.vectors import QdrantIndex

        self.settings, self.runtime, self.profile = settings, runtime, runtime.profile
        self.report, self.name, self.prefix = report, name, username_prefix
        self.storage = Path(settings.storage_dir)
        self.workspace_id = uuid.uuid4()
        self.user_ids = {role: uuid.uuid4() for role in roles}
        self.engine = open_test_engine(settings)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)
        self.vector = QdrantIndex(
            settings.qdrant_url, settings.qdrant_collection, settings.vector_timeout_seconds
        )
        self.search_runtime = SimpleNamespace(
            profile=self.profile,
            vector=self.vector,
            embedder=runtime.embedder,
            counter=runtime.counter,
            lock=threading.Lock(),
            close=lambda: None,
        )
        self._extra_cleanup: list[Callable[[], None]] = []
        self.app = self.worker = None

    def on_cleanup(self, action: Callable[[], None]) -> None:
        """Run ``action`` first when leaving (e.g. drop a runner's own side index)."""
        self._extra_cleanup.append(action)

    # ------------------------------------------------------------------ setup

    def __enter__(self):
        try:
            self._setup()
        except BaseException:
            self._teardown()
            raise
        return self

    def _setup(self):
        from sqlalchemy import select

        from app.core.db import get_db
        from app.core.security import hash_password
        from app.main import create_app
        from app.models import ProcessingJob, User, Workspace
        from app.services.jobs import JobQueue
        from app.worker import IngestionWorker

        with self.sessions() as db:
            busy = db.scalar(
                select(ProcessingJob.id)
                .where(
                    ProcessingJob.kind == "ingest",
                    ProcessingJob.status.in_(ACTIVE_JOB_STATES),
                )
                .limit(1)
            )
            require(busy is None, "Run in isolation; unrelated active jobs exist")
        self.vector.ensure_collection(self.profile["embedding_hash"], self.profile.get("lexical"))
        self.worker = IngestionWorker(
            JobQueue(self.sessions, self.settings),
            self.vector,
            self.runtime.embedder,
            self.runtime.counter,
            self.profile,
        )
        self.app = create_app()

        def db_dependency():
            with self.sessions() as db:
                yield db

        self.app.dependency_overrides[get_db] = db_dependency
        self.app.state.search_runtime = self.search_runtime
        with self.sessions() as db:
            db.add(Workspace(id=self.workspace_id, name=self.name))
            db.flush()
            encoded = hash_password(PASSWORD)
            for role, user_id in self.user_ids.items():
                db.add(
                    User(
                        id=user_id,
                        workspace_id=self.workspace_id,
                        username=self.username(role),
                        email=user_id.hex + "@example.invalid",
                        display_name=role,
                        role=role,
                        password_hash=encoded,
                    )
                )
            db.commit()

    # ------------------------------------------------------------------ helpers

    def username(self, role: str) -> str:
        return self.prefix + self.user_ids[role].hex

    def client(self):
        from fastapi.testclient import TestClient

        return TestClient(self.app)

    def login(self, client, role: str = "knowledge_admin") -> dict:
        result = client.post(
            "/api/v1/auth/login",
            json={"username": self.username(role), "password": PASSWORD},
        )
        require(result.status_code == 200, "Synthetic login failed")
        return {"Authorization": "Bearer " + result.json()["data"]["access_token"]}

    def ingest(self, client, headers: dict, dataset: Path, corpus: list[dict]):
        """Upload each document over HTTP and run the real worker until it is ready.

        Returns ``(uploaded, records, seconds)``: reference -> document UUID, one record per
        document with its own duration, and the total ingest time.
        """
        from eval.ingestion_smoke import MIMES

        uploaded, records = {}, []
        started = time.perf_counter()
        for entry in corpus:
            path = dataset / entry["path"]
            began = time.perf_counter()
            result = client.post(
                "/api/v1/documents",
                headers=headers,
                files={"file": (path.name, path.read_bytes(), MIMES[entry["format"]])},
            )
            require(result.status_code == 202, f"Upload failed: {entry['document_id']}")
            document_id = result.json()["data"]["document_id"]
            terminal = self.worker.run_once()
            require(
                terminal and terminal["status"] == "completed",
                f"Ingest failed: {entry['document_id']}",
            )
            uploaded[entry["document_id"]] = uuid.UUID(document_id)
            records.append(
                {
                    "reference": entry["document_id"],
                    "document_id": document_id,
                    "seconds": round(time.perf_counter() - began, 3),
                }
            )
        return uploaded, records, round(time.perf_counter() - started, 3)

    # ------------------------------------------------------------------ cleanup

    def __exit__(self, *exc):
        self._teardown()
        return False

    def _teardown(self):
        closer = getattr(self.runtime.embedder, "close", None)
        if closer:
            closer()
        try:
            # A failing runner hook must not leave the shared rows behind: run the shared
            # cleanup anyway, then raise the first hook error (cleanup_completed stays False).
            hook_errors = []
            for action in self._extra_cleanup:
                try:
                    action()
                except Exception as exc:
                    hook_errors.append(exc)
            self.vector._request("DELETE", allow_missing=True)
            keys = self._delete_rows()
            self._delete_files(keys)
            if hook_errors:
                raise hook_errors[0]
            self.report["cleanup_completed"] = True
        finally:
            self.vector.close()
            self.engine.dispose()

    def _delete_rows(self) -> list[str]:
        from sqlalchemy import delete, select, update

        from app.models import (
            AnswerCitation,
            AuthToken,
            ChatMessage,
            ChatSession,
            Chunk,
            Document,
            DocumentRevision,
            ProcessingJob,
            QueryRun,
            SourceBlock,
            User,
            Workspace,
        )

        workspace_id = self.workspace_id
        with self.sessions() as db:
            chats = select(ChatSession.id).where(ChatSession.workspace_id == workspace_id)
            messages = select(ChatMessage.id).where(ChatMessage.session_id.in_(chats))
            db.execute(delete(AnswerCitation).where(AnswerCitation.message_id.in_(messages)))
            db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(chats)))
            db.execute(delete(QueryRun).where(QueryRun.session_id.in_(chats)))
            db.execute(delete(ChatSession).where(ChatSession.workspace_id == workspace_id))
            ids = select(Document.id).where(Document.workspace_id == workspace_id)
            revisions = select(DocumentRevision.id).where(DocumentRevision.document_id.in_(ids))
            keys = db.scalars(
                select(DocumentRevision.storage_key).where(DocumentRevision.document_id.in_(ids))
            ).all()
            # Unpublish first so nothing can be retrieved while the rows are being removed.
            db.execute(
                update(Document)
                .where(Document.workspace_id == workspace_id)
                .values(status="failed", active_revision_id=None, active_generation_id=None)
            )
            db.execute(delete(ProcessingJob).where(ProcessingJob.document_id.in_(ids)))
            db.execute(delete(Chunk).where(Chunk.revision_id.in_(revisions)))
            db.execute(delete(SourceBlock).where(SourceBlock.revision_id.in_(revisions)))
            db.execute(delete(DocumentRevision).where(DocumentRevision.document_id.in_(ids)))
            db.execute(delete(Document).where(Document.workspace_id == workspace_id))
            users = select(User.id).where(User.workspace_id == workspace_id)
            db.execute(delete(AuthToken).where(AuthToken.user_id.in_(users)))
            db.execute(delete(User).where(User.workspace_id == workspace_id))
            db.execute(delete(Workspace).where(Workspace.id == workspace_id))
            db.commit()
        return list(keys)

    def _delete_files(self, keys: list[str]) -> None:
        storage = self.storage
        for key in keys:
            path = (storage / key).resolve()
            require(path.is_relative_to(storage.resolve()), "Refusing cleanup outside storage")
            path.unlink(missing_ok=True)
        if storage.exists():
            # Only empty per-workspace folders remain; rmdir refuses anything non-empty.
            for folder in sorted(storage.rglob("*"), reverse=True):
                if folder.is_dir():
                    folder.rmdir()
            storage.rmdir()
