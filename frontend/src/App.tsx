
import { FormEvent, MouseEvent, useEffect, useMemo, useState } from "react";

import {
  API_BASE_URL,
  Quiz,
  QuizCheckResult,
  CodeSymbol,
  ExplanationResponse,
  ImportResponse,
  LearningEvent,
  Note,
  OutlineNode,
  Paper,
  PaperChunk,
  Repo,
  RepoFileContent,
  RepoFileNode,
  Workspace,
  buildOutline,
  checkQuizAnswer,
  createNote,
  createWorkspace,
  explainSelection,
  generateQuiz,
  getHealth,
  getOutline,
  getRepoFileContent,
  getRepoSymbols,
  getRepoTree,
  importLocalRepo,
  importPaper,
  listFilteredHistory,
  listFilteredNotes,
  listHistory,
  listNotes,
  listPaperChunks,
  listPapers,
  listRepos,
  listWorkspaces,
} from "./lib/api";
import "./styles.css";

type ImportStatus = {
  label: string;
  value: string;
} | null;

const roadmapItems = [
  "导入一篇论文和一个本地 Python 仓库到同一个学习空间。",
  "先生成阅读大纲，确定正确的阅读顺序，再进入细读。",
  "打开文件，选择代码行区间，追问这段代码为什么存在。",
  "用 AI 追问暴露真正的理解断点，而不是盲目反复重读。",
];

function formatImportResult(label: string, result: ImportResponse): ImportStatus {
  return {
    label,
    value: `${result.entity_id} | task ${result.task.id} | ${result.task.status}`,
  };
}

function parseStringArray(raw: string): string[] {
  try {
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((item): item is string => typeof item === "string") : [];
  } catch {
    return [];
  }
}

