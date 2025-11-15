from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Tuple

from create_working_template import create_minimal_template
from html_exporter import create_html_template, embed_images_in_html

from enhanced_mermaid_processor import process_mermaid_blocks

from .models import FileTask, Job
from .utils import patched_environment

class Converter:
    """Coordinate markdown conversion for a single job."""

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.output_root = project_root / "converted_files_ultimate"
        self.jobs_root = self.output_root / "jobs"
        self.output_root.mkdir(exist_ok=True)
        self.jobs_root.mkdir(exist_ok=True)

    def ensure_templates(self, templates_dir: Path) -> Tuple[Path, Path]:
        templates_dir.mkdir(parents=True, exist_ok=True)
        minimal_template = templates_dir / "minimal_template.tex"
        if not minimal_template.exists():
            minimal_template.write_text(create_minimal_template(), encoding="utf-8")

        html_template = templates_dir / "html_template.html"
        if not html_template.exists():
            html_template.write_text(create_html_template(), encoding="utf-8")

        return minimal_template, html_template

    def convert_file(self, job: Job, task: FileTask, notify: Callable[[], None]) -> None:
        extra_paths: list[str] = []
        local_npm_bin = self.project_root / "node_modules" / ".bin"
        if local_npm_bin.exists():
            extra_paths.append(str(local_npm_bin))

        env = patched_environment(extra_paths=extra_paths)
        reference_doc = (self.project_root / "reference.docx") if (self.project_root / "reference.docx").exists() else None
        minimal_template, html_template = self.ensure_templates(job.templates_dir)

        task.status = "processing"
        task.started_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        task.log("开始处理文档", level="info")
        notify()

        work_file = job.work_dir / f"{task.download_stem}_processed.md"
        conversion_source = work_file

        try:
            mermaid_message = self._preprocess_mermaid(task, job, work_file, env)
            task.log(mermaid_message, level="info")
            notify()

            pdf_success = self._convert_pdf(conversion_source, job, task, minimal_template, env, notify)
            docx_success = self._convert_word(conversion_source, job, task, reference_doc, env, notify)
            html_success = self._convert_html(conversion_source, job, task, html_template, env, notify)

            if not any((pdf_success, docx_success, html_success)):
                task.status = "failed"
                task.error = "所有格式转换失败，请检查环境配置"
                task.log(task.error, level="error")
            else:
                task.status = "completed"
                task.finished_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
                task.log("转换完成", level="success")
        except Exception as exc:  # pylint: disable=broad-except
            task.status = "failed"
            task.error = str(exc)
            task.log(f"转换过程中出现异常: {exc}", level="error")
        finally:
            notify()
            if work_file.exists():
                work_file.unlink()

    def _preprocess_mermaid(self, task: FileTask, job: Job, output_file: Path, env: Dict[str, str]) -> str:
        source_path = task.source_path
        mermaid_dir = job.work_dir / "mermaid_images"

        task.log("检查并渲染 Mermaid 图表", level="info")

        env_path = env.get("PATH", "")
        mmdc_path = shutil.which("mmdc", path=env_path) or shutil.which("mmdc")

        if mmdc_path:
            task.log(f"检测到 Mermaid CLI: {mmdc_path}", level="info")
        else:
            task.log("未检测到 Mermaid CLI 可执行文件，尝试继续", level="warning")

        rendered, renderer_available = process_mermaid_blocks(
            str(source_path),
            str(output_file),
            "mermaid_images",
            config_path=str(mermaid_dir / "mermaid_config.json"),
            mmdc_path=mmdc_path,
        )

        if not renderer_available:
            return "未安装 Mermaid CLI (mmdc)，跳过渲染"
        if rendered:
            return f"已渲染 {rendered} 个 Mermaid 图表"
        return "未检测到 Mermaid 图表或已跳过"

    def _convert_pdf(
        self,
        source: Path,
        job: Job,
        task: FileTask,
        minimal_template: Path,
        env: Dict[str, str],
        notify: Callable[[], None],
    ) -> bool:
        task.log("开始转换 PDF", level="info")
        notify()
        output_path = job.outputs_dir / "pdf" / f"{task.download_stem}.pdf"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        commands = [
            [
                "pandoc",
                str(source),
                "-o",
                str(output_path),
                "--pdf-engine=xelatex",
                f"--template={minimal_template}",
                "--toc",
            ],
            [
                "pandoc",
                str(source),
                "-o",
                str(output_path),
                "--pdf-engine=xelatex",
                "-V",
                "CJKmainfont=Arial Unicode MS",
                "-V",
                "geometry:margin=2cm",
                "--toc",
            ],
            [
                "pandoc",
                str(source),
                "-o",
                str(output_path),
                "--pdf-engine=xelatex",
                "--toc",
            ],
        ]

        success = False
        for command in commands:
            command_success, _ = self._run_subprocess(command, env, job.work_dir)
            if command_success:
                success = True
                task.add_output("pdf", output_path)
                task.log("PDF 转换成功", level="success")
                notify()
                break
            task.log("尝试其它 PDF 转换策略", level="warning")
            notify()

        if not success and shutil.which("weasyprint"):
            weasy_html = job.work_dir / f"{task.download_stem}_temp.html"
            html_success, _ = self._run_subprocess(
                [
                    "pandoc",
                    str(source),
                    "-o",
                    str(weasy_html),
                    "--standalone",
                    "--self-contained",
                ],
                env,
                job.work_dir,
            )
            if html_success:
                pdf_success = self._convert_html_to_pdf(weasy_html, output_path, env)
                weasy_html.unlink(missing_ok=True)
                if pdf_success:
                    success = True
                    task.add_output("pdf", output_path)
                    task.log("通过 WeasyPrint 转换 PDF 成功", level="success")
                    notify()
                else:
                    task.log("WeasyPrint 转换失败", level="error")
                    notify()
            else:
                task.log("Pandoc HTML 生成失败，无法触发 WeasyPrint", level="error")
                notify()

        return success

    def _convert_html_to_pdf(self, html_path: Path, output_path: Path, env: Dict[str, str]) -> bool:
        command = ["weasyprint", str(html_path), str(output_path)]
        success, _ = self._run_subprocess(command, env, html_path.parent)
        return success

    def _convert_word(
        self,
        source: Path,
        job: Job,
        task: FileTask,
        reference_doc: Path | None,
        env: Dict[str, str],
        notify: Callable[[], None],
    ) -> bool:
        task.log("开始转换 Word", level="info")
        notify()

        output_path = job.outputs_dir / "word" / f"{task.download_stem}.docx"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        command = ["pandoc", str(source), "-o", str(output_path), "--toc", "--toc-depth=3"]
        if reference_doc:
            command.extend(["--reference-doc", str(reference_doc)])

        success, completed = self._run_subprocess(command, env, job.work_dir)
        if success:
            task.add_output("word", output_path)
            task.log("Word 转换成功", level="success")
        else:
            task.log("Word 转换失败", level="error")

        notify()
        return success

    def _convert_html(
        self,
        source: Path,
        job: Job,
        task: FileTask,
        html_template: Path,
        env: Dict[str, str],
        notify: Callable[[], None],
    ) -> bool:
        task.log("开始转换 HTML", level="info")
        notify()

        output_path = job.outputs_dir / "html" / f"{task.download_stem}.html"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        command = [
            "pandoc",
            str(source),
            "-o",
            str(output_path),
            f"--template={html_template}",
            "--standalone",
            "--self-contained",
            "--toc",
            "--toc-depth=3",
        ]

        success, _ = self._run_subprocess(command, env, job.work_dir)
        if not success:
            fallback_command = [
                "pandoc",
                str(source),
                "-o",
                str(output_path),
                "--standalone",
                "--self-contained",
                "--toc",
                "--toc-depth=3",
            ]
            success, _ = self._run_subprocess(fallback_command, env, job.work_dir)

        if success:
            try:
                inlined = embed_images_in_html(output_path.read_text(encoding="utf-8"), str(job.work_dir))
                output_path.write_text(inlined, encoding="utf-8")
            except Exception as exc:  # pylint: disable=broad-except
                task.log(f"HTML 图片内联失败，已保留原始引用: {exc}", level="warning")
            task.add_output("html", output_path)
            task.log("HTML 转换成功", level="success")
        else:
            task.log("HTML 转换失败", level="error")

        notify()
        return success

    def _run_subprocess(self, command: list[str], env: Dict[str, str], cwd: Path) -> Tuple[bool, subprocess.CompletedProcess[str]]:
        try:
            completed = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                env=env,
                cwd=cwd,
            )
            return True, completed
        except subprocess.CalledProcessError as exc:
            return False, exc
