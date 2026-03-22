# MetaCode Data Model

## 目标

这份文档把 MetaCode 的核心数据结构定下来，目标不是一次做全，而是确保 V1 能稳定支撑：

- 论文导入与分段
- repo 导入与代码索引
- 阅读地图
- 行级代码讲解
- 笔记与历史
- 初步 memory
- V2 卡点诊断扩展
- V3 trace 扩展
- V4 可视化扩展

核心原则：

- 先把对象边界定义清楚
- 先支持 V1，字段对 V2-V4 做前向兼容
- 尽量用结构化对象表达学习过程，不把所有东西塞进 message log

## 你的“卡住”和“不爽”在数据上意味着什么

这个系统必须承认一件事：

用户的不爽不只是“信息不够”，而是“认知链条断了，却没有被定位出来”。

最常见的断层有：

- `concept_gap`
  - 知道术语，不知道它真正在干什么
- `mapping_gap`
  - 知道论文公式，但认不出代码对应位置
- `control_flow_gap`
  - 找不到入口，不知道一段逻辑从哪里被调起来
- `shape_gap`
  - shape、broadcast、permute、mask 一复杂就断
- `engineering_gap`
  - 被配置、注册器、封装层、框架结构卡住
- `transfer_gap`
  - 在一个 repo 里看懂了，换一个 repo 又不会

所以数据模型里必须允许存这些东西，而不是只存“问了什么，答了什么”。

## 实体总览

V1-V4 主要对象：

- `workspace`
- `paper`
- `paper_section`
- `paper_chunk`
- `repo`
- `code_file`
- `code_symbol`
- `code_chunk`
- `concept`
- `concept_link`
- `outline_node`
- `explanation`
- `note`
- `learning_event`
- `learning_memory`
- `quiz`
- `quiz_attempt`
- `task`
- `trace`
- `trace_node`
- `trace_edge`

## 关系概览

```text
workspace
  -> many papers
  -> many repos
  -> many concepts
  -> many notes
  -> many learning_events
  -> many learning_memories
  -> many outlines
  -> many tasks

paper
  -> many paper_sections
  -> many paper_chunks

repo
  -> many code_files
  -> many code_symbols
  -> many code_chunks

concept
  -> many concept_links

code_symbol
  -> many code_chunks
  -> many concept_links
  -> many trace_nodes
```

## 表设计

以下以 SQLite/Postgres 兼容思路设计。

## 1. `workspace`

表示一个学习项目。

字段：

- `id` `TEXT PK`
- `name` `TEXT NOT NULL`
- `description` `TEXT NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

说明：

- 一个 workspace 可以绑定一个或多个论文、一个或多个 repo
- 后面也可以支持同一主题下多个 repo 对比学习

## 2. `paper`

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `title` `TEXT NOT NULL`
- `file_path` `TEXT NOT NULL`
- `status` `TEXT NOT NULL`
- `parser` `TEXT NULL`
- `page_count` `INTEGER NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

状态建议：

- `imported`
- `parsed`
- `indexed`
- `failed`

## 3. `paper_section`

字段：

- `id` `TEXT PK`
- `paper_id` `TEXT NOT NULL`
- `parent_id` `TEXT NULL`
- `title` `TEXT NOT NULL`
- `level` `INTEGER NOT NULL`
- `page_start` `INTEGER NULL`
- `page_end` `INTEGER NULL`
- `order_index` `INTEGER NOT NULL`

作用：

- 构建章节树
- 给论文导航和概念映射提供锚点

## 4. `paper_chunk`

字段：

- `id` `TEXT PK`
- `paper_id` `TEXT NOT NULL`
- `section_id` `TEXT NULL`
- `page` `INTEGER NOT NULL`
- `chunk_index` `INTEGER NOT NULL`
- `text` `TEXT NOT NULL`
- `char_start` `INTEGER NULL`
- `char_end` `INTEGER NULL`
- `embedding_ref` `TEXT NULL`
- `token_count` `INTEGER NULL`

作用：