export default function App() {
  const [health, setHealth] = useState("检查中");
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState("");
  const [papers, setPapers] = useState<Paper[]>([]);
  const [paperChunks, setPaperChunks] = useState<PaperChunk[]>([]);
  const [repos, setRepos] = useState<Repo[]>([]);
  const [outlineNodes, setOutlineNodes] = useState<OutlineNode[]>([]);
  const [repoTree, setRepoTree] = useState<RepoFileNode[]>([]);
  const [symbols, setSymbols] = useState<CodeSymbol[]>([]);
  const [fileContent, setFileContent] = useState<RepoFileContent | null>(null);
  const [notes, setNotes] = useState<Note[]>([]);
  const [history, setHistory] = useState<LearningEvent[]>([]);
  const [selectedRepoId, setSelectedRepoId] = useState("");
  const [selectedFilePath, setSelectedFilePath] = useState("");
  const [workspaceName, setWorkspaceName] = useState("Transformer 阅读实验室");
  const [workspaceDescription, setWorkspaceDescription] = useState(
    "围绕一篇论文、一个仓库和反复卡住理解的概念进行追踪。",
  );
  const [paperPath, setPaperPath] = useState("");
  const [paperTitle, setPaperTitle] = useState("");
  const [repoPath, setRepoPath] = useState("");
  const [repoName, setRepoName] = useState("");
  const [startLine, setStartLine] = useState("1");
  const [endLine, setEndLine] = useState("12");
  const [userQuestion, setUserQuestion] = useState(
    "这段代码在整体流程里为什么是必要的？",
  );
  const [importStatus, setImportStatus] = useState<ImportStatus>(null);
  const [explanation, setExplanation] = useState<ExplanationResponse | null>(null);
  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [filterSymbolId, setFilterSymbolId] = useState("");
  const [filterConcept, setFilterConcept] = useState("");
  const [noteConcepts, setNoteConcepts] = useState("");
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [quizAnswer, setQuizAnswer] = useState("");
  const [quizResult, setQuizResult] = useState<QuizCheckResult | null>(null);
  const [error, setError] = useState("");

  const selectedWorkspace = useMemo(
    () => workspaces.find((item) => item.id === selectedWorkspaceId) ?? null,
    [selectedWorkspaceId, workspaces],
  );

  const selectedRepo = useMemo(
    () => repos.find((item) => item.id === selectedRepoId) ?? null,
    [repos, selectedRepoId],
  );

  const fileLines = useMemo(() => fileContent?.content.split("\n") ?? [], [fileContent]);

  useEffect(() => {
    void getHealth()
      .then((result) => setHealth(result.message))
      .catch(() => setHealth("离线"));
  }, []);

  useEffect(() => {
    void refreshWorkspaces();
  }, []);

  useEffect(() => {
    if (!selectedWorkspaceId) {
      setPapers([]);
      setPaperChunks([]);
      setRepos([]);
      setOutlineNodes([]);
      setRepoTree([]);
      setSymbols([]);
      setNotes([]);
      setHistory([]);
      setSelectedRepoId("");
      setSelectedFilePath("");
      setFileContent(null);
      setExplanation(null);
      setQuiz(null);
      setQuizAnswer("");
      setQuizResult(null);
      return;
    }
    void refreshWorkspaceContext(selectedWorkspaceId);
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (!selectedWorkspaceId) {
      return;
    }
    void loadFilteredLearningArtifacts(selectedWorkspaceId);
  }, [selectedWorkspaceId, filterSymbolId, filterConcept]);

  useEffect(() => {
    if (!selectedRepoId) {
      setRepoTree([]);
      return;
    }
    void loadRepoTree(selectedRepoId);
  }, [selectedRepoId]);

  useEffect(() => {
    if (!selectedRepoId || !selectedFilePath) {
      setFileContent(null);
      return;
    }
    void loadFile(selectedRepoId, selectedFilePath);
  }, [selectedRepoId, selectedFilePath]);

  useEffect(() => {
    if (!filterSymbolId) {
      return;
    }
    if (!symbols.some((symbol) => symbol.id === filterSymbolId)) {
      setFilterSymbolId("");
    }
  }, [symbols, filterSymbolId]);

  async function refreshWorkspaces() {
    try {
      const next = await listWorkspaces();
      setWorkspaces(next);
      if (!selectedWorkspaceId && next.length > 0) {
        setSelectedWorkspaceId(next[0].id);
      }
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function refreshWorkspaceContext(workspaceId: string) {
    try {
      const [nextPapers, nextPaperChunks, nextRepos, nextOutline] = await Promise.all([
        listPapers(workspaceId),
        listPaperChunks(workspaceId),
        listRepos(workspaceId),
        getOutline(workspaceId),
      ]);
      setPapers(nextPapers);
      setPaperChunks(nextPaperChunks);
      setRepos(nextRepos);
      setOutlineNodes(nextOutline);
      setSelectedFilePath("");
      setFileContent(null);
      setSymbols([]);
      setExplanation(null);
      setQuiz(null);
      setQuizAnswer("");
      setQuizResult(null);
      if (nextRepos.length > 0) {
        const repoId = selectedRepoId && nextRepos.some((repo) => repo.id === selectedRepoId)
          ? selectedRepoId
          : nextRepos[0].id;
        setSelectedRepoId(repoId);
      } else {
        setSelectedRepoId("");
      }
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function loadFilteredLearningArtifacts(workspaceId: string) {
    try {
      const filters = {
        symbol_id: filterSymbolId || undefined,
        concept: filterConcept.trim() || undefined,
      };
      const [nextNotes, nextHistory] = await Promise.all([
        listFilteredNotes(workspaceId, filters),
        listFilteredHistory(workspaceId, filters),
      ]);
      setNotes(nextNotes);
      setHistory(nextHistory);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function loadRepoTree(repoId: string) {
    try {
      const nextTree = await getRepoTree(repoId);
      setRepoTree(nextTree);
      if (!selectedFilePath && nextTree.length > 0) {
        setSelectedFilePath(nextTree[0].path);
      }
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function loadFile(repoId: string, path: string) {
    try {
      const nextFile = await getRepoFileContent(repoId, path);
      const nextSymbols = await getRepoSymbols(repoId, path);
      setFileContent(nextFile);
      setSymbols(nextSymbols);
      setStartLine("1");
      setEndLine(String(Math.min(12, Math.max(1, nextFile.line_count))));
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }
  function handleLineClick(lineNumber: number, event: MouseEvent<HTMLButtonElement>) {
    if (event.shiftKey) {
      const anchor = Number(startLine) || lineNumber;
      setStartLine(String(Math.min(anchor, lineNumber)));
      setEndLine(String(Math.max(anchor, lineNumber)));
      return;
    }
    setStartLine(String(lineNumber));
    setEndLine(String(lineNumber));
  }

  function isLineSelected(lineNumber: number): boolean {
    const start = Number(startLine);
    const end = Number(endLine);
    if (Number.isNaN(start) || Number.isNaN(end)) {
      return false;
    }
    return lineNumber >= Math.min(start, end) && lineNumber <= Math.max(start, end);
  }

  async function handleCreateWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const workspace = await createWorkspace({
        name: workspaceName,
        description: workspaceDescription,
      });
      setWorkspaces((current) => [workspace, ...current]);
      setSelectedWorkspaceId(workspace.id);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleImportPaper(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspaceId) {
      setError("请先创建或选择一个工作空间，再执行导入。");
      return;
    }
    try {
      const result = await importPaper(selectedWorkspaceId, {
        file_path: paperPath,
        title: paperTitle || undefined,
      });
      setImportStatus(formatImportResult("论文", result));
      setPaperPath("");
      setPaperTitle("");
      await refreshWorkspaceContext(selectedWorkspaceId);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleImportRepo(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspaceId) {
      setError("请先创建或选择一个工作空间，再执行导入。");
      return;
    }
    try {
      const result = await importLocalRepo(selectedWorkspaceId, {
        root_path: repoPath,
        name: repoName || undefined,
      });
      setImportStatus(formatImportResult("仓库", result));
      setRepoPath("");
      setRepoName("");
      await refreshWorkspaceContext(selectedWorkspaceId);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleBuildOutline() {
    if (!selectedWorkspaceId) {
      setError("请先选择一个工作空间。");
      return;
    }
    try {
      const nextOutline = await buildOutline(selectedWorkspaceId);
      setOutlineNodes(nextOutline);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleExplain(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspaceId || !selectedRepoId || !selectedFilePath) {
      setError("请先导入仓库并打开文件，再请求讲解。");
      return;
    }
    try {
      const nextExplanation = await explainSelection({
        workspace_id: selectedWorkspaceId,
        repo_id: selectedRepoId,
        file_path: selectedFilePath,
        start_line: Number(startLine),
        end_line: Number(endLine),
        user_question: userQuestion || undefined,
      });
      setExplanation(nextExplanation);
      setQuiz(null);
      setQuizAnswer("");
      setQuizResult(null);
      await loadFilteredLearningArtifacts(selectedWorkspaceId);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleSaveNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspaceId || !noteContent.trim()) {
      setError("请先选择工作空间并输入笔记内容。");
      return;
    }
    try {
      await createNote({
        workspace_id: selectedWorkspaceId,
        title: noteTitle || undefined,
        content: noteContent,
        symbol_id: filterSymbolId || explanation?.code_location.symbol_id || undefined,
        concept_tags: noteConcepts
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
        linked_ref_json: JSON.stringify({
          kind: "code_span",
          repo_id: selectedRepoId || null,
          file_path: selectedFilePath || null,
          start_line: Number(startLine),
          end_line: Number(endLine),
          explanation_id: explanation?.explanation_id ?? null,
        }),
      });
      setNoteTitle("");
      setNoteContent("");
      setNoteConcepts("");
      await loadFilteredLearningArtifacts(selectedWorkspaceId);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleGenerateQuiz() {
    if (!selectedWorkspaceId || !explanation) {
      setError("请先生成一次讲解。");
      return;
    }
    try {
      const nextQuiz = await generateQuiz({
        workspace_id: selectedWorkspaceId,
        explanation_id: explanation.explanation_id,
      });
      setQuiz(nextQuiz);
      setQuizAnswer("");
      setQuizResult(null);
      await loadFilteredLearningArtifacts(selectedWorkspaceId);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  async function handleCheckQuiz(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspaceId || !quiz || !quizAnswer.trim()) {
      setError("请先生成测验并填写答案。");
      return;
    }
    try {
      const result = await checkQuizAnswer({
        workspace_id: selectedWorkspaceId,
        quiz_id: quiz.quiz_id,
        answer_text: quizAnswer,
      });
      setQuizResult(result);
      await loadFilteredLearningArtifacts(selectedWorkspaceId);
    } catch (requestError) {
      setError((requestError as Error).message);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">MetaCode</p>
          <h1>学习工作台</h1>
        </div>
        <div className="status-strip">
          <span>接口状态：{health}</span>
          <span>{API_BASE_URL}</span>
        </div>
      </header>

      <main className="layout wide-layout">
        <aside className="panel left-panel">
          <section>
            <p className="section-label">V1 重点</p>
            <ul className="roadmap-list">
              {roadmapItems.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>

          <section>
            <div className="section-row">
              <p className="section-label">工作空间</p>
              <button type="button" className="ghost-button" onClick={() => void refreshWorkspaces()}>
                刷新
              </button>
            </div>
            <div className="workspace-list">
              {workspaces.length === 0 ? (
                <p className="muted">还没有工作空间。</p>
              ) : (
                workspaces.map((workspace) => (
                  <button
                    key={workspace.id}
                    className={
                      workspace.id === selectedWorkspaceId
                        ? "workspace-card active"
                        : "workspace-card"
                    }
                    onClick={() => setSelectedWorkspaceId(workspace.id)}
                    type="button"
                  >
                    <strong>{workspace.name}</strong>
                    <span>{workspace.id}</span>
                  </button>
                ))
              )}
            </div>
          </section>

          <section>
            <div className="section-row">
              <p className="section-label">阅读大纲</p>
              <button type="button" className="ghost-button" onClick={handleBuildOutline}>
                生成
              </button>
            </div>
            <div className="outline-list">
              {outlineNodes.length === 0 ? (
                <p className="muted">还没有大纲。</p>
              ) : (
                outlineNodes.map((node) => (
                  <div key={node.id} className={node.parent_id ? "outline-node child" : "outline-node"}>
                    <strong>{node.title}</strong>
                    <p>{node.summary}</p>
                  </div>
                ))
              )}
            </div>
          </section>
        </aside>

        <section className="panel center-panel">
          <section className="hero-card">
            <p className="section-label">当前工作空间</p>
            {selectedWorkspace ? (
              <>
                <h2>{selectedWorkspace.name}</h2>
                <p>{selectedWorkspace.description || "还没有描述。"}</p>
                <div className="meta-row">
                  <span>{selectedWorkspace.id}</span>
                  <span>{papers.length} 篇论文</span>
                  <span>{paperChunks.length} 个论文片段</span>
                  <span>{repos.length} 个仓库</span>
                </div>
              </>
            ) : (
              <>
                <h2>创建第一个工作空间</h2>
                <p>先从一篇论文和一个仓库开始，让阅读地图保持具体。</p>
              </>
            )}
          </section>

          <section className="form-card">
            <p className="section-label">创建工作空间</p>
            <form onSubmit={handleCreateWorkspace}>
              <label>
                名称
                <input
                  value={workspaceName}
                  onChange={(event) => setWorkspaceName(event.target.value)}
                  placeholder="Transformer 阅读实验室"
                />
              </label>
              <label>
                描述
                <textarea
                  value={workspaceDescription}
                  onChange={(event) => setWorkspaceDescription(event.target.value)}
                  rows={3}
                />
              </label>
              <button type="submit">创建工作空间</button>
            </form>
          </section>

          <section className="code-card">
            <div className="section-row">
              <p className="section-label">仓库浏览器</p>
              <span className="muted">{selectedRepo ? selectedRepo.name : "尚未选择仓库"}</span>
            </div>
            <div className="repo-browser">
              <div className="repo-column">
                <p className="subtle-label">仓库</p>
                <div className="repo-list">
                  {repos.length === 0 ? (
                    <p className="muted">先导入一个仓库开始。</p>
                  ) : (
                    repos.map((repo) => (
                      <button
                        key={repo.id}
                        type="button"
                        className={repo.id === selectedRepoId ? "workspace-card active" : "workspace-card"}
                        onClick={() => {
                          setSelectedRepoId(repo.id);
                          setSelectedFilePath("");
                          setExplanation(null);
                        }}
                      >
                        <strong>{repo.name}</strong>
                        <span>{repo.status}</span>
                      </button>
                    ))
                  )}
                </div>
                <p className="subtle-label">文件</p>
                <div className="file-list">
                  {repoTree.length === 0 ? (
                    <p className="muted">还没有已索引的文件。</p>
                  ) : (
                    repoTree.map((node) => (
                      <button
                        key={node.path}
                        type="button"
                        className={node.path === selectedFilePath ? "file-button active" : "file-button"}
                          onClick={() => {
                            setSelectedFilePath(node.path);
                            setExplanation(null);
                            setQuiz(null);
                            setQuizAnswer("");
                            setQuizResult(null);
                          }}
                      >
                        {node.path}
                      </button>
                    ))
                  )}
                </div>
                <p className="subtle-label">符号</p>
                <div className="symbol-list">
                  {symbols.length === 0 ? (
                    <p className="muted">打开一个文件来查看函数和类。</p>
                  ) : (
                    symbols.map((symbol) => (
                      <button
                        key={symbol.id}
                        type="button"
                        className="symbol-button"
                        onClick={() => {
                          setFilterSymbolId(symbol.id);
                          setStartLine(String(symbol.start_line));
                          setEndLine(String(symbol.end_line));
                        }}
                      >
                        <strong>{symbol.qualified_name ?? symbol.name}</strong>
                        <span>
                          {symbol.kind} | {symbol.start_line}-{symbol.end_line}
                        </span>
                      </button>
                    ))
                  )}
                </div>
              </div>

              <div className="code-column">
                <div className="section-row">
                  <p className="subtle-label">当前文件</p>
                  <span className="muted">
                    {fileContent?.path ?? "尚未打开文件"} | 第 {startLine}-{endLine} 行
                  </span>
                </div>
                <div className="code-view">
                  {fileContent ? (
                    fileLines.map((line, index) => {
                      const lineNumber = index + 1;
                      return (
                        <button
                          key={`${fileContent.path}:${lineNumber}`}
                          type="button"
                          className={isLineSelected(lineNumber) ? "code-line selected" : "code-line"}
                          onClick={(event) => handleLineClick(lineNumber, event)}
                        >
                          <span className="code-line-number">{lineNumber}</span>
                          <span className="code-line-text">{line || " "}</span>
                        </button>
                      );
                    })
                  ) : (
                    <div className="code-empty">请先导入仓库并打开文件。</div>
                  )}
                </div>
              </div>
            </div>
          </section>
        </section>

        <aside className="panel right-panel">
          <section className="form-card">
            <p className="section-label">导入论文 PDF</p>
            <form onSubmit={handleImportPaper}>
              <label>
                PDF 路径
                <input
                  value={paperPath}
                  onChange={(event) => setPaperPath(event.target.value)}
                  placeholder="D:\\papers\\attention_is_all_you_need.pdf"
                />
              </label>
              <label>
                可选标题
                <input
                  value={paperTitle}
                  onChange={(event) => setPaperTitle(event.target.value)}
                  placeholder="Attention Is All You Need"
                />
              </label>
              <button type="submit">导入论文</button>
            </form>
          </section>

          <section className="form-card">
            <p className="section-label">导入本地仓库</p>
            <form onSubmit={handleImportRepo}>
              <label>
                仓库路径
                <input
                  value={repoPath}
                  onChange={(event) => setRepoPath(event.target.value)}
                  placeholder="D:\\python\\gpugpugpu\\transformers"
                />
              </label>
              <label>
                可选名称
                <input
                  value={repoName}
                  onChange={(event) => setRepoName(event.target.value)}
                  placeholder="transformers"
                />
              </label>
              <button type="submit">导入仓库</button>
            </form>
          </section>

          <section className="status-card">
            <p className="section-label">已导入论文</p>
            {papers.length === 0 ? (
              <p className="muted">还没有论文。</p>
            ) : (
              papers.map((paper) => (
                <div key={paper.id} className="item-card">
                  <strong>{paper.title}</strong>
                  <p>{paper.status}</p>
                </div>
              ))
            )}
          </section>

          <section className="status-card">
            <p className="section-label">论文上下文</p>
            {paperChunks.length === 0 ? (
              <p className="muted">还没有提取出的论文片段。</p>
            ) : (
              paperChunks.slice(0, 3).map((chunk) => (
                <div key={chunk.id} className="item-card">
                  <strong>第 {chunk.page} 页</strong>
                  <p>{chunk.text.slice(0, 180)}{chunk.text.length > 180 ? "..." : ""}</p>
                </div>
              ))
            )}
          </section>
          <section className="form-card">
            <p className="section-label">筛选学习轨迹</p>
            <form>
              <label>
                符号
                <select
                  value={filterSymbolId}
                  onChange={(event) => setFilterSymbolId(event.target.value)}
                >
                  <option value="">全部符号</option>
                  {symbols.map((symbol) => (
                    <option key={symbol.id} value={symbol.id}>
                      {symbol.qualified_name ?? symbol.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                概念标签
                <input
                  value={filterConcept}
                  onChange={(event) => setFilterConcept(event.target.value)}
                  placeholder="attention, shape, masking"
                />
              </label>
            </form>
          </section>

          <section className="form-card">
            <p className="section-label">讲解代码区间</p>
            <form onSubmit={handleExplain}>
              <div className="line-grid">
                <label>
                  起始行
                  <input value={startLine} onChange={(event) => setStartLine(event.target.value)} />
                </label>
                <label>
                  结束行
                  <input value={endLine} onChange={(event) => setEndLine(event.target.value)} />
                </label>
              </div>
              <label>
                这里让你困惑的是什么？
                <textarea
                  value={userQuestion}
                  onChange={(event) => setUserQuestion(event.target.value)}
                  rows={4}
                />
              </label>
              <button type="submit">讲解所选代码</button>
            </form>
            <p className="muted">
              点击某一行即可选择。按住 Shift 再点击，可在代码区扩展选中范围。
            </p>
          </section>

          <section className="status-card">
            <p className="section-label">最近任务</p>
            {importStatus ? (
              <>
                <strong>{importStatus.label}</strong>
                <p>{importStatus.value}</p>
              </>
            ) : (
              <p className="muted">还没有执行过导入任务。</p>
            )}
          </section>

          <section className="form-card">
            <p className="section-label">保存笔记</p>
            <form onSubmit={handleSaveNote}>
              <label>
                标题
                <input
                  value={noteTitle}
                  onChange={(event) => setNoteTitle(event.target.value)}
                  placeholder="这段代码为什么重要"
                />
              </label>
              <label>
                笔记
                <textarea
                  value={noteContent}
                  onChange={(event) => setNoteContent(event.target.value)}
                  rows={4}
                  placeholder="写下你想保留的理解、结论或疑问。"
                />
              </label>
              <label>
                概念标签
                <input
                  value={noteConcepts}
                  onChange={(event) => setNoteConcepts(event.target.value)}
                  placeholder="shape, control-flow, attention"
                />
              </label>
              <button type="submit">保存笔记</button>
            </form>
          </section>

          <section className="status-card">
            <p className="section-label">AI 讲解</p>
            {explanation ? (
              <div className="explanation-block">
                <strong>{explanation.summary}</strong>
                <p>{explanation.detailed_explanation}</p>
                <p className="subtle-label">关联论文片段</p>
                {explanation.linked_paper_chunks.length === 0 ? (
                  <p className="muted">还没有关联到论文上下文。</p>
                ) : (
                  explanation.linked_paper_chunks.map((chunk) => (
                    <div key={chunk.id} className="item-card">
                      <strong>第 {chunk.page} 页</strong>
                      <p>{chunk.text_preview}</p>
                    </div>
                  ))
                )}
                <p className="subtle-label">建议检查点</p>
                <ul className="roadmap-list">
                  {explanation.suggested_questions.map((question) => (
                    <li key={question}>{question}</li>
                  ))}
                </ul>
                <div className="section-row">
                  <p className="subtle-label">小测验</p>
                  <button type="button" className="ghost-button" onClick={handleGenerateQuiz}>
                    {quiz ? "重新生成" : "生成"}
                  </button>
                </div>
                {quiz ? (
                  <form onSubmit={handleCheckQuiz} className="quiz-form">
                    <p className="quiz-prompt">{quiz.prompt}</p>
                    <div className="item-card">
                      <strong>提示</strong>
                      {quiz.hints.map((hint) => (
                        <p key={hint}>{hint}</p>
                      ))}
                    </div>
                    <label>
                      你的回答
                      <textarea
                        value={quizAnswer}
                        onChange={(event) => setQuizAnswer(event.target.value)}
                        rows={4}
                        placeholder="用你自己的话说明这段代码的作用。"
                      />
                    </label>
                    <button type="submit">检查答案</button>
                    {quizResult ? (
                      <div className="item-card">
                        <strong>得分：{quizResult.score}</strong>
                        <p>{quizResult.feedback}</p>
                      </div>
                    ) : null}
                  </form>
                ) : (
                  <p className="muted">
                    生成一个小测验，检查你是否真的理解了这段代码。
                  </p>
                )}
              </div>
            ) : (
              <p className="muted">打开一个文件并选择代码区间来讲解。</p>
            )}
          </section>

          <section className="status-card">
            <p className="section-label">最近笔记</p>
            {notes.length === 0 ? (
              <p className="muted">还没有笔记。</p>
            ) : (
              notes.slice(0, 4).map((note) => (
                <div key={note.id} className="item-card">
                  <strong>{note.title || "未命名笔记"}</strong>
                  <p>{note.content}</p>
                  <p className="micro-meta">
                    符号：{note.symbol_id ?? "无"} | 概念：{parseStringArray(note.concept_tags_json).join(", ") || "无"}
                  </p>
                </div>
              ))
            )}
          </section>

          <section className="status-card">
            <p className="section-label">学习历史</p>
            {history.length === 0 ? (
              <p className="muted">还没有学习历史。</p>
            ) : (
              history.slice(0, 6).map((event) => (
                <div key={event.id} className="item-card">
                  <strong>{event.event_type}</strong>
                  <p>{event.actor}</p>
                  <p className="micro-meta">
                    符号：{event.symbol_id ?? "无"} | 概念：{parseStringArray(event.concept_tags_json).join(", ") || "无"}
                  </p>
                  <p>{new Date(event.created_at).toLocaleString()}</p>
                </div>
              ))
            )}
          </section>
        </aside>
      </main>

      {error ? <div className="error-banner">{error}</div> : null}
    </div>
  );
}
