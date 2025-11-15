from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class LogEntry:
    timestamp: str
    level: str
    message: str


@dataclass
class FileTask:
    file_id: str
    original_name: str
    safe_name: str
    download_stem: str
    source_path: Path
    status: str = "queued"
    message: str = "等待处理"
    error: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    logs: List[LogEntry] = field(default_factory=list)
    outputs: Dict[str, Path] = field(default_factory=dict)

    def log(self, message: str, level: str = "info") -> None:
        entry = LogEntry(
            timestamp=datetime.utcnow().isoformat(timespec="seconds") + "Z",
            level=level,
            message=message,
        )
        self.logs.append(entry)
        self.message = message

    def add_output(self, fmt: str, path: Path) -> None:
        self.outputs[fmt] = path

    def to_dict(self, job_id: str) -> Dict[str, object]:
        return {
            "file_id": self.file_id,
            "original_name": self.original_name,
            "safe_name": self.safe_name,
            "download_stem": self.download_stem,
            "status": self.status,
            "message": self.message,
            "error": self.error,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "logs": [entry.__dict__ for entry in self.logs],
            "outputs": {
                fmt: {
                    "path": str(path),
                    "download_url": f"/jobs/{job_id}/files/{self.file_id}/{fmt}",
                }
                for fmt, path in self.outputs.items()
            },
        }


@dataclass
class Job:
    job_id: str
    created_at: datetime
    source_dir: Path
    work_dir: Path
    outputs_dir: Path
    mermaid_dir: Path
    templates_dir: Path
    files: Dict[str, FileTask] = field(default_factory=dict)

    def status(self) -> str:
        if any(file.status == "failed" for file in self.files.values()):
            return "failed"
        if all(file.status == "completed" for file in self.files.values()):
            return "completed"
        if any(file.status == "processing" for file in self.files.values()):
            return "processing"
        return "queued"

    def to_dict(self) -> Dict[str, object]:
        return {
            "job_id": self.job_id,
            "created_at": self.created_at.isoformat() + "Z",
            "status": self.status(),
            "files": [file.to_dict(self.job_id) for file in self.files.values()],
        }
