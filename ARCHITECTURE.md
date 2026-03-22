# MetaCode Architecture

## 目标

这份文档定义 MetaCode 的首版系统架构，重点是把下面几件事打通：

- 论文 PDF
- 本地或远程代码仓库
- 行级代码讲解
- 学习历史和笔记
- 主动提问和理解检查
- 后续运行时 trace 与可视化能力的扩展接口

原则很明确：

- V1 优先做最小闭环，不做过早复杂化
- 先单体架构，后续再按瓶颈拆分
- 先把“引用、定位、映射、记忆”四条链路设计对
- 让 V3/V4 可以在不推翻 V1 的前提下演进

## 架构总览

第一阶段建议采用：

- 前端：React + TypeScript
- 后端：FastAPI + Python
- 数据库：SQLite
- 向量索引：本地向量库或 SQLite 邻接方案，后续可切 pgvector
- 异步任务：FastAPI 后台任务 + 任务表
- 文件存储：本地工作区目录

整体结构：

```text
+-------------------+        HTTP / SSE / WS        +----------------------+
| React Frontend    | <---------------------------> | FastAPI Backend      |
|                   |                               |                      |
| - Code Viewer     |                               | - Ingest             |
| - PDF Viewer      |                               | - Index              |
| - Chat / Tutor    |                               | - Mapping            |
| - Notes / History |                               | - Tutor              |
| - Visual Panels   |                               | - Memory             |
+-------------------+                               | - Retrieval          |
                                                    | - Runtime (V3)       |
                                                    | - Visualization (V4) |
                                                    +----------+-----------+
                                                               |
                                               +---------------+----------------+
                                               |                                |
                                       +-------v--------+               +-------v--------+
                                       | SQLite         |               | Local Storage   |
                                       | metadata       |               | pdf / repo /    |
                                       | notes / memory |               | chunks / traces |
                                       +----------------+               +----------------+
```

## 为什么先做单体

现在最大的难点不在部署，而在领域打通。MetaCode 前期需要反复调整：

- PDF 解析结果
- 代码索引粒度
- 概念映射策略
- 行级解释接口
- memory 结构
- trace schema

如果一开始拆成多个服务，调试和演进成本会明显过高。

建议路线：

- V1-V2：单体应用
- V3：如果运行时 trace 或任务执行变重，再拆独立 worker
- V4：如果可视化计算或图谱查询较重，再考虑单独图服务

## 前端设计

## 页面结构

前端不是单聊天窗口，而是多面板学习工作台。

建议主布局：

```text
+---------------------------------------------------------------+
| Top Bar: workspace / paper / repo / search / session         |
+-------------+---------------------------+---------------------+
| Left Panel  | Main Panel                | Right Panel         |
|             |                           |                     |
| - Outline   | - Code Viewer             | - AI Explanation    |
| - Repo Tree | - PDF Viewer              | - Chat              |
| - Concepts  | - Visualization View      | - Quiz              |
| - History   |                           | - Linked Context    |
+-------------+---------------------------+---------------------+
| Bottom Drawer: notes / memory / trace / logs / references    |
+---------------------------------------------------------------+
```

## 前端核心模块

### 1. Workspace Shell

负责：

- 当前工作区切换
- 当前论文/仓库状态展示
- 全局搜索
- 当前学习 session 状态

### 2. Left Navigation

负责：

- 论文章节树
- repo 文件树
- 概念列表
- 学习历史
- 推荐阅读路径

### 3. Main Reader

负责：

- 代码视图
- PDF 视图
- 后续可视化视图

建议：

- 代码用 `Monaco Editor`
- PDF 用 `pdf.js`
- 可视化用 `React Flow`

### 4. Tutor Panel

负责：

- AI 对当前上下文的解释
- 用户提问输入
- AI 主动追问
- 小测验展示
- 当前引用的论文段落/代码片段

### 5. Notes and Memory Drawer

负责：

- 用户笔记
- 关键结论
- 过去问答
- 误区记录
- 待复习点

## 前端状态管理

建议：

