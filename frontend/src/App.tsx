import React, { useCallback, useEffect, useRef, useState } from 'react';
import { createJob, fetchDiagnostics, subscribeJob } from './api';
import type { DiagnosticsResult, FileStatus, JobStatus } from './types';

const STATUS_LABELS: Record<FileStatus['status'], string> = {
  queued: '排队中',
  processing: '处理中',
  completed: '已完成',
  failed: '失败',
};

const STATUS_COLORS: Record<FileStatus['status'], string> = {
  queued: '#6c757d',
  processing: '#0d6efd',
  completed: '#198754',
  failed: '#dc3545',
};

function formatTimestamp(value?: string | null): string {
  if (!value) return '';
  return new Date(value).toLocaleString();
}

const ACCEPTED_EXT = ['.md', '.markdown'];

function isMarkdownFile(file: File): boolean {
  const lower = file.name.toLowerCase();
  return ACCEPTED_EXT.some((ext) => lower.endsWith(ext));
}

const DropZone: React.FC<{
  onFiles: (files: File[]) => void;
}> = ({ onFiles }) => {
  const handleDrop = useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      const items = Array.from(event.dataTransfer.files).filter(isMarkdownFile);
      if (items.length) {
        onFiles(items);
      }
    },
    [onFiles]
  );

  const handleChange = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      const files = event.target.files ? Array.from(event.target.files).filter(isMarkdownFile) : [];
      if (files.length) {
        onFiles(files);
      }
    },
    [onFiles]
  );

  return (
    <div
      className="dropzone"
      onDragOver={(event) => event.preventDefault()}
      onDrop={handleDrop}
    >
      <p>将 Markdown 文件拖拽到这里，或点击选择</p>
      <label className="dropzone-button">
        选择文件
        <input type="file" accept=".md,.markdown" multiple hidden onChange={handleChange} />
      </label>
    </div>
  );
};

