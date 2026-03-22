# MetaCode V1 Roadmap

## 目标

V1 的目标不是做一个“功能很多”的系统，而是做出第一条真实有价值的学习闭环。

这条闭环是：

1. 用户导入论文 PDF
2. 用户导入本地 repo
3. 系统建立基础阅读地图
4. 用户点具体代码片段请求讲解
5. 系统给出绑定代码位置的解释
6. 用户保存笔记和历史
7. 系统能基于当前内容提出简单理解检查问题

如果这条链跑不通，后面做卡点诊断、运行 trace、可视化都会失真。

## V1 不解决什么

V1 明确不做：

- 自动支持任意语言 repo
- 自动跑通任意训练工程
- clone 后自动解决依赖环境
- 完整 tensor trace
- 完整图可视化
- 复杂多用户协作
- 很重的 agent 编排系统

V1 先收窄到：

- 本地 PDF
- 本地 Python repo
- 阅读地图
- 行级讲解
- 笔记历史
- 初步理解检查

## 为什么你的“不爽感”要先用 V1 解决一部分

你现在的卡住感，本质上来自三件事叠在一起：

### 1. 输入太大，但没有正确阅读路径

你不是完全不努力，而是被迫用错误顺序接触材料。

- 先啃五六千行代码，负担太高
- 先看抽象大纲，又太虚
- 先照着敲一遍，又容易变成机械动作

所以系统第一步必须给“认知顺序”，不是给“信息压缩”。

### 2. 你真正卡住的点没有被暴露

最烦的不是不会，而是不知道自己到底哪里不会。

比如你可能表面以为自己不懂 Transformer，其实真实卡点是：

- 看不出训练入口
- 不知道 qkv 这段代码对应公式哪里
- shape 在某一步断了
- residual 和 projection 为什么放这里不清楚

如果系统不能把这种断层抓出来，你就只会反复看解释，然后继续不爽。

### 3. 没有学习闭环

你现在接触到的大多数工具是：

- 总结器
- 问答器
- 生成器

但不是：

- 诊断器
- 教练
- 复盘器

所以 V1 的任务就是先把“地图 + 代码定位 + 解释 + 历史”这条路打通，至少先把盲目感砍掉一大截。

## V1 成功标准

V1 做成了，用户应该能完成下面这件事：

给一个论文 PDF 和一个 Python repo，MetaCode 能在短时间内生成阅读地图；用户点某个函数或代码段时，系统能结合论文和代码上下文解释这一段在干什么、为什么这么写、它在整体流程中的位置，并且保留这次学习记录。

更具体的验收标准：

- 用户可以创建 workspace
- 用户可以导入一个 PDF
- 用户可以导入一个本地 Python repo
- 系统能显示论文章节树
- 系统能显示 repo 文件树
- 系统能抽取 Python 类/函数
- 系统能生成一个阅读总纲
- 用户能点代码片段请求解释
- AI 返回值中带代码位置、相关概念、相关论文片段
- 用户能保存笔记
- 用户能查看学习历史
- 系统能生成 1 到 3 个理解检查问题

## 交付边界

V1 的产物应包括：

- 一个前端应用
- 一个后端服务
- 一个 SQLite 数据库
- 一个本地文件存储目录
- 一套最小 API
- 一套基础数据模型

## 建议开发节奏

按 6 个阶段推进。

## Phase 0: 脚手架和边界固定

目标：

- 把工程结构和技术选择固定下来

任务：

- 建立 `frontend/` 与 `backend/`
- 初始化 FastAPI 项目
- 初始化 React + TypeScript 项目
- 建立基础配置
- 建立数据库迁移方式
- 定义共享 API 类型草稿

验收：

- 前后端都能本地启动
- 有基础健康检查接口
- 有空白 workspace 页面

当前刻意不做：

- UI 美化
- 登录
- 权限

## Phase 1: Workspace + 导入