- UI 状态：`Zustand`
- 服务端数据缓存：`TanStack Query`
- 长任务进度：`SSE` 优先，必要时 `WebSocket`

状态大类：

- `workspaceState`
- `readerState`
- `chatState`
- `noteState`
- `historyState`
- `visualizationState`

其中最关键的是 `readerState`，它需要统一表达当前选中的内容。

建议结构：

```ts
type ReaderSelection =
  | {
      kind: "code_span";
      repoId: string;
      filePath: string;
      startLine: number;
      endLine: number;
      symbolId?: string;
    }
  | {
      kind: "paper_span";
      paperId: string;
      page: number;
      spanId?: string;
      textRange?: [number, number];
      sectionId?: string;
    }
  | {
      kind: "concept";
      conceptId: string;
    }
  | {
      kind: "trace_node";
      traceId: string;
      nodeId: string;
    };
```

这个统一选择模型非常重要，后端的解释接口和前端的联动都要围绕它设计。

## 后端设计

## 模块划分

后端建议按领域模块组织，而不是按页面组织。

### 1. `ingest`

负责：

- 导入 PDF
- 导入本地 repo
- 后续支持 clone repo
- 记录工作区元数据

主要输入：

- 本地路径
- Git URL
- 上传文件

主要输出：

- `paper_id`
- `repo_id`
- 原始文件路径

### 2. `index`

负责：

- 扫描代码文件
- 生成 chunk
- 提取符号
- 提取导入关系
- 提取基础调用关系
- 为代码解释提供稳定 span

建议技术：

- Python AST：先支持 Python
- tree-sitter：为未来多语言做准备

V1 只需先把 Python 跑通。

### 3. `mapping`

负责：

- 从论文中抽取概念
- 从代码中抽取候选实体
- 建立“论文概念 -> 代码实体”链接
- 生成阅读顺序

输出对象不应该只是自然语言，而应该是结构化 link。

### 4. `retrieval`

负责：

- 文本检索
- 向量检索
- 结构化过滤
- 解释时的上下文组装

检索对象包括：

- 论文段落
- 代码 chunk
- 笔记
- 历史问答
- 用户记忆条目

### 5. `tutor`

负责：

- 总纲生成
- 行级解释
- 主动提问
- 小测验生成
- 阅读路径建议

它是 orchestration 层，不应该承担底层索引逻辑。

### 6. `memory`

负责：

- 历史问答记录
- 笔记保存
- 用户卡点标签
- 已掌握内容
- 待复习内容

注意：memory 不是 message log 的别名，而是学习状态系统。

### 7. `runtime` `V3`

负责：

- 运行入口发现
- 测试和样例执行
- 中间变量抓取
- shape trace
- 执行日志记录

### 8. `visualization` `V4`

负责：

- tensor flow 图构建
- shape timeline 构建
- trace 到代码的映射
- trace 到论文概念的映射

## 数据模型

V1 不需要特别复杂，但需要把对象边界定清楚。

## 核心实体

### `Workspace`

表示一次学习工作空间。

```ts
type Workspace = {
  id: string;
  name: string;
  createdAt: string;
  updatedAt: string;
};
```

### `Paper`

```ts
type Paper = {
  id: string;
  workspaceId: string;
  title: string;
  filePath: string;
  status: "imported" | "indexed" | "failed";
};
```

### `PaperSection`

```ts
type PaperSection = {
  id: string;
  paperId: string;
  title: string;
  level: number;
  pageStart: number;
  pageEnd: number;
  parentId?: string;
};
```

### `PaperChunk`

```ts
type PaperChunk = {
  id: string;
  paperId: string;
  sectionId?: string;
  page: number;
  text: string;
  embeddingId?: string;
};
```

### `Repo`

```ts
type Repo = {
  id: string;
  workspaceId: string;
  name: string;
  rootPath: string;
  sourceType: "local" | "git";
  status: "imported" | "indexed" | "failed";
};
```

### `CodeFile`

```ts
type CodeFile = {
  id: string;
  repoId: string;
  path: string;
  language: string;
  checksum: string;
};
```

