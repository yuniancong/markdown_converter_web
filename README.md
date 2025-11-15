# Markdown 批量转换中心使用说明

本说明介绍如何在本地启动基于 FastAPI + React 的 Markdown 批量转换系统，并利用已有的 Pandoc / XeLaTeX / WeasyPrint 流程生成 PDF、Word、HTML 文档。

## 1. 环境准备

1. **依赖工具**（需已安装并可在 PATH 中找到）：
   - [Pandoc](https://pandoc.org/)
   - XeLaTeX（例如安装 MacTeX / BasicTeX 并将 `/Library/TeX/texbin` 加入 PATH）
   - 可选：WeasyPrint、Mermaid CLI (`mmdc`)，若缺失系统会自动跳过对应功能
2. **Python 3.9+**：推荐通过 `python3 -m venv` 创建虚拟环境。
3. **Node.js 18+ / npm**：用于前端开发与构建。

项目结构概览：

```
.
├─ backend/            # FastAPI 服务源码
├─ frontend/           # React + Vite 前端
├─ converted_files_ultimate/  # 转换结果（运行时生成）
├─ create_working_template.py
├─ html_exporter.py
├─ enhanced_mermaid_processor.py
└─ ultimate_converter.sh       # 原命令行脚本（可作参考）
```

## 2. 一键启动（推荐）

项目根目录新增了 `start_app.py`，会自动按正确路径启动 FastAPI 与 Vite，并在准备就绪后打开浏览器。运行方式：

```bash
cd /Users/yuniancong/Desktop/试验    # 或者项目所在的新位置
python3 start_app.py
```

脚本基于自身位置动态解析项目根目录，因此即使将整个仓库移动到其它路径，也无需修改配置。按 `Ctrl+C` 可同时停止前后端服务。

> 仍需提前完成后文“环境准备”中的依赖安装；脚本不会自动安装缺失的 Python 包或 npm 包。

## 3. 后端服务启动

1. 进入项目根目录（例如 `cd /Users/yuniancong/Desktop/试验`）。
2. 建议创建虚拟环境：
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows PowerShell 可使用 .venv\Scripts\Activate.ps1
   ```
3. 安装依赖：
   ```bash
   pip install -r backend/requirements.txt
   ```
4. 启动 FastAPI 服务（默认端口 8000）：
   ```bash
   uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

启动后端后，可访问如下接口验证：
- `GET http://localhost:8000/diagnostics/pdf`：运行 LaTeX 环境自检脚本
- `GET http://localhost:8000/assets/fangangeshi1111.css`：获取共享样式

## 4. 前端界面启动

1. 进入前端目录：
   ```bash
   cd frontend
   ```
2. 安装依赖：
   ```bash
   npm install
   ```
3. 启动开发服务器（默认端口 5173）：
   ```bash
   npm run dev
   ```
   Vite 配置已将 `/jobs`、`/diagnostics`、`/assets` 代理到 `http://localhost:8000`，确保前端可与后端通信。

若需构建生产版本，可执行：
```bash
npm run build
npm run preview    # 可本地预览打包结果
```
输出将位于 `frontend/dist/`；可结合 Nginx/静态资源托管或在 FastAPI 中挂载。

## 5. 使用流程

1. 打开浏览器，访问 `http://localhost:5173`。
2. 将一个或多个 Markdown (`.md`/`.markdown`) 文件拖入页面或通过“选择文件”按钮上传。
3. 点击“开始转换”，前端会创建转换任务并通过 Server-Sent Events 实时显示状态：
   - 阶段日志包含 Mermaid 预处理、PDF/Word/HTML 各自的成功/失败信息；
   - 任务完成后可下载各格式文件，或在浏览器中直接预览 HTML。
4. 点击“环境自检”按钮可运行 `diagnose_pdf_detailed.sh`，方便排查 XeLaTeX 字体 / PATH 等问题。

转换结果与中间产物存放位置：
```
converted_files_ultimate/
└─ jobs/
   └─ <job_id>/
      ├─ outputs/
      │  ├─ pdf/
      │  ├─ word/
      │  └─ html/
      ├─ source/            # 上传的原始 Markdown 文件
      ├─ work/              # Mermaid 图片、临时 Markdown
      └─ templates/         # 当次任务使用的 Pandoc 模板
```

## 6. 常见问题

- **未安装 `mmdc`**：后端会记录提示并跳过 Mermaid 渲染，保留原始代码块。
- **PDF 失败**：系统会依次尝试不同 Pandoc 参数；若全部失败且安装了 WeasyPrint，会尝试 HTML→PDF 链路。可查看日志了解具体失败原因。
- **端口占用**：如 `8000` 或 `5173` 已被占用，可调整 `uvicorn` 或 `npm run dev` 启动参数，并同步更新 Vite 代理配置。
- **清理旧任务**：当前实现保留所有任务记录与文件，可按需在 `converted_files_ultimate/jobs/` 中手动删除。

## 7. 仍可继续使用的命令行脚本

原有的 `./ultimate_converter.sh` 仍可在项目根目录手动执行，对当前目录下所有 Markdown 文档进行批量转换。新后端模块与前端界面则提供更细粒度的交互体验。

祝使用顺利！