const FileCard: React.FC<{ file: FileStatus; jobId: string; onPreview: (url: string) => void }>
 = ({ file, jobId, onPreview }) => {
  const htmlOutput = file.outputs.html;

  return (
    <div className="file-card">
      <header>
        <h4>{file.original_name}</h4>
        <span className="status" style={{ backgroundColor: STATUS_COLORS[file.status] }}>
          {STATUS_LABELS[file.status]}
        </span>
      </header>
      <div className="file-meta">
        {file.started_at && <span>开始：{formatTimestamp(file.started_at)}</span>}
        {file.finished_at && <span>结束：{formatTimestamp(file.finished_at)}</span>}
      </div>
      <p className="file-message">{file.message}</p>
      {file.error && <p className="file-error">{file.error}</p>}

      <div className="file-actions">
        {file.outputs.pdf && (
          <a className="action" href={file.outputs.pdf.download_url} target="_blank" rel="noreferrer">
            下载 PDF
          </a>
        )}
        {file.outputs.word && (
          <a className="action" href={file.outputs.word.download_url} target="_blank" rel="noreferrer">
            下载 Word
          </a>
        )}
        {htmlOutput && (
          <>
            <a className="action" href={htmlOutput.download_url} target="_blank" rel="noreferrer">
              下载 HTML
            </a>
            <button className="action" onClick={() => onPreview(htmlOutput.download_url)}>
              浏览器预览
            </button>
          </>
        )}
      </div>

      <details>
        <summary>转换日志</summary>
        <ul className="log-list">
          {file.logs.map((log, index) => (
            <li key={`${log.timestamp}-${index}`} className={`log log-${log.level}`}>
              <span className="log-time">{log.timestamp}</span>
              <span className="log-message">{log.message}</span>
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
};

const DiagnosticsPanel: React.FC<{ result: DiagnosticsResult | null; onRun: () => Promise<void>; running: boolean }>
 = ({ result, onRun, running }) => (
  <section className="diagnostics">
    <div className="diagnostics-header">
      <h3>环境自检</h3>
      <button onClick={onRun} disabled={running}>
        {running ? '检查中…' : '运行诊断脚本'}
      </button>
    </div>
    {result && (
      <div className="diagnostics-body">
        <p>退出码：{result.exit_code}</p>
        <h4>标准输出</h4>
        <pre>{result.stdout || '（无）'}</pre>
        <h4>错误输出</h4>
        <pre>{result.stderr || '（无）'}</pre>
      </div>
    )}
  </section>
);

const PreviewModal: React.FC<{ url: string; onClose: () => void }> = ({ url, onClose }) => (
  <div className="modal-backdrop" onClick={onClose}>
    <div className="modal" onClick={(event) => event.stopPropagation()}>
      <header>
        <h3>HTML 预览</h3>
        <button onClick={onClose}>关闭</button>
      </header>
      <iframe src={url} title="HTML Preview" />
    </div>
  </div>
);

const App: React.FC = () => {
  const [queuedFiles, setQueuedFiles] = useState<File[]>([]);
  const [jobs, setJobs] = useState<JobStatus[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [diagnostics, setDiagnostics] = useState<DiagnosticsResult | null>(null);
  const [diagnosticsRunning, setDiagnosticsRunning] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  const sourcesRef = useRef<Record<string, EventSource>>({});

  const attachStream = useCallback((jobId: string) => {
    if (sourcesRef.current[jobId]) {
      return;
    }

    const source = subscribeJob(jobId, (status) => {
      setJobs((prev) => {
        const next = prev.map((job) => (job.job_id === status.job_id ? status : job));
        if (!next.some((job) => job.job_id === status.job_id)) {
          next.unshift(status);
        }
        return [...next];
      });

      if (status.status === 'completed' || status.status === 'failed') {
        source.close();
        delete sourcesRef.current[jobId];
      }
    });

    source.onerror = () => {
      console.warn('状态流断开，将尝试重连');
      source.close();
      delete sourcesRef.current[jobId];
      setTimeout(() => attachStream(jobId), 3000);
    };

    sourcesRef.current[jobId] = source;
  }, []);

  const handleFiles = useCallback((files: File[]) => {
    const merged = [...queuedFiles, ...files];
    setQueuedFiles(merged);
    setMessage(`${merged.length} 个文件已就绪`);
    setError(null);
  }, [queuedFiles]);

  const handleSubmit = useCallback(async () => {
    if (!queuedFiles.length) {
      setError('请先选择至少一个 Markdown 文件');
      return;
    }

    setLoading(true);
    setMessage(null);
    setError(null);

    try {
      const job = await createJob(queuedFiles);
      setJobs((prev) => [job, ...prev.filter((item) => item.job_id !== job.job_id)]);
      attachStream(job.job_id);
      setQueuedFiles([]);
      setMessage('任务已创建，正在处理');
    } catch (err) {
      console.error(err);
      setError(err instanceof Error ? err.message : '创建任务失败');
    } finally {
      setLoading(false);
    }
  }, [queuedFiles, attachStream]);

  const runDiagnostics = useCallback(async () => {
    setDiagnosticsRunning(true);
    try {
      const result = await fetchDiagnostics();
      setDiagnostics(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : '诊断失败');
    } finally {
      setDiagnosticsRunning(false);
    }
  }, []);

  useEffect(() => {
    return () => {
      Object.values(sourcesRef.current).forEach((source) => source.close());
      sourcesRef.current = {};
    };
  }, []);

  return (
    <div className="app-container">
      <header className="app-header">
        <div>
          <h1>Markdown 批量转换中心</h1>
          <p>使用 Pandoc / XeLaTeX / WeasyPrint 生成 PDF、Word、HTML，并保留 fangangeshi1111.css 样式。</p>
        </div>
        <div className="header-actions">
          <button className="primary" onClick={handleSubmit} disabled={loading || !queuedFiles.length}>
            {loading ? '转换中…' : '开始转换'}
          </button>
          <span className="queued-count">已选择：{queuedFiles.length} 个文件</span>
        </div>
      </header>

      <DropZone onFiles={handleFiles} />

      {(message || error) && (
        <div className={`flash ${error ? 'flash-error' : 'flash-info'}`}>
          {error || message}
        </div>
      )}

      <section className="jobs">
        {jobs.map((job) => (
          <article key={job.job_id} className="job-card">
            <header>
              <h3>任务 {job.job_id.slice(0, 8)}</h3>
              <span className={`job-status job-${job.status}`}>{job.status.toUpperCase()}</span>
            </header>
            <p className="job-meta">创建时间：{formatTimestamp(job.created_at)}</p>
            <div className="file-grid">
              {job.files.map((file) => (
                <FileCard key={file.file_id} file={file} jobId={job.job_id} onPreview={setPreviewUrl} />
              ))}
            </div>
          </article>
        ))}

        {!jobs.length && <p className="empty">尚未创建任务，拖拽或选择 Markdown 文件开始吧。</p>}
      </section>

      <DiagnosticsPanel result={diagnostics} onRun={runDiagnostics} running={diagnosticsRunning} />

      {previewUrl && <PreviewModal url={previewUrl} onClose={() => setPreviewUrl(null)} />}
    </div>
  );
};

export default App;