### `CodeSymbol`

```ts
type CodeSymbol = {
  id: string;
  repoId: string;
  fileId: string;
  name: string;
  kind: "module" | "class" | "function" | "method";
  startLine: number;
  endLine: number;
  parentSymbolId?: string;
};
```

### `CodeChunk`

```ts
type CodeChunk = {
  id: string;
  repoId: string;
  fileId: string;
  startLine: number;
  endLine: number;
  text: string;
  symbolId?: string;
  embeddingId?: string;
};
```

### `Concept`

```ts
type Concept = {
  id: string;
  workspaceId: string;
  name: string;
  description: string;
  source: "paper" | "code" | "derived";
};
```

### `ConceptLink`

这是最重要的对象之一。

```ts
type ConceptLink = {
  id: string;
  workspaceId: string;
  conceptId: string;
  paperChunkId?: string;
  codeSymbolId?: string;
  codeChunkId?: string;
  confidence: number;
  rationale: string;
};
```

### `Note`

```ts
type Note = {
  id: string;
  workspaceId: string;
  content: string;
  linkedPaperChunkId?: string;
  linkedCodeChunkId?: string;
  createdAt: string;
};
```

### `LearningEvent`

```ts
type LearningEvent = {
  id: string;
  workspaceId: string;
  type: "question" | "answer" | "quiz" | "note" | "review";
  payloadJson: string;
  createdAt: string;
};
```

### `LearningMemory`

```ts
type LearningMemory = {
  id: string;
  workspaceId: string;
  category: "misconception" | "mastered" | "needs_review" | "preference";
  subjectType: "concept" | "symbol" | "topic";
  subjectId?: string;
  summary: string;
  confidence: number;
  updatedAt: string;
};
```

## 为什么 memory 要单独建模

如果只存聊天记录，系统只能“回看”，不能“利用”。

MetaCode 后面要做的不是简单历史回放，而是：

- 判断哪些内容用户已经掌握
- 判断用户经常卡在哪
- 基于历史安排下一步学习
- 根据偏好调整讲解方式

所以必须从 V1 开始预留结构化 memory。

## 关键打通点

这里是系统成败最关键的部分。

## 1. 统一引用模型

论文、代码、概念、trace 需要有统一的引用对象。

建议：

```ts
type Reference =
  | { kind: "paper_chunk"; id: string }
  | { kind: "paper_section"; id: string }
  | { kind: "code_file"; id: string }
  | { kind: "code_symbol"; id: string }
  | { kind: "code_chunk"; id: string }
  | { kind: "concept"; id: string }
  | { kind: "trace_node"; id: string };
```

所有 tutor 输出、笔记、测验、memory，都尽量挂到这些引用上。

## 2. 行级解释必须结构化返回

不能只返回一段自然语言。

应该返回：

```ts
type CodeExplanation = {
  summary: string;
  detailedExplanation: string;
  references: Reference[];
  codeLocation: {
    repoId: string;
    filePath: string;
    startLine: number;
    endLine: number;
    symbolId?: string;
  };
  linkedConceptIds: string[];
  linkedPaperChunkIds: string[];
  suggestedQuestions: string[];
};
```

这样前端才可以：

- 高亮代码
- 跳转到论文章节
- 展示相关概念
- 提供下一步提问按钮

## 3. 概念映射必须持久化

很多系统失败在这里：每次回答都临时现编映射，导致上下文不稳定。

MetaCode 必须把映射存起来，允许：

- 系统自动生成
- 用户修正
- 后续重新评分

## 4. 静态索引与动态 trace 要共享 symbol/span

V3/V4 的可视化必须能回到静态代码位置。

所以运行时节点建议包含：

```ts
type TraceNode = {
  id: string;
  traceId: string;
  label: string;
  opType: string;
  symbolId?: string;
  filePath?: string;
  lineStart?: number;
  lineEnd?: number;
  inputShapeJson?: string;
  outputShapeJson?: string;
};
```

这会直接决定 V4 是否能做到“点图跳代码，点代码看流图”。