目标：

- 用户可以创建一个学习项目，并把材料放进来

后端任务：

- `workspace` 表
- `paper` 表
- `repo` 表
- 创建 workspace API
- 导入 PDF API
- 导入本地 repo API
- 后台任务表和状态查询 API

前端任务：

- 创建 workspace 页面
- 导入论文入口
- 导入 repo 入口
- 展示导入状态

验收：

- 能成功创建一个 workspace
- 能记录 PDF 路径和 repo 路径
- 能看到导入状态

风险：

- 本地路径权限和路径校验
- 导入失败时错误信息要够明确

## Phase 2: 论文与代码索引

目标：

- 把材料变成可导航、可引用、可检索的结构化对象

后端任务：

- PDF 解析
- `paper_section` 表
- `paper_chunk` 表
- repo 扫描
- `code_file` 表
- Python 符号抽取
- `code_symbol` 表
- 代码 chunk 切分
- `code_chunk` 表

前端任务：

- 论文章节树组件
- repo 文件树组件
- 文件内容查看
- 基础代码显示

验收：

- 能看到论文章节树
- 能看到 repo 文件树
- 能显示某个代码文件内容
- 能识别主要函数/类

风险：

- PDF 章节结构可能不稳定
- Python 符号提取先支持常见项目，不追求极端动态写法

## Phase 3: 阅读地图和概念映射

目标：

- 不让用户盲读，而是先给正确顺序

后端任务：

- `concept` 表
- `concept_link` 表
- `outline_node` 表
- 概念抽取流程
- 代码实体候选提取
- 阅读地图生成

前端任务：

- 阅读地图视图
- 概念列表视图
- 从地图跳转到论文/代码

验收：

- 用户进入 workspace 后能先看到一份阅读总纲
- 总纲至少能链接到若干论文章节和代码实体
- 用户能按地图顺序跳转

风险：

- 概念到代码的映射一开始不会很准
- V1 允许先“可用但不完美”，但必须把 link 存下来，后面能迭代

## Phase 4: 行级解释核心链路

目标：

- 跑通 MetaCode 最核心价值

后端任务：

- `explanation` 表
- `POST /api/tutor/explain-selection`
- 选择上下文组装
- 解释结果结构化返回
- 解释结果落库

前端任务：

- 代码行选择
- 选中片段高亮
- 请求解释
- 解释结果展示
- 相关论文/概念联动展示

解释接口至少返回：

- `summary`
- `detailedExplanation`
- `references`
- `codeLocation`
- `linkedConceptIds`
- `linkedPaperChunkIds`
- `suggestedQuestions`

验收：

- 用户点代码片段可以得到解释
- 解释能绑定代码位置
- 解释能显示相关概念和论文片段

风险：

- 如果 selection 和 chunk/symbol 对齐不好，体验会很差
- 所以这一阶段的重点不是提示词，而是定位和引用稳定性

## Phase 5: 笔记、历史、基础 memory

目标：

- 把单次解释变成连续学习

后端任务：

- `note` 表
- `learning_event` 表
- `learning_memory` 表
- 保存笔记 API
- 获取历史 API
- 获取 memory API

前端任务：

- 笔记面板
- 历史时间线
- 相关记录回看

V1 memory 先支持：

- `misconception`
- `mastered`
- `needs_review`
- `preference`

验收：

- 用户能保存笔记
- 用户能回看之前解释过什么
- 系统能标记“待复习点”

风险：

- 不要把 memory 退化成纯 message log

## Phase 6: 理解检查

目标：

- 从“解释器”迈向“学习教练”

后端任务：

- `quiz` 表
- `quiz_attempt` 表 `可先简化`
- `POST /api/tutor/generate-quiz`
- `POST /api/tutor/check-answer`

前端任务：

- 显示 AI 主动问题
- 用户作答输入框
- 反馈展示

V1 只需要简单问题类型：