- 检索
- tutor 引用
- 论文到代码映射

## 5. `repo`

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `name` `TEXT NOT NULL`
- `root_path` `TEXT NOT NULL`
- `source_type` `TEXT NOT NULL`
- `source_url` `TEXT NULL`
- `default_branch` `TEXT NULL`
- `commit_hash` `TEXT NULL`
- `status` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

状态建议：

- `imported`
- `indexed`
- `failed`

## 6. `code_file`

字段：

- `id` `TEXT PK`
- `repo_id` `TEXT NOT NULL`
- `path` `TEXT NOT NULL`
- `language` `TEXT NOT NULL`
- `checksum` `TEXT NOT NULL`
- `size_bytes` `INTEGER NULL`
- `is_entry_candidate` `INTEGER NOT NULL DEFAULT 0`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

说明：

- V1 先重点支持 Python
- `is_entry_candidate` 给 V3 入口发现预留

## 7. `code_symbol`

字段：

- `id` `TEXT PK`
- `repo_id` `TEXT NOT NULL`
- `file_id` `TEXT NOT NULL`
- `parent_symbol_id` `TEXT NULL`
- `name` `TEXT NOT NULL`
- `qualified_name` `TEXT NULL`
- `kind` `TEXT NOT NULL`
- `start_line` `INTEGER NOT NULL`
- `end_line` `INTEGER NOT NULL`
- `docstring` `TEXT NULL`
- `signature` `TEXT NULL`
- `order_index` `INTEGER NOT NULL`

`kind` 建议值：

- `module`
- `class`
- `function`
- `method`

说明：

- 这是代码阅读和讲解的核心锚点之一
- `qualified_name` 后面做跨文件调用和 trace 对齐时很有用

## 8. `code_chunk`

字段：

- `id` `TEXT PK`
- `repo_id` `TEXT NOT NULL`
- `file_id` `TEXT NOT NULL`
- `symbol_id` `TEXT NULL`
- `chunk_type` `TEXT NOT NULL`
- `start_line` `INTEGER NOT NULL`
- `end_line` `INTEGER NOT NULL`
- `text` `TEXT NOT NULL`
- `embedding_ref` `TEXT NULL`
- `token_count` `INTEGER NULL`

`chunk_type` 建议值：

- `symbol_body`
- `symbol_header`
- `free_span`

说明：

- 一个 symbol 可以对应多个 chunk
- code chunk 是解释接口和检索接口的主要对象

## 9. `concept`

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `name` `TEXT NOT NULL`
- `description` `TEXT NOT NULL`
- `source` `TEXT NOT NULL`
- `importance_score` `REAL NOT NULL DEFAULT 0`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

`source` 建议值：

- `paper`
- `code`
- `derived`

说明：

- concept 是系统里的知识桥梁，不是附属字段

## 10. `concept_link`

这是最关键的桥接表。

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `concept_id` `TEXT NOT NULL`
- `paper_chunk_id` `TEXT NULL`
- `code_symbol_id` `TEXT NULL`
- `code_chunk_id` `TEXT NULL`
- `link_type` `TEXT NOT NULL`
- `confidence` `REAL NOT NULL`
- `rationale` `TEXT NOT NULL`
- `created_by` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

`link_type` 建议值：

- `defined_in`
- `implemented_by`
- `used_by`
- `related_to`

`created_by` 建议值：

- `system`
- `user`

说明：

- 论文和代码之间不能只靠 prompt 暂时拼接，必须落成结构化 link
- 后面允许用户手动修正映射关系

## 11. `outline_node`

表示阅读地图里的节点。

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `parent_id` `TEXT NULL`
- `node_type` `TEXT NOT NULL`
- `title` `TEXT NOT NULL`
- `summary` `TEXT NOT NULL`
- `order_index` `INTEGER NOT NULL`
- `reference_json` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`

`node_type` 建议值：

- `phase`
- `paper_section`
- `concept`
- `code_symbol`
- `exercise`

说明：

- V1 不是只给一段总纲，而是给有顺序的阅读地图

## 12. `explanation`

保存 AI 对某个 selection 的解释结果，方便回看和检索。

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `selection_kind` `TEXT NOT NULL`
- `selection_ref_json` `TEXT NOT NULL`
- `user_question` `TEXT NULL`
- `summary` `TEXT NOT NULL`
- `detailed_explanation` `TEXT NOT NULL`
- `reference_json` `TEXT NOT NULL`
- `suggested_questions_json` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`