## V1 核心 API

V1 只保留最小闭环所需接口。

## 工作区

- `POST /api/workspaces`
- `GET /api/workspaces/{workspace_id}`
- `GET /api/workspaces`

## 论文导入

- `POST /api/workspaces/{workspace_id}/papers/import`
- `GET /api/papers/{paper_id}`
- `GET /api/papers/{paper_id}/sections`
- `GET /api/papers/{paper_id}/chunks`

## repo 导入

- `POST /api/workspaces/{workspace_id}/repos/import-local`
- `POST /api/workspaces/{workspace_id}/repos/import-git` `V3`
- `GET /api/repos/{repo_id}`
- `GET /api/repos/{repo_id}/tree`
- `GET /api/repos/{repo_id}/files/{file_id}`
- `GET /api/repos/{repo_id}/symbols`

## 建图与映射

- `POST /api/workspaces/{workspace_id}/build-outline`
- `GET /api/workspaces/{workspace_id}/outline`
- `GET /api/workspaces/{workspace_id}/concepts`
- `GET /api/workspaces/{workspace_id}/concept-links`

## 讲解与对话

- `POST /api/tutor/explain-selection`
- `POST /api/tutor/chat`
- `POST /api/tutor/generate-quiz`
- `POST /api/tutor/check-answer`

## 笔记与历史

- `POST /api/notes`
- `GET /api/workspaces/{workspace_id}/notes`
- `GET /api/workspaces/{workspace_id}/history`
- `GET /api/workspaces/{workspace_id}/memory`

## 任务进度

- `GET /api/tasks/{task_id}`
- `GET /api/tasks/{task_id}/events`

## V1 最关键的请求

### `POST /api/tutor/explain-selection`

请求示例：

```json
{
  "workspaceId": "ws_1",
  "selection": {
    "kind": "code_span",
    "repoId": "repo_1",
    "filePath": "model/attention.py",
    "startLine": 48,
    "endLine": 72,
    "symbolId": "sym_12"
  },
  "userQuestion": "这里为什么要先做 projection 再 reshape？"
}
```

返回示例：

```json
{
  "summary": "这一段在把输入隐藏状态映射到多头注意力需要的 q/k/v 表示。",
  "detailedExplanation": "...",
  "references": [
    { "kind": "code_symbol", "id": "sym_12" },
    { "kind": "paper_chunk", "id": "paper_chunk_44" },
    { "kind": "concept", "id": "concept_multi_head_attention" }
  ],
  "codeLocation": {
    "repoId": "repo_1",
    "filePath": "model/attention.py",
    "startLine": 48,
    "endLine": 72,
    "symbolId": "sym_12"
  },
  "linkedConceptIds": ["concept_multi_head_attention"],
  "linkedPaperChunkIds": ["paper_chunk_44"],
  "suggestedQuestions": [
    "如果不 reshape 成多头结构，后面的 attention score 计算会缺什么信息？",
    "这一段输出的 shape 应该是什么？"
  ]
}
```

## 后端目录建议

建议目录：

```text
backend/
  app/
    main.py
    api/
      workspaces.py
      papers.py
      repos.py
      tutor.py
      notes.py
      tasks.py
    core/
      config.py
      db.py
      logging.py
    models/
      workspace.py
      paper.py
      repo.py
      concept.py
      note.py
      memory.py
    schemas/
      workspaces.py
      papers.py
      repos.py
      tutor.py
      notes.py
    services/
      ingest_service.py
      pdf_service.py
      repo_index_service.py
      mapping_service.py
      retrieval_service.py
      tutor_service.py
      memory_service.py
      task_service.py
    storage/
      file_store.py
      vector_store.py
    workers/
      background_jobs.py
```

## 前端目录建议

```text
frontend/
  src/
    app/
    pages/
      workspace/
    components/
      layout/
      repo/
      paper/
      tutor/
      notes/
      visualization/
    features/
      workspace/
      outline/
      reader/
      tutor/
      notes/
      history/
    lib/
      api/
      types/
      state/
      utils/
```

