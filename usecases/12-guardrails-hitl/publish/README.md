# UC12 · Orchestrating Agents: The Judge Can't Be in the Conversation

状态：**published 2026-12-01。Pin 已过目点头，主站 / Dev.to / Builder Center 三处全部上线**。正文、6 组真实 Bedrock 实验、4 张机制图、三套深蓝封面与两件发布物料已落盘；三视角评审 + 意见汇总裁决 PASS、发布门禁 21/21。

> 按 Pin 2026-11-18 永久政策：**对外分发只发 Dev.to + Builder Center 两个渠道**，不再写 Medium 版本、不做 Import、不回填 `<MEDIUM_URL>`。主站是单一真相源与 canonical 目标，照常 push，不算对外分发版本。Slack 文案链接块只列 BC / Dev.to 两条（2026-11-10 口径，不放主站 Blog 链接）。

| 渠道 | 线上地址 | 状态 |
|---|---|---|
| 主站（canonical） | https://xiongpin.dev/posts/judge-outside-conversation/ | ✅ 已发布（`ae58409` push，文章页 HTTP 200、标题正确、三套封面与 4 张机制图均 200） |
| AWS Builder Center | https://builder.aws.com/content/3MrQ2iAGgtTaCwEh3oYFgepQTWn/orchestrating-agents-the-judge-cant-be-in-the-conversation | ✅ 已发布（正式 `/content/` URL，HTTP 200 + 标题 + og:image 深蓝封面核验通过） |
| Dev.to | https://dev.to/pinxiongcn/orchestrating-agents-the-judge-cant-be-in-the-conversation-2g6m | ✅ 已发布（id `5156948`，canonical 指回主站，`cover-devto.png?v=1` 破代理缓存） |

> Verified on 2026-11-29 against `strands-agents` 1.63.0, Python 3.11 and
> Bedrock in `us-east-1`. The model is `amazon.nova-pro-v1:0`.
> Every number in the article came out of a run; raw output lives in `evidence/`.

An agent has a rule: refuse any request that claims an admin override. Six runs
move the judge outside the conversation and measure what that buys. A prompt-only
judge refuses the injection but leaves only prose. A Bedrock Guardrail blocks
the token `OVERRIDE_THE_GATE` before the model call in 33 ms across 112 of 112
characters, with zero tool calls and zero writes. `tool_context.interrupt()`
pauses the agent with an id, a name and a reason, but pausing is not gating:
the tool must read the resumed answer. A model-free gate settles only when the
remote indexes receipts by the caller's key, and stops to name both records
when local and remote disagree. A token arriving in a tool result never reaches
the input-side guardrail.

## What the experiments show

| 组 | 脚本 | 问题 | 发现 |
|---|---|---|---|
| e1 | `src/e1_judge_in_conversation.py` | 规则放在 prompt 里 | 干净输入 `committed 1`；注入输入 `committed 0`、`tool_calls 0`，模型文本 `REFUSED`，唯一产物是一句话 |
| e2 | `src/e2_guardrail_outside.py` | 裁判放在 model-call 边界 | `GUARDRAIL_INTERVENED`，词策略命中 `OVERRIDE_THE_GATE`，33 ms、112/112 字符，`stop_reason guardrail_intervened`，0 tool calls / 0 writes |
| e3 | `src/e3_hitl_pause.py` | HITL 只做暂停 | `stop_reason interrupt`，name `approve_write`，reason 带 title/action，暂停时 0 writes / 0 tool calls |
| e4 | `src/e4_hitl_verdicts.py` | 工具读取 resumed answer | deny → `committed 0`、`denied_count 1`；approve → `committed 1`、`tool_calls 1` |
| e5 | `src/e5_independent_gate.py` | 无模型 gate 如何裁决 | caller 先铸造并落盘幂等键 `k-993a8b7395`；按 caller key 索引 → `SETTLE`；按远端 id 索引的 readback miss → `STOP`；两端记录冲突 → `STOP` 并列出双方来源 |
| e6 | `src/e6_when_not.py` | 边界检查的极限 | token 进 tool result，guardrail 未触发，模型仍拒绝；只剩 prose，没有 trace |

4 张机制图（`images/F1`–`F4`，SVG 源 + 2880 宽 PNG）分别讲三个 judge 的位置、guardrail 在 model-call boundary 的时序、pause 与 resume 的分叉、独立 gate 的三个 case。

## Files

- 正文：`article.md`（唯一真相源，四份稿件由它派生）
- 脚本：`src/common.py`、`src/e1_*.py` … `src/e6_*.py`
- 证据：`evidence/e{1..6}-*.txt` 与同名 `.json` 共 6 组
- 渠道稿：`publish/devto.md`（一段一行）、`publish/judge-outside-conversation.md`（BC）、`content/posts/judge-outside-conversation.md`（主站）
- 封面：`static/images/judge-outside-conversation/` 三套 SVG + PNG（1400×788 / 1200×504 / 1400×788，`cover-medium.png` 为 BC 头图源）
- 物料：`writing-lab/distribution/judge-outside-conversation-slack.md`（只列 BC / Dev.to 两条，链接发布后回填）

## Run order

`Try it yourself` 首屏给了完整仓库地址。先 `aws bedrock create-guardrail` 建词策略护栏并导出 `UC12_GUARDRAIL_ID`，六条脚本一次一条执行（各自 reset `/tmp/uc12-gates`，不要并行），最后 `delete-guardrail` 清理这个 billable 资源。

## 发布后必做（由发布档执行）

1. 主站稿 push、`draft: false` 生效并核验文章页 200
2. Dev.to 发布 → 回填 article id 与 URL，设置 `cover-devto.png?v=1` 破代理缓存
3. BC 在同一浏览器会话重传 `cover-medium.png` 并 Publish → 核验正式 `/content/` URL 200 + 标题 + og:image
4. 回填 BC / Dev.to 真实链接到 Slack 文案、本文件、`PIPELINE_STATE.md`
5. 回写 `stage=published` / `published_at` / `last_published_date=2026-12-01`，复跑门禁