说明：

- 不应该只保存聊天消息，解释本身是可复用的学习资产

## 13. `note`

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `title` `TEXT NULL`
- `content` `TEXT NOT NULL`
- `source_type` `TEXT NOT NULL`
- `linked_ref_json` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

`source_type` 建议值：

- `user`
- `assistant`
- `derived`

说明：

- 笔记可以挂在代码、论文、概念或解释结果上

## 14. `learning_event`

这是统一事件表，用于时间线、历史、复盘。

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `event_type` `TEXT NOT NULL`
- `actor` `TEXT NOT NULL`
- `payload_json` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`

`event_type` 建议值：

- `question_asked`
- `answer_generated`
- `note_saved`
- `quiz_generated`
- `quiz_answered`
- `memory_updated`
- `outline_viewed`
- `selection_explained`

说明：

- 事件表解决“学习时间线”问题
- 但它不代替 memory 表

## 15. `learning_memory`

这是学习状态表，不是简单日志。

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `category` `TEXT NOT NULL`
- `subject_type` `TEXT NOT NULL`
- `subject_id` `TEXT NULL`
- `summary` `TEXT NOT NULL`
- `confidence` `REAL NOT NULL`
- `evidence_json` `TEXT NOT NULL`
- `status` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

`category` V1 建议值：

- `misconception`
- `mastered`
- `needs_review`
- `preference`

V2 增强值：

- `concept_gap`
- `mapping_gap`
- `control_flow_gap`
- `shape_gap`
- `engineering_gap`
- `transfer_gap`

`subject_type` 建议值：

- `concept`
- `symbol`
- `topic`
- `repo`

`status` 建议值：

- `active`
- `resolved`
- `stale`

说明：

- 你的“不爽感”最终要在这里留下结构化痕迹
- 这样系统才能知道后面该怎么教

## 16. `quiz`

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `quiz_type` `TEXT NOT NULL`
- `prompt` `TEXT NOT NULL`
- `reference_json` `TEXT NOT NULL`
- `expected_answer_json` `TEXT NULL`
- `difficulty` `INTEGER NOT NULL DEFAULT 1`
- `created_at` `TEXT NOT NULL`

`quiz_type` 建议值：

- `open_question`
- `shape_prediction`
- `code_completion`
- `bug_localization`
- `mapping_check`

## 17. `quiz_attempt`

字段：

- `id` `TEXT PK`
- `quiz_id` `TEXT NOT NULL`
- `workspace_id` `TEXT NOT NULL`
- `answer_text` `TEXT NOT NULL`
- `score` `REAL NULL`
- `feedback` `TEXT NULL`
- `derived_memory_json` `TEXT NULL`
- `created_at` `TEXT NOT NULL`

说明：

- quiz attempt 是更新 memory 的关键证据来源

## 18. `task`

表示后台任务。

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NULL`
- `task_type` `TEXT NOT NULL`
- `status` `TEXT NOT NULL`
- `input_json` `TEXT NOT NULL`
- `result_json` `TEXT NULL`
- `error_message` `TEXT NULL`
- `created_at` `TEXT NOT NULL`
- `updated_at` `TEXT NOT NULL`

`task_type` 建议值：

- `parse_paper`
- `index_repo`
- `build_outline`
- `generate_explanation`
- `generate_quiz`
- `run_trace`

## 19. `trace` `V3`

字段：

- `id` `TEXT PK`
- `workspace_id` `TEXT NOT NULL`
- `repo_id` `TEXT NOT NULL`
- `entry_symbol_id` `TEXT NULL`
- `run_label` `TEXT NULL`
- `status` `TEXT NOT NULL`
- `metadata_json` `TEXT NOT NULL`
- `created_at` `TEXT NOT NULL`

