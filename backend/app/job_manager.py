from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, Optional
from uuid import uuid4

from fastapi import UploadFile

from .converter import Converter
from .models import FileTask, Job
from .utils import ensure_path_prefix, safe_stem_for_download, slugify_filename


class JobManager:
    """Manage conversion jobs, background execution, and status streaming."""

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.converter = Converter(project_root)
        self.jobs: Dict[str, Job] = {}
        self.listeners: Dict[str, List[asyncio.Queue]] = {}
        self.lock = asyncio.Lock()
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    async def create_job(self, uploads: Iterable[UploadFile]) -> Job:
        async with self.lock:
            loop = asyncio.get_running_loop()
            self.loop = loop

            job_id = uuid4().hex
            job_root = self.converter.jobs_root / job_id
            source_dir = job_root / "source"
            work_dir = job_root / "work"
            outputs_dir = job_root / "outputs"
            mermaid_dir = work_dir / "mermaid_images"
            templates_dir = job_root / "templates"

            for directory in (source_dir, work_dir, outputs_dir, mermaid_dir, templates_dir):
                directory.mkdir(parents=True, exist_ok=True)

            job = Job(
                job_id=job_id,
                created_at=datetime.utcnow(),
                source_dir=source_dir,
                work_dir=work_dir,
                outputs_dir=outputs_dir,
                mermaid_dir=mermaid_dir,
                templates_dir=templates_dir,
            )

            used_names: Dict[str, int] = {}
            used_download_stems: Dict[str, int] = {}

            for upload in uploads:
                filename = upload.filename or "document.md"
                safe_name = self._unique_filename(filename, used_names)
                download_stem = self._unique_stem(safe_stem_for_download(filename), used_download_stems)
                file_id = uuid4().hex
                source_path = source_dir / safe_name
                ensure_path_prefix(source_path, source_dir)

                await self._persist_upload(upload, source_path)

                task = FileTask(
                    file_id=file_id,
                    original_name=filename,
                    safe_name=safe_name,
                    download_stem=download_stem,
                    source_path=source_path,
                )
                task.log("已上传，等待处理", level="info")
                job.files[file_id] = task

            self.jobs[job_id] = job
            await self._broadcast(job_id)

            for file_id in job.files:
                asyncio.create_task(self._run_conversion(job_id, file_id))

            return job

    async def _persist_upload(self, upload: UploadFile, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as buffer:
            while True:
                chunk = await upload.read(1 << 20)
                if not chunk:
                    break
                buffer.write(chunk)
        await upload.close()

    def _unique_filename(self, filename: str, used: Dict[str, int]) -> str:
        safe = slugify_filename(filename)
        stem, dot, ext = safe.rpartition('.')
        base_name = stem if dot else safe
        extension = f".{ext}" if dot else ""

        counter = used.get(base_name, 0)
        candidate = safe
        while candidate in used:
            counter += 1
            candidate = f"{base_name}-{counter}{extension}"

        used[base_name] = counter
        used[candidate] = 0
        return candidate

    @staticmethod
    def _unique_stem(stem: str, used: Dict[str, int]) -> str:
        base = stem or "document"
        counter = used.get(base, 0)
        candidate = base if counter == 0 else f"{base}-{counter}"

        while candidate in used:
            counter += 1
            candidate = f"{base}-{counter}"

        used[base] = counter
        used[candidate] = 0
        return candidate

    async def _run_conversion(self, job_id: str, file_id: str) -> None:
        job = self.jobs[job_id]
        task = job.files[file_id]

        loop = self.loop or asyncio.get_running_loop()
        notify = lambda: self._notify_from_thread(job_id)

        await loop.run_in_executor(None, self.converter.convert_file, job, task, notify)
        await self._broadcast(job_id)

    def _notify_from_thread(self, job_id: str) -> None:
        loop = self.loop
        if loop is None:
            return
        asyncio.run_coroutine_threadsafe(self._broadcast(job_id), loop)

    async def _broadcast(self, job_id: str) -> None:
        job = self.jobs.get(job_id)
        if job is None:
            return

        payload = job.to_dict()
        for queue in self.listeners.get(job_id, []):
            await queue.put(payload)

    async def register_listener(self, job_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self.listeners.setdefault(job_id, []).append(queue)
        # Push immediate snapshot
        await queue.put(self.jobs[job_id].to_dict())
        return queue

    def unregister_listener(self, job_id: str, queue: asyncio.Queue) -> None:
        listeners = self.listeners.get(job_id)
        if not listeners:
            return
        if queue in listeners:
            listeners.remove(queue)
        if not listeners:
            self.listeners.pop(job_id, None)

    def get_job(self, job_id: str) -> Optional[Job]:
        return self.jobs.get(job_id)
