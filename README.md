<div align="center">

# 政策问答助手

**用日常语言提问，带着出处读政策。**

[上手体验](#上手体验) · [快速启动](#快速启动) · [工作原理](#工作原理) · [效果评估](#效果评估) · [常见问题](#常见问题)

</div>

“我符合申请条件吗？”“需要准备哪些材料？”“哪一条写了截止日期？”

读一份几十页的政策文件，最费时间的往往是找到那几句关键条款。政策问答助手可以在已导入的资料中查找相关内容，整理成带编号的回答。展开回答下方的**政策依据**，就能看到文件名、原文摘录，以及可用的章节和页码。

适合查阅政策文件、办事指南和规章制度，也适合用来学习检索增强生成（RAG）。

## 上手体验

启动项目后，找一份可以公开分享的办事指南，试试下面三步。

1. **导入文档**　进入「后台管理 → 知识库」，填写主题并上传 PDF。等文档状态变为 `ready`。
2. **提出问题**　点击「返回问答」，用自己的话询问办理条件、材料清单或时间要求。
3. **核对依据**　展开回答下方的引用，核对原文中的适用对象、时间限制和例外条款。

| 想了解什么 | 可以这样问 |
| --- | --- |
| 申请资格 | 哪些人可以申请？哪些情况不符合条件？ |
| 准备材料 | 首次办理和续办分别需要哪些材料？ |
| 办理时间 | 提交申请的截止日期和审核时限分别是什么？ |
| 核实细节 | 文件有没有明确规定可以委托他人办理？ |

> [!TIP]
> 试着问一个文件中没有提到的问题。默认问答模式下，如果检索不到足够的证据，或回答缺少有效引用，系统会提示依据不足。核对重要事项时，请以最新有效的正式文件为准。

## 快速启动

建议使用 Python 3.10 或 3.11、Node.js 22 LTS 和 MySQL 8。另需一个同时支持对话生成和文本向量化的 OpenAI 兼容 API 服务。本地开发默认使用 Milvus Lite，无需单独启动向量数据库服务。

### 1. 创建数据库

在 MySQL 中执行以下语句，业务表由后续初始化脚本创建。

```sql
CREATE DATABASE IF NOT EXISTS gov_rag CHARACTER SET utf8mb4;
```

### 2. 安装后端依赖

在项目根目录打开第一个终端。建议先激活独立的 Python 虚拟环境。

```sh
cd backend
python -m pip install -r requirements.txt
```

首次运行时，将 [配置模板](backend/.env.example) 复制为同目录下的 `.env`。已有配置时，保留原文件并按需补充。

| 配置项 | 填写说明 |
| --- | --- |
| `DATABASE_URL` | MySQL 连接串，格式为 `mysql+pymysql://用户名:密码@主机:端口/gov_rag?charset=utf8mb4` |
| `OPENAI_BASE_URL` | 手动添加此项，填写你信任的服务商提供的 API 基础地址，通常以 `/v1` 结尾 |
| `OPENAI_API_KEY` | 与上述地址配套的 API 密钥，仅在后端配置 |
| `OPENAI_MODEL` | 用于问答、问题改写和可选模型评审的模型名称 |
| `OPENAI_EMBEDDING_MODEL` | 文档和问题共用的向量模型，支持 `text-embedding-3-small` 或 `text-embedding-3-large` |
| `MILVUS_URI` | 留空使用本地 Milvus Lite，连接独立部署的 Milvus 时填写服务地址 |
| `UPLOAD_PATH` | 默认 `data/upload`，相对于 `backend`。旧配置如为 `data/uploads`，可改为新路径，已入库的原件仍按数据库记录定位 |
| `MINERU_TIER` | 本地 MinerU 4.0.12 解析模式，默认 `flash`。可按需选择 `basic`、`standard` 或 `advanced` |

> [!IMPORTANT]
> 请在填写密钥前明确设置 `OPENAI_BASE_URL`。当前代码默认使用第三方中转服务。本地保存索引时，文档片段、问题及相关证据仍会按需发送到配置的模型服务，可能产生费用。请先确认资料允许外发，并避免将密钥、上传文件或本地索引提交到公开仓库。

### 3. 启动后端

在第一个终端的 `backend` 目录中执行以下命令。

```sh
python -m scripts.init_db
python -m uvicorn main:app --reload --port 8000
```

保持终端运行。后端启动后，可在本机 `8000` 端口的 `/docs` 查看交互式接口文档。

### 4. 启动前端

在项目根目录打开第二个终端。

```sh
cd frontend
npm ci
npm run dev
```

打开终端显示的 **Local** 地址即可进入问答首页。Vite 默认使用 `5173` 端口，并把 `/api` 请求转发到后端。

## 工作原理

系统先从文档中找出与问题相关的段落，再把这些段落交给模型生成回答。这个过程称为检索增强生成。

```mermaid
flowchart TD
    A[上传 PDF] --> RAW[保存原件到 raw]
    RAW --> MD[本地 MinerU 转为 Markdown 并保存到 md]
    MD --> B[读取 Markdown 按页和章节切分父子块]
    B --> C[(MySQL 保存原文分块)]
    B --> D[(Milvus 保存子块向量)]
    Q[用户提问] --> R[按需改写问题]
    R --> V[语义检索]
    R --> K[关键词检索]
    D --> V
    C --> K
    V --> F[合并排名与去重]
    K --> F
    F --> G[可选重排序与证据筛选]
    G --> H{证据是否充足}
    H -->|是| I[补充上下文并生成回答]
    H -->|否| N[提示依据不足]
    I --> J{引用编号是否有效}
    J -->|是| M[展示回答与原文摘录]
    J -->|否| N
```

三个设计决定了读者最终能看到什么。

- **兼顾原词和近义表达。** BM25 擅长匹配文件名、术语和关键词，向量检索可以找到措辞不同但含义接近的段落。系统用 RRF 合并两路排名。
- **找到一句话，再读它的上下文。** 检索时先定位较短的子块，生成回答时再读取对应的父块，帮助模型同时看到前提、条件和例外。
- **保留当时的证据。** 系统会校验引用编号，并随会话保存引用摘录。重新打开历史会话时，仍可查阅当时的依据。编号校验只能确认来源存在，具体结论仍需对照原文判断。

## 效果评估

在「后台管理 → RAG 评估」中，可以用同一组问题比较四种检索方案。建议每次只改变一个条件，观察哪些问题的答案、引用和耗时发生了变化。

| 模式 | 主要变化 | 适合观察 |
| --- | --- | --- |
| `vector` | 仅使用语义检索 | 换一种说法能否找到相同条款 |
| `hybrid` | 加入 BM25 和排名融合 | 文件名、编号和专业术语能否被找到 |
| `hybrid_rerank` | 对候选段落重新排序 | 最相关的条款能否排到前面 |
| `full` | 增加证据阈值和有效引用要求 | 资料不足时能否合理拒答 |

评估检索效果时，先为测试题标注期望命中的分块 ID。未标注时，当前实现会把 Recall@K 记为 1，不能据此判断检索质量。页面中的“幻觉率”根据引用覆盖情况估算，不能直接当作事实错误率。

<details>
<summary><strong>开发者指南</strong> · 源码入口与接口说明</summary>

| 想了解的部分 | 源码入口 |
| --- | --- |
| Vue 3、TypeScript 与页面路由 | [前端页面](frontend/src/views) · [路由](frontend/src/router.ts) |
| FastAPI 请求与响应 | [接口层](backend/app/api) · [数据结构](backend/app/schemas) |
| 文档解析、分块与索引 | [文档服务](backend/app/services/document) |
| 混合检索与重排序 | [检索服务](backend/app/services/retrieval) |
| 问答、拒答与引用校验 | [问答服务](backend/app/services/rag) · [提示词](backend/app/prompts) |
| 评估任务与指标计算 | [评估服务](backend/app/services/evaluation_service.py) |

向 `POST /api/chat/stream` 发送 JSON 即可发起问答。

```json
{
  "question": "首次办理需要提交哪些材料？",
  "filters": {},
  "debug": false
}
```

接口通过 SSE 发送处理状态（`status`）、回答片段（`token`）和完成信息（`done`）。后端先生成完整回答并检查引用，再分段推送正文。完成事件包含会话 ID、引用、拒答状态和耗时。异常通过 `error` 事件返回。

调试时可以把 `debug` 设为 `true`，查看改写后的问题、两路检索结果和最终证据。评估任务的逐题结果可从 `GET /api/evaluation/runs/{run_id}` 返回的 `results` 读取。

</details>

## 常见问题

<details>
<summary><strong>上传成功后，为什么还查不到内容？</strong></summary>

只有 `ready` 状态的文档参与检索。原件保存在 `backend/data/upload/raw/<文档ID>.pdf`，转换结果保存在 `backend/data/upload/md/<文档ID>/document.md`，图片按需保存在同级 `images/`。Markdown 中的分页注释用于还原 PDF 页码。

若显示 `failed`，请按错误提示处理后点击「重试」。转换失败时会保留原件，重试会重新解析。向量化失败时会复用已保存的 Markdown。重建索引只使用已入库的分块。删除文档时会一并清理原件、转换结果和索引。

</details>

<details>
<summary><strong>能读取扫描版 PDF 吗？</strong></summary>

仅支持 PDF，默认单个文件上限为 20 MB。MinerU 自动判断是否需要 OCR。扫描件和更高质量的解析模式可能需要额外模型，首次使用时请确保模型缓存目录可读写，且能下载所需权重。解析在本机进行，向量化仍使用配置的模型服务。

</details>

<details>
<summary><strong>没有下载重排序模型，能使用问答吗？</strong></summary>

可以。重排序模型从本地加载，加载失败时保留融合排名。也可以在后端配置中设置 `ENABLE_RERANKER=false`。文档向量化和回答生成仍需要可用的模型服务。

</details>

<details>
<summary><strong>前端能打开，但接口提示连接被拒绝怎么办？</strong></summary>

确认后端终端仍在运行，并检查 `/docs` 能否打开。如果修改过后端端口，请同步调整 [Vite 代理配置](frontend/vite.config.ts)。修改 `.env` 后需要重启后端。

</details>

---

**第一次使用？** 从一份你熟悉的公开文件开始。问一个你已经知道答案的问题，再展开引用，看看系统找到了哪一段。
