export type FileFormat = 'pdf' | 'word' | 'html';

export interface LogEntry {
  timestamp: string;
  level: 'info' | 'warning' | 'error' | 'success' | string;
  message: string;
}

export interface FileOutput {
  path: string;
  download_url: string;
}

export interface FileStatus {
  file_id: string;
  original_name: string;
  safe_name: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  message: string;
  error?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
  logs: LogEntry[];
  outputs: Partial<Record<FileFormat, FileOutput>>;
}

export interface JobStatus {
  job_id: string;
  created_at: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  files: FileStatus[];
}

export interface DiagnosticsResult {
  exit_code: number;
  stdout: string;
  stderr: string;
}
