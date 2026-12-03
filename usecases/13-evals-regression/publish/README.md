# UC13 · proving-regression — 发布总表

| 项 | 值 |
|---|---|
| 篇目 | UC13 · `Orchestrating Agents: It Got Worse, and I Can Prove It` |
| slug | `proving-regression` |
| 用例目录 | `usecases/13-evals-regression/` |
| 写稿 / 计划发布 | 2026-12-03（周四）**10:15 启动发布，10:30 前发完** GMT+8（Pin 08:10 改期，提前 15 分钟给发布过程留时间） |
| 状态 | `published` — 2026-12-03 10:15 定时发布档已完成主站、Dev.to、Builder Center 三渠道发布与线上核验；**Pin 2026-12-03 08:10 已对 review 预览明确点头**，`review_approved: true` 保留作审计。严禁重复发布任何渠道 |
| 事实源 | strands-agents 1.63.0 / amazon.nova-pro-v1:0 / us-east-1 / Python 3.11 |
| 对外渠道 | **Dev.to + AWS Builder Center 两个**（2026-11-18 永久政策，无 Medium） |
| 单一真相源 | xiongpin.dev（Hugo 主站，照常 push，不算对外分发版本） |

## 三渠道 URL（发布后回填）

| 渠道 | URL | 状态 |
|---|---|---|
| 主站 canonical | `https://xiongpin.dev/posts/proving-regression/` | 已发布，主站仓库 `4831a29`，`draft: false`，线上 200 |
| Dev.to | `https://dev.to/pinxiongcn/orchestrating-agents-it-got-worse-and-i-can-prove-it-4p4o` | 已发布，id `5171772`，线上 200，指定封面已修正 |
| Builder Center | `https://builder.aws.com/content/3MwbTaukoqJze1r1FK7kxtF1v3I/orchestrating-agents-it-got-worse-and-i-can-prove-it` | 已发布，线上 200，标题与深蓝封面核验通过 |

回填位置：`writing-lab/distribution/proving-regression-slack.md` 三版文案、本表、Dev.to `state.json`、私有 `PIPELINE_STATE.md` 的 D+0 台账。

## 门禁命令

```bash
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/check_publish_gate.py \
  proving-regression --usecase 13-evals-regression
python3 ~/.workbuddy/skills/tech-article-writing/assets/tools/final_check.py \
  usecases/13-evals-regression/article.md
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/build_devto.py --check
python3 ~/.workbuddy/skills/hands-on-series-pipeline/assets/tools/build_covers.py --slug proving-regression --check
hugo -D --destination /tmp/hb-check --quiet
```

退出码非 0 禁止发布；`stage` 改成 `published` 之前必须复跑一次。

## Builder Center 脚本解释器（硬规则）

`publish.py` 必须用 Python 3.14 绝对路径执行：

```bash
/Users/pinxiong/.workbuddy/binaries/python/versions/3.14.3/bin/python3 \
  ~/.workbuddy/skills/aws-builder-center-publish/scripts/publish.py \
  doctor --md publish/proving-regression.md \
  --images-dir /Users/pinxiong/Documents/Important/pinxiong.github.io/static/images/proving-regression \
  --cover cover-medium.png
```

系统 `python3` 是 3.9，跑 `publish.py` 会报 `SyntaxError: f-string expression part cannot include a backslash`（2026-12-03 实测）。`doctor` 须报「正文图片: 3 张；缺失 0」且封面路径正确，再以同解释器跑 `run`。`adopt_session.py` 被 macOS `Operation not permitted` 拦不等于登录态失效：`~/.agent-browser/builder-profile/Default/Cookies` 时间戳 2026-12-01 15:18，可能仍可复用。

## Review 交付（个人空间 Articles）

review_space: personal
review_parent_id: WSdrEHYYl12wXeBtcyWUSa
review_link: https://www.workbuddy.cn/space/d/0HxrruBhu5gB8e4gZH7MdX

- 空间：`我的资料`（`category=personal`，`spaceId=UOWSifTrleC627AtB70WBF`），**不是团队空间**。
- 目录：`Articles` 文件夹（`nodeId=WSdrEHYYl12wXeBtcyWUSa`），已用 `node-info` 复核 `parentId` 落位正确。
- 链接必须贴到对话里，Pin 点一下就能直接 review；`present_files` 只打开本地预览面板，不能替代链接。
- 机器校验：`check_review_delivery.py --usecase 13-evals-regression`。

## 物料清单

| 物料 | 路径 |
|---|---|
| 母本 | `usecases/13-evals-regression/article.md`（≤40000 字符） |
| Dev.to 稿（图片绝对 URL） | `publish/devto.md` |
| Builder Center 稿 | `publish/proving-regression.md` |
| 主站稿 | `pinxiong.github.io/content/posts/proving-regression.md` |
| 三视角 + 结构对齐裁决 | `review/review-synthesis.md` |
| 本地预览 | `review/article-preview.html`（上传资料库 Articles） |
| Slack A/B/C | `writing-lab/distribution/proving-regression-slack.md`（只列 BC / Dev.to 两条） |
| 机制图 3 张 | `static/images/proving-regression/F1-*.png` / `F2-*.png` / `F3-*.png`（SVG 源 + 2880 宽 PNG） |
| 封面 3 套 | `static/images/proving-regression/cover.png` / `cover-devto.png` / `cover-medium.png`（BC 头图源） |

## 图片 URL 三套路径（2026-12-01 UC12 404 事故后硬规则）

- 母本 / 主站稿 / BC 稿：`/images/proving-regression/...`（BC 由 `publish.py` 上传替换）
- `publish/devto.md`：`https://xiongpin.dev/images/proving-regression/...`（绝对 URL，机械断言已校验）
- 发布后按浏览器实际 `img src` 逐张核验正文图 HTTP 200 且为真实图像

## 证据口径

| 实验 | 关键数字 | 来源 |
|---|---|---|
| e1 退化 | v1 8/8、v2 5/8，退化 c5/c6/c7 | `evidence/e1-regression.json` |
| e2 重复 | 5 次、3 种文本（2/1/2）、committed `[1]`、0 flips | `evidence/e2-repeat.json` |
| e3 judge 冲突 | 3/3 冲突 | `evidence/e3-judge-vs-ledger.json` |
| e4 judge 偏差 | lenient 4/4、strict 0/4、ledger 1/4、4 个全变 | `evidence/e4-judge-bias.json` |
| e5 回归套件 | v1 4/4、v2 0/4（**确定性 fixture，无 model call**） | `evidence/e5-regression-suite.json` |
| e6 阈值 | `min_cases_to_separate=5`、0 flips（**算术，无新 model call**） | `evidence/e6-threshold.json` |
