export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(errorText || `请求失败：${response.status}`);
  }

  return (await response.json()) as T;
}

export type Workspace = {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
};

export type Task = {
  id: string;
  workspace_id: string | null;
  task_type: string;
  status: string;
  input_json: string;
  result_json: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export type ImportResponse = {
  entity_id: string;
  task: Task;
};

export type Paper = {
  id: string;
  workspace_id: string;
  title: string;
  file_path: string;
  status: string;
  parser: string | null;
  page_count: number | null;
  created_at: string;
  updated_at: string;
};

export type PaperChunk = {
  id: string;
  paper_id: string;
  section_id: string | null;
  page: number;
  chunk_index: number;
  text: string;
  char_start: number | null;
  char_end: number | null;
  token_count: number | null;
};

export type Repo = {
  id: string;
  workspace_id: string;
  name: string;
  root_path: string;
  source_type: string;
  source_url: string | null;
  default_branch: string | null;
  commit_hash: string | null;
  status: string;
  created_at: string;
  updated_at: string;
};

export type RepoFileNode = {
  path: string;
  name: string;
  kind: string;
};

export type CodeSymbol = {
  id: string;
  repo_id: string;
  file_id: string;
  parent_symbol_id: string | null;
  name: string;
  qualified_name: string | null;
  kind: string;
  start_line: number;
  end_line: number;
  signature: string | null;
  order_index: number;
};

export type RepoFileContent = {
  repo_id: string;
  path: string;
  language: string;
  content: string;
  line_count: number;
};

export type OutlineNode = {
  id: string;
  workspace_id: string;
  parent_id: string | null;
  node_type: string;
  title: string;
  summary: string;
  order_index: number;
  reference_json: string;
  created_at: string;
};

export type Note = {
  id: string;
  workspace_id: string;
  title: string | null;
  content: string;
  symbol_id: string | null;
  concept_tags_json: string;
  linked_ref_json: string;
  created_at: string;
  updated_at: string;
};

export type LearningEvent = {
  id: string;
  workspace_id: string;
  event_type: string;
  actor: string;
  symbol_id: string | null;
  concept_tags_json: string;
  payload_json: string;
  created_at: string;
};

export type ExplanationResponse = {
  explanation_id: string;
  summary: string;
  detailed_explanation: string;
  references: Array<{ kind: string; id: string }>;
  linked_paper_chunks: Array<{
    id: string;
    paper_id: string;
    page: number;
    text_preview: string;
  }>;
  code_location: {
    repo_id: string;
    file_path: string;
    start_line: number;
    end_line: number;
    symbol_id: string | null;
  };
  suggested_questions: string[];
};

export type Quiz = {
  quiz_id: string;
  quiz_type: string;
  prompt: string;
  hints: string[];
};

export type QuizCheckResult = {
  attempt_id: string;
  score: number;
  feedback: string;
};

export function getHealth(): Promise<{ message: string }> {
  return request("/api/health");
}

export function listWorkspaces(): Promise<Workspace[]> {
  return request("/api/workspaces");
}

export function createWorkspace(payload: {
  name: string;
  description?: string;
}): Promise<Workspace> {
  return request("/api/workspaces", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function importPaper(
  workspaceId: string,
  payload: {
    file_path: string;
    title?: string;
  },
): Promise<ImportResponse> {
  return request(`/api/workspaces/${workspaceId}/papers/import`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function importLocalRepo(
  workspaceId: string,
  payload: {
    root_path: string;
    name?: string;
  },
): Promise<ImportResponse> {
  return request(`/api/workspaces/${workspaceId}/repos/import-local`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listPapers(workspaceId: string): Promise<Paper[]> {
  return request(`/api/workspaces/${workspaceId}/papers`);
}

export function listPaperChunks(workspaceId: string): Promise<PaperChunk[]> {
  return request(`/api/workspaces/${workspaceId}/paper-chunks`);
}

export function listRepos(workspaceId: string): Promise<Repo[]> {
  return request(`/api/workspaces/${workspaceId}/repos`);
}

export function buildOutline(workspaceId: string): Promise<OutlineNode[]> {
  return request(`/api/workspaces/${workspaceId}/build-outline`, {
    method: "POST",
  });
}

export function getOutline(workspaceId: string): Promise<OutlineNode[]> {
  return request(`/api/workspaces/${workspaceId}/outline`);
}

export function getRepoTree(repoId: string): Promise<RepoFileNode[]> {
  return request(`/api/repos/${repoId}/tree`);
}

export function getRepoFileContent(
  repoId: string,
  path: string,
): Promise<RepoFileContent> {
  return request(`/api/repos/${repoId}/file-content?path=${encodeURIComponent(path)}`);
}

export function getRepoSymbols(repoId: string, path: string): Promise<CodeSymbol[]> {
  return request(`/api/repos/${repoId}/symbols?path=${encodeURIComponent(path)}`);
}

export function explainSelection(payload: {
  workspace_id: string;
  repo_id: string;
  file_path: string;
  start_line: number;
  end_line: number;
  user_question?: string;
}): Promise<ExplanationResponse> {
  return request("/api/tutor/explain-selection", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function generateQuiz(payload: {
  workspace_id: string;
  explanation_id: string;
}): Promise<Quiz> {
  return request("/api/tutor/generate-quiz", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function checkQuizAnswer(payload: {
  workspace_id: string;
  quiz_id: string;
  answer_text: string;
}): Promise<QuizCheckResult> {
  return request("/api/tutor/check-answer", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createNote(payload: {
  workspace_id: string;
  title?: string;
  content: string;
  symbol_id?: string;
  concept_tags?: string[];
  linked_ref_json?: string;
}): Promise<Note> {
  return request("/api/notes", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listNotes(workspaceId: string): Promise<Note[]> {
  return request(`/api/workspaces/${workspaceId}/notes`);
}

export function listFilteredNotes(
  workspaceId: string,
  filters?: { symbol_id?: string; concept?: string },
): Promise<Note[]> {
  const params = new URLSearchParams();
  if (filters?.symbol_id) {
    params.set("symbol_id", filters.symbol_id);
  }
  if (filters?.concept) {
    params.set("concept", filters.concept);
  }
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return request(`/api/workspaces/${workspaceId}/notes${suffix}`);
}

export function listHistory(workspaceId: string): Promise<LearningEvent[]> {
  return request(`/api/workspaces/${workspaceId}/history`);
}

export function listFilteredHistory(
  workspaceId: string,
  filters?: { symbol_id?: string; concept?: string },
): Promise<LearningEvent[]> {
  const params = new URLSearchParams();
  if (filters?.symbol_id) {
    params.set("symbol_id", filters.symbol_id);
  }
  if (filters?.concept) {
    params.set("concept", filters.concept);
  }
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return request(`/api/workspaces/${workspaceId}/history${suffix}`);
}