- 开放问答
- shape 预测
- 代码意图判断

验收：

- 系统能围绕当前解释生成 1 到 3 个理解检查问题
- 用户回答后可以收到反馈
- 系统能留下基础学习痕迹

风险：

- V1 不追求很准的自动评分
- 重点是形成学习闭环，不是做考试系统

## V1 前后端任务清单

## 后端优先级

P0：

- workspace CRUD
- paper import
- repo import
- task tracking
- paper parsing
- repo indexing

P1：

- concept extraction
- outline generation
- explain selection
- note/history storage

P2：

- quiz generation
- basic memory update

## 前端优先级

P0：

- workspace shell
- import forms
- task status
- repo tree
- paper tree

P1：

- code viewer
- selection model
- tutor panel
- explanation rendering
- note drawer

P2：

- history view
- simple quiz UI
- concept panel

## 关键 API 最小集合

V1 第一批先做这些：

- `POST /api/workspaces`
- `GET /api/workspaces/{workspace_id}`
- `POST /api/workspaces/{workspace_id}/papers/import`
- `POST /api/workspaces/{workspace_id}/repos/import-local`
- `GET /api/tasks/{task_id}`
- `GET /api/papers/{paper_id}/sections`
- `GET /api/repos/{repo_id}/tree`
- `GET /api/repos/{repo_id}/file-content`
- `POST /api/workspaces/{workspace_id}/build-outline`
- `GET /api/workspaces/{workspace_id}/outline`
- `POST /api/tutor/explain-selection`
- `POST /api/notes`
- `GET /api/workspaces/{workspace_id}/history`
- `POST /api/tutor/generate-quiz`

## 哪些点最容易翻车

### 1. 一上来做成聊天产品

这样会失去 MetaCode 的核心差异。必须先保证 selection、引用、地图、历史这些结构化能力。

### 2. 一开始支持太多语言

V1 先把 Python 做稳最重要，特别是神经网络和训练代码大部分已经够用了。

### 3. 只做总结，不做定位

如果 AI 输出再漂亮，但不能落到具体代码 span，用户还是会觉得悬空。

### 4. 只记聊天，不记学习状态

这会让系统失去“越用越懂你”的能力。

### 5. 太早做 V4 视觉效果

如果底层 mapping 和 trace schema 没定稳，V4 很容易变成一张好看但没法用的图。

## V1 完成后应该立刻验证什么

不是先看 UI 漂不漂亮，而是拿真实材料做 3 类试验：

### 试验 1：小型模型 repo

例如一个简洁的 CNN/Transformer 教学 repo。

验证：

- 总纲是否靠谱
- 行级解释是否足够具体
- 代码定位是否稳定

### 试验 2：中型训练工程

例如带配置、训练入口、多个模块拆分的 PyTorch repo。

验证：

- 入口识别是否至少能给出合理候选
- 概念映射会不会完全飘掉

### 试验 3：论文 + 代码联合案例

验证：

- 论文概念到代码位置的映射是否对用户有帮助
- 用户是否能基于这套工具更快建立整体图景

## V1 完成后的下一步

V1 做完后，优先进入 V2，不是优先做炫酷视觉。

V2 的关键增强方向：

- 卡点类型识别
- 记忆更新策略
- 个性化阅读顺序
- 问题生成质量
- 误区回访

V3 才开始重点做：

- entrypoint discovery
- runtime trace
- shape capture

V4 再做：

- tensor flow graph
- shape timeline
- 双向跳转可视化

## 最后的判断

V1 真正要解决的，不是“让 AI 更会说”，而是先解决你现在最痛的两件事：

- 不知道该从哪里开始读
- 不知道自己到底卡在哪里

V1 还不能彻底解决第二件事，但可以先把它从模糊的不爽，变成可以被记录、定位、回看的学习过程。

这一步一旦做成，后面的卡点诊断、运行追踪和可视化才有坚实基础。