## V1 开发顺序

为了减少返工，建议按下面顺序落地。

## Step 1: 工作区和导入

先完成：

- 创建 workspace
- 导入 PDF
- 导入本地 repo
- 显示导入状态

目标：

- 用户至少能建立一个学习项目

## Step 2: 论文和代码索引

完成：

- PDF 分段
- repo 文件树
- Python 符号提取
- 代码 chunk 生成

目标：

- 前端能浏览论文结构和代码结构

## Step 3: 阅读地图和概念映射

完成：

- 论文章节提炼
- 关键概念抽取
- 候选代码实体提取
- 初版 outline 生成

目标：

- 用户进入项目后先看到“怎么学”

## Step 4: 行级讲解

完成：

- 代码选区
- 发送 selection 到后端
- 返回结构化解释
- 代码、论文、概念联动

目标：

- 跑通 MetaCode 的核心价值

## Step 5: 笔记、历史、简单 memory

完成：

- 保存笔记
- 保存问题
- 保存解释结果
- 标记待复习点

目标：

- 让单轮解释变成连续学习

## Step 6: 主动提问与小测验

完成：

- 生成理解检查问题
- 用户回答
- 记录结果
- 更新 memory

目标：

- 让系统开始从“讲解器”向“教练”过渡

## V2 需要新增的能力

V2 不一定大改架构，但需要增强 tutor 和 memory。

新增重点：

- 卡点类型分类器
- 个性化讲解粒度
- 自动生成下一步阅读路径
- 误区回访

建议新增 memory 类型：

- `confused_about_shape`
- `confused_about_control_flow`
- `confused_about_mapping`
- `prefers_top_down`
- `prefers_bottom_up`

## V3 需要打通的运行层

V3 核心不是“能运行”，而是“运行结果能服务学习”。

因此 runtime 设计要围绕可解释性，而不是只围绕成功执行。

需要新增：

- entrypoint 发现
- config 识别
- trace schema
- hook 注入
- shape 记录
- 执行节点和代码节点映射

## V4 可视化设计预留

V4 的 UI 至少包括三种图：

### 1. Module Graph

展示高层模块连接关系，例如：

- embedding
- encoder block
- attention
- mlp
- head

### 2. Tensor Flow Graph

展示数据如何流过节点，包括：

- 输入 shape
- 输出 shape
- 张量语义
- 对应模块

### 3. Shape Timeline

展示某条路径上 shape 的变化历史，例如：

- `B, T`
- `B, T, C`
- `B, H, T, D`
- `B, T, V`

这三类图在 V1 时不需要实现，但需要预留：

- trace node schema
- node 到代码的映射
- node 到概念的映射
- 图数据 API

## 当前技术选择建议

### 后端

- `FastAPI`
- `SQLAlchemy` 或 `SQLModel`
- `Pydantic`
- `PyMuPDF` 或 `pdfplumber`
- Python AST
- tree-sitter `后续`

### 前端

- `React`
- `TypeScript`
- `Vite`
- `Monaco Editor`
- `pdf.js`
- `Zustand`
- `TanStack Query`
- `React Flow` `V4`

## 当前不建议过早做的事

- 多用户复杂权限系统
- 微服务拆分
- 一开始就支持很多编程语言
- 一开始就追求自动跑通任意 repo
- 一开始就做超复杂图数据库

这些都会显著拖慢产品验证。

## 当前最小可执行结论

如果现在要开始做，最合理的落地方式是：

1. 先做本地单体应用
2. 先只支持 Python repo
3. 先只支持本地 PDF 和本地 repo
4. 先做阅读地图 + 行级讲解 + 笔记历史
5. 在数据模型里提前预留 memory 和 trace 的位置

## 下一步

在这份架构文档之后，最应该继续写的文档有两份：

1. `DATA_MODEL.md`
2. `V1_ROADMAP.md`

如果继续推进实现，我建议下一步先开始搭项目骨架：

- `frontend/`
- `backend/`
- `shared schema`
- 首批 API 和页面框架
