from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse

from .job_manager import JobManager

PROJECT_ROOT = Path(__file__).resolve().parents[2]
job_manager = JobManager(PROJECT_ROOT)

app = FastAPI(title="Ultimate Markdown Converter", version="1.0.0")

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_job_manager() -> JobManager:
    return job_manager


@app.post("/jobs")
async def create_job(
    files: List[UploadFile] = File(...),
    manager: JobManager = Depends(get_job_manager),
):
    if not files:
        raise HTTPException(status_code=400, detail="请至少上传一个 Markdown 文件")

    job = await manager.create_job(files)
    return job.to_dict()


@app.get("/jobs/{job_id}")
async def job_status(job_id: str, manager: JobManager = Depends(get_job_manager)):
    job = manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="未找到指定任务")
    return job.to_dict()


@app.get("/jobs/{job_id}/stream")
async def job_stream(job_id: str, manager: JobManager = Depends(get_job_manager)):
    job = manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="未找到指定任务")

    queue = await manager.register_listener(job_id)

    async def event_generator():
        try:
            while True:
                payload = await queue.get()
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        except asyncio.CancelledError:
            raise
        finally:
            manager.unregister_listener(job_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


EXTENSION_MAP = {
    "pdf": ("pdf", "application/pdf"),
    "word": ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "html": ("html", "text/html"),
}


@app.get("/jobs/{job_id}/files/{file_id}/{fmt}")
async def download_file(job_id: str, file_id: str, fmt: str, manager: JobManager = Depends(get_job_manager)):
    job = manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="未找到指定任务")

    task = job.files.get(file_id)
    if not task:
        raise HTTPException(status_code=404, detail="未找到指定文件")

    extension_info = EXTENSION_MAP.get(fmt)
    if not extension_info:
        raise HTTPException(status_code=400, detail="不支持的格式")

    path = task.outputs.get(fmt)
    if not path:
        raise HTTPException(status_code=404, detail="指定格式尚未生成")

    extension, media_type = extension_info
    download_name = f"{task.download_stem}.{extension}"
    return FileResponse(path, filename=download_name, media_type=media_type)


@app.get("/diagnostics/pdf")
async def diagnostics_pdf(manager: JobManager = Depends(get_job_manager)):
    script_path = PROJECT_ROOT / "diagnose_pdf_detailed.sh"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="诊断脚本缺失")

    process = await asyncio.create_subprocess_exec(
        "bash",
        str(script_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=str(PROJECT_ROOT),
    )
    stdout, stderr = await process.communicate()
    return {
        "exit_code": process.returncode,
        "stdout": stdout.decode("utf-8", errors="ignore"),
        "stderr": stderr.decode("utf-8", errors="ignore"),
    }


@app.get("/assets/fangangeshi1111.css", response_class=PlainTextResponse)
async def serve_typography_css():
    css_path = PROJECT_ROOT / "fangangeshi1111.css"
    if not css_path.exists():
        raise HTTPException(status_code=404, detail="CSS 模板缺失")
    return css_path.read_text(encoding="utf-8")
