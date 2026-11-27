# UC11 · Orchestrating Agents: When the Boundary Moves, So Do the Guarantees

状态：**ready_to_publish，等 21:30–22:30 GMT+8 窗口发布**。正文、7 组真实 Bedrock 实验、4 个逐字 SDK 源码块、三套深蓝封面与两件发布物料已落盘；三类独立评审与门禁结果见下方。

> 按 Pin 2026-11-18 永久政策：**对外分发只发 Dev.to + Builder Center 两个渠道**，不再写 Medium 版本、不做 Import、不回填 `<MEDIUM_URL>`。主站是单一真相源与 canonical 目标，照常 push，不算对外分发版本。Slack 文案链接块只列 BC / Dev.to 两条（2026-11-10 口径，不放主站 Blog 链接）。

| 渠道 | 线上地址 | 状态 |
|---|---|---|
| 主站（canonical） | https://xiongpin.dev/posts/orchestrating-boundary/ | 待发布（`content/posts/orchestrating-boundary.md`，发布时翻 `draft: false` 并 push） |
| AWS Builder Center | `https://builder.aws.com/content/3MfeORBl7S9nmvPVDhya0PgXx9B/orchestrating-agents-when-the-boundary-moves-so-do-the-guarantees` | 待发布（`publish/orchestrating-boundary.md`，正文 20514 字符 < 40000 上限） |
| Dev.to | `https://dev.to/pinxiongcn/orchestrating-agents-when-the-boundary-moves-so-do-the-guarantees-o63` | 待发布（`publish/devto.md`，与 article.md 已 in sync） |

> Verified on 2026-11-26 against `strands-agents` 1.63.0, `a2a-sdk` 0.3.26,
> Python 3.11 and Bedrock in `us-east-1`. The model is `amazon.nova-pro-v1:0`.
> Every number in the article came out of a run; raw output lives in `evidence/`.

A local Graph calls a remote A2A write expert under a quota. The boundary
turns one write into four questions the caller cannot answer from the reply:
did it run, will a retry duplicate it, who owns the quota, what does a timeout
mean. Seven experiments show the write landing before the reply dies (E3),
blind retries double-spending quota (E2), `TaskState.failed` flattened to
`end_turn` (SDK mapping), a killed caller leaving the receipt alive (E7), and
the in-process baseline 5.45s faster with one failure mode instead of four
(E6). Only an idempotency key plus a readback makes cross-process retries safe.

## What the experiments show

| 组 | 脚本 | 问题 | 发现 |
|---|---|---|---|
| E1 | `src/e1_happy.py` | 跨进程混搭 happy path | R-001 key uc11-e1，quota 1/3，caller 84789 / remote 84796 两 PID，4446 tokens，19.89s |
| E2 | `src/e2_retry_keys.py` | 重试语义：key 是全部 | 同 key → 1 receipt / 1 quota / duplicate:true；异 key 盲重试 → 2 receipts / 2 quota，12.8s |
| E3 | `src/e3_timeout_write_landed.py` | 超时意味着什么 | A2AClientTimeoutError(2s)，异常时刻 R-001 已在盘上（phase=written_before_reply），quota 已扣 = unknown 状态 |
| E4 | `src/e4_readback_recovery.py` | unknown 之后怎么办 | readback 找到 receipt；同 key 重试 duplicate:true，quota 仍 1/3，26.06s |
| E5 | `src/e5_quota_exhaustion.py` | 配额在边界哪一侧 | quota=2 打满后第三次写 "quota exhausted: 2/2 writes used"（outcome=returned）；重试首 key → duplicate:true 不撞配额，11.73s |
| E6 | `src/e6_when_not_to_mix.py` | 什么时候不要混搭 | 本地 9.19s vs 混搭 14.64s（+5.45s）；失败模式 1 vs 4；本地写不进 receipts，混搭写过边界 |
| E7 | `src/e7_caller_crash.py` | 单一范式做不到什么 | child SIGKILL 后 receipt（key e7）存活，新 caller readback 读回，15.21s |

SDK 逐字源码块 4 个（`evidence/source-blocks.md`，`src/gen_source_blocks.py` 可再生）：
`_STATE_TO_STOP_REASON`（failed→end_turn）、`A2AAgent.__init__`（endpoint+timeout）、
`A2AAgent.__call__`/`invoke_async`、`A2AServer.__init__`。

## Files

- 正文：`article.md`（唯一真相源，四份稿件由它派生）
- 脚本：`src/common.py`、`src/remote_server.py`、`src/e1_*.py` … `src/e7_*.py`、`src/gen_source_blocks.py`
- 证据：`evidence/e{1..7}-*.txt` 与同名 `.json` 共 7 组，另 `evidence/source-blocks.md`
- 渠道稿：`publish/devto.md`（一段一行）、`publish/orchestrating-boundary.md`（BC，20514 字符）、`content/posts/orchestrating-boundary.md`（主站，发布时翻 draft）
- 封面：`static/images/orchestrating-boundary/` 三套 SVG + PNG（1400×788 / 1200×504 / 1400×788，cover-medium.png 为 BC 头图源）
- 物料：`writing-lab/distribution/orchestrating-boundary-slack.md`（只列 BC / Dev.to 两条，链接发布后回填）

## Run order

`Try it yourself` 首屏给了完整仓库地址。七条命令一次一条执行；每条脚本自己
`reset_state()` 并独立起 remote server（端口 9254–9260），因此**不要并行跑**
（共享 `/tmp/uc11-boundary` 状态目录）。UC11 与 UC06–UC10 共用
`data/brief-input.json`，逐字节相同。

## 发布后必做（由发布档执行）

1. 主站 `draft: false` + push；Dev.to 发布；BC 发布
2. BC 三判据：正式 `/content/` URL 200 + 标题正确 + og:image 目标封面；`verify_live_covers.py` ALL PASS
3. 回写 `PIPELINE_STATE.md`：`stage=published` / `published_at` / `last_published_date=收口日`
4. 回填 `https://builder.aws.com/content/3MfeORBl7S9nmvPVDhya0PgXx9B/orchestrating-agents-when-the-boundary-moves-so-do-the-guarantees` / `https://dev.to/pinxiongcn/orchestrating-agents-when-the-boundary-moves-so-do-the-guarantees-o63` 至本文件与 Slack 文案；记 D+0 台账
5. 无 Medium 任何动作
