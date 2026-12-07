# UC14 · six-addresses — 发布总表

| 项 | 值 |
|---|---|
| 篇目 | UC14 · `Orchestrating Agents: Same Agent, Six Addresses` |
| slug | `six-addresses` |
| 用例目录 | `usecases/14-six-addresses/` |
| 写稿 / 计划发布 | 2026-12-06（周日）夜备齐 → **2026-12-07（周一）10:15 启动发布，10:30 前发完** GMT+8（Pin 12-06 20:16 指令） |
| 状态 | `review` — 全文与物料已备齐，等 Pin 对 review 预览点头；**Pin 明确点头前不发布任何渠道** |
| 事实源 | strands-agents 1.63.0 / amazon.nova-pro-v1:0 / us-east-1 / Python 3.11 |
| 对外渠道 | **Dev.to + AWS Builder Center 两个**（2026-11-18 永久政策，无 Medium） |
| 单一真相源 | xiongpin.dev（Hugo 主站，照常 push，不算对外分发版本） |

## 三渠道 URL（发布后回填）

| 渠道 | URL | 状态 |
|---|---|---|
| 主站 canonical | `https://xiongpin.dev/posts/six-addresses/` | 待发布（主站稿已就位，`draft: false`） |
| Dev.to | `https://dev.to/pinxiongcn/orchestrating-agents-same-agent-six-addresses-<DEVTO_ID>` | 待发布（`publish/devto.md` 已就位，正文图绝对 URL） |
| Builder Center | `https://builder.aws.com/content/<BC_ID>/orchestrating-agents-same-agent-six-addresses` | 待发布（`publish/six-addresses.md` 已就位） |

回填位置：`writing-lab/distribution/six-addresses-slack.md` 三版文案、本表、私有 `PIPELINE_STATE.md` 的 D+0 台账。

## 门禁命令

```bash
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/check_publish_gate.py \
  six-addresses --usecase 14-six-addresses
python3 ~/.workbuddy/skills/tech-article-writing/assets/tools/final_check.py \
  usecases/14-six-addresses/article.md
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/build_devto.py --check \
  /Users/pinxiong/Documents/Important/strands-in-action/usecases/14-six-addresses
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/build_covers.py --slug six-addresses --check
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/check_review_delivery.py --usecase 14-six-addresses
hugo -D --destination /tmp/hb-check --quiet
```

退出码非 0 禁止发布；`stage` 改成 `published` 之前必须复跑一次。

## Review 交付（个人空间 Articles）

review_space: personal
review_parent_id: WSdrEHYYl12wXeBtcyWUSa
review_link: https://www.workbuddy.cn/space/d/yI5zg8EOHHt0NEdGd3XTzN

- 空间：`我的资料`（`category=personal`，`spaceId=UOWSifTrleC627AtB70WBF`），**不是团队空间**。
- 目录：`Articles` 文件夹（`nodeId=WSdrEHYYl12wXeBtcyWUSa`）。
- 上传后 `node-info` 复核 `parentId`，并把节点可点击链接回填本字段与对话。
- 机器校验：`check_review_delivery.py --usecase 14-six-addresses`。

## 物料清单

| 物料 | 路径 |
|---|---|
| 母本 | `usecases/14-six-addresses/article.md`（22972 字符，≤40000） |
| Dev.to 稿（图片绝对 URL） | `publish/devto.md` |
| Builder Center 稿 | `publish/six-addresses.md` |
| 主站稿 | `pinxiong.github.io/content/posts/six-addresses.md` |
| 三视角 + 结构对齐裁决 | `review/review-synthesis.md` |
| 本地预览 | `review/article-preview.html`（上传资料库 Articles） |
| Slack A/B/C | `writing-lab/distribution/six-addresses-slack.md`（只列 BC / Dev.to 两条） |
| 机制图 3 张 | `static/images/six-addresses/F1-*.png` / `F2-*.png` / `F3-*.png`（SVG 源 + 2880 宽 PNG） |
| 封面 3 套 | `static/images/six-addresses/cover.png` / `cover-devto.png` / `cover-medium.png`（BC 头图源） |

## 图片 URL 三套路径（2026-12-01 UC12 404 事故后硬规则）

- 母本 / 主站稿 / BC 稿：`/images/six-addresses/...`（BC 由 `publish.py` 上传替换）
- `publish/devto.md`：`https://xiongpin.dev/images/six-addresses/...`（绝对 URL，`build_devto.py --check` 与门禁机械拦截）
- 发布后按浏览器实际 `img src` 逐张核验正文图 HTTP 200 且为真实图像

## 证据口径

| 实验 | 关键数字 | 来源 |
|---|---|---|
| e1 单次请求 | 6 地址全部 tool_calls=1 / end_turn / 4 messages / 1 构造；6 次 model call | `evidence/e1-same-agent.json` |
| e2 三轮对话 | per_request `4,4,4` 构造 3；long_lived `4,8,12` 构造 1；6 次 model call | `evidence/e2-state-carryover.json` |
| e3 八次请求 | 构造 8 vs 1；messages 4→4 vs 4→32；74.32s vs 72.19s；16 次 model call | `evidence/e3-cold-start.json` |
| e4 配置契约 | 6 地址同 hash `862da4239cf0`；drift `fd1f68a1ca36` 检出；1 次 model call | `evidence/e4-config-contract.json` |
| e5 超时 | 真实 slow tool 1 次（4 messages）；fixture 状态 0 vs 4（**0 model call**） | `evidence/e5-timeout.json` |
| e6 决策树 | 6 地址 × 4 维度矩阵（**确定性 fixture，0 model call**） | `evidence/e6-decision-tree.json` |

**诚实边界**：本 bench 没有真的部署到六个 AWS 服务，六个地址由本地 entrypoint 复现调用契约；官方定位来自 Strands 文档并带 URL。正文 `What this experiment does not cover` 已写明。