## 20. `trace_node` `V3/V4`

字段：

- `id` `TEXT PK`
- `trace_id` `TEXT NOT NULL`
- `parent_node_id` `TEXT NULL`
- `label` `TEXT NOT NULL`
- `op_type` `TEXT NOT NULL`
- `symbol_id` `TEXT NULL`
- `file_path` `TEXT NULL`
- `line_start` `INTEGER NULL`
- `line_end` `INTEGER NULL`
- `input_shape_json` `TEXT NULL`
- `output_shape_json` `TEXT NULL`
- `metadata_json` `TEXT NOT NULL`

说明：

- 这是未来 tensor flow 和 shape 可视化的核心节点表

## 21. `trace_edge` `V3/V4`

字段：

- `id` `TEXT PK`
- `trace_id` `TEXT NOT NULL`
- `source_node_id` `TEXT NOT NULL`
- `target_node_id` `TEXT NOT NULL`
- `edge_type` `TEXT NOT NULL`
- `metadata_json` `TEXT NOT NULL`

`edge_type` 建议值：

- `data_flow`
- `control_flow`
- `residual`

## 引用对象规范

所有解释、笔记、测验、memory、outline 都要尽量使用统一引用对象。

建议：

```json
{
  "kind": "code_chunk",
  "id": "chunk_123"
}
```

候选 kind：

- `paper`
- `paper_section`
- `paper_chunk`
- `repo`
- `code_file`
- `code_symbol`
- `code_chunk`
- `concept`
- `explanation`
- `quiz`
- `trace`
- `trace_node`

## 为什么不要把所有数据都揉进 JSON

因为后面系统必须支持：

- 按概念搜索
- 按函数搜索
- 找用户在哪个 symbol 上反复卡住
- 找哪些 concept link 置信度低
- 找哪些 shape 题老答错

如果都只塞 JSON，后面会非常难用。

因此原则是：

- 主查询维度放列
- 辅助上下文放 JSON

## 索引建议

V1 建议至少建这些索引：

- `paper.workspace_id`
- `repo.workspace_id`
- `paper_chunk.paper_id`
- `code_file.repo_id`
- `code_symbol.repo_id`
- `code_symbol.file_id`
- `code_chunk.repo_id`
- `code_chunk.symbol_id`
- `concept.workspace_id`
- `concept_link.workspace_id`
- `concept_link.concept_id`
- `note.workspace_id`
- `learning_event.workspace_id`
- `learning_memory.workspace_id`
- `learning_memory.category`
- `quiz.workspace_id`
- `task.workspace_id`

## V1 必须先落地的表

如果要压缩工作量，第一批先做：

- `workspace`
- `paper`
- `paper_section`
- `paper_chunk`
- `repo`
- `code_file`
- `code_symbol`
- `code_chunk`
- `concept`
- `concept_link`
- `outline_node`
- `explanation`
- `note`
- `learning_event`
- `learning_memory`
- `task`

## V2 再增强的字段

V2 可以增强：

- `learning_memory.category`
- `quiz`
- `quiz_attempt`
- 更细的 `concept_link.link_type`
- 用户偏好和卡点标签

## V3/V4 再新增的表

- `trace`
- `trace_node`
- `trace_edge`

## 结论

MetaCode 的数据模型必须服务“学习闭环”，而不只是服务“聊天”。

真正关键的不是把论文、代码、笔记都存下来，而是把下面这些关系存下来：

- 用户看了什么
- 用户问了什么
- 系统解释了什么
- 用户错在哪里
- 错误属于哪种断层
- 哪些概念已经和哪些代码位置建立了稳定映射
- 未来 trace 和可视化怎么挂回这些对象

只有这样，MetaCode 才有机会真的解决你说的那种：

**“看了很多，但没有真正学会，也不知道到底卡在哪”的不爽感。**
