import { DiagnosticsResult, JobStatus } from './types';

export async function createJob(files: File[]): Promise<JobStatus> {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));

  const response = await fetch('/jobs', {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || '创建任务失败');
  }

  return (await response.json()) as JobStatus;
}

export function subscribeJob(jobId: string, onMessage: (status: JobStatus) => void): EventSource {
  const source = new EventSource(`/jobs/${jobId}/stream`);
  source.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data) as JobStatus;
      onMessage(payload);
    } catch (error) {
      console.error('无法解析任务状态', error);
    }
  };
  return source;
}

export async function fetchDiagnostics(): Promise<DiagnosticsResult> {
  const response = await fetch('/diagnostics/pdf');
  if (!response.ok) {
    throw new Error('无法获取诊断信息');
  }
  return (await response.json()) as DiagnosticsResult;
}
