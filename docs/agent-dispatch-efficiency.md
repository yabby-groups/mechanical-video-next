# Native Producer dispatch contract

日常沿用 [制作契约](production-contract.md)。当前会话是唯一总制片，亲自决定选题、文案、导演与最终交付。只拆分有独立产出的工作。简单题材可以单人完成，复杂题材让机械核验、辅助研究和独立审片分担。各角色回传证据位置和实际覆盖，避免多次重读、交接和重复生成。历史账本的内容和媒体继续按其固定版本恢复。

## Routing and concurrency

| Responsibility | Model | Reasoning effort |
| --- | --- | --- |
| Producer | gpt-6.2-sol | high |
| 机械核验、CAD、动画、导演剪辑与独立审核 | gpt-6.2-sol | high |
| 运营与辅助研究、资料整理、资产查找 | gpt-6-luna | medium |

上表是 MIXED。按需要使用 Codex 原生角色，默认最多两个助手并行。一个渲染锁只运行一个 Blender。写入责任按文件或镜头分开，独立 QA 对实际媒体给出时码、可见问题与未覆盖项。

在仓库根目录运行 `uv run python scripts/model_mode.py mixed`。末尾也可用 `luna`（全 Luna Medium）、`sol`（全 Sol High）或 `astra`（全 GPT-6.3-Astra Persistent）。例如 `uv run python scripts/model_mode.py sol --role qa` 只调整独立审核。加 `--dry-run` 只看拟改值。脚本只改本库 `.codex/config.toml` 和 `.codex/agents/*.toml` 现有模型字段，供新会话和新角色使用。原稿、镜头、声轨、缓存与运营资料独立保存。用户要求临时切换时，保留本机选择，不把它夹带进作品提交。

当前会话的模型不会因配置落盘自动切换。在客户端选择对应模型和档位，或加载项目配置打开新会话后说“继续未完成的视频”。用 `uv run python scripts/model_mode.py --expect mixed` 核验当前会话；可加 `--thread 子会话ID --role qa` 核验指定工作。只读本机最近一次原生 turn_context 的模型与档位。DIFFERENT 即不一致，UNKNOWN 即未核到。随时可看新的原生可选模型表，目标不可用要明说。切换前保存本集工作和实际进展，不臆测上游供应商内部路由。

For v4, ask Research to explore credible story candidates before assigning
mechanism analysis. Assign ViralResearch a concrete audience or expression
question when helpful. Asset checks visual relevance and rights against the
selected story. CAD and Animation solve evidence-supported shots. Editor
develops picture, speech and sound together. QA records scientific findings
and creative observations independently for the exact moving edit.

For current Producer-directed work, preserve the requested mechanical object and
question, and verify the specific mechanism first. On historical tasks with a
local-first reference plan, check the current `viral-analysis` handoff. Use
ViralResearch for a specific public search or viewing gap when delegation helps.
Its output is the assigned viewing evidence and transferable techniques in
`viral-analysis`. The Producer selects and implements techniques in the Blueprint.
Reuse a sufficient current handoff or matching cached observations directly.
For direction version 1, assign QA one bounded review of the complete moving
workprint with any applied reference techniques. Reuse the same reviewer for a
localized follow-up. The Producer resolves edit and render choices.

## Before each spawn

1. Check whether a deterministic existing tool can perform the work, and whether existing evidence or output already answers it with matching content hashes and versions. Check what inputs actually changed.
2. Batch compatible work, check active assignments for duplication, and use parallelism only for independent work. Preserve independent QA rather than combining it with production.
3. Specify responsibility, exact input paths and hashes, relevant timecodes, owned output path, and verification method. Supply compact context and the relevant immutable handoff, not the full conversation history; use `fork_turns="none"` when supported.
4. Reuse research only when topic, concrete mechanism, source content hashes and research versions match; retain timestamps and freshness limits. An input change invalidates affected evidence and dependent QA. Repair only the affected delta and preserve prior results and defect history.

Luna collects bounded source or asset evidence and reports unknowns; complex conflicting mechanical evidence goes to Sol for resolution. After repeated Terra failure, submit the evidence, attempted strategies and relevant diff to Sol for diagnosis; do not repeat an unchanged failure or lower acceptance requirements.

Record assignments, starts, completions, errors and measured counters through existing `agent_runs` and event mechanisms. Use available actual telemetry; token and cost values are `null` when unavailable. Bind outputs through existing versioned, hash-checked handoffs. A successful start or technical check does not itself establish perceptual or mechanical acceptance.

## Production invariants

For existing ledgers pinned to `media_policy_version=1`, use asset-first hybrid v1 within the roles and routing above. Research and Asset search the applicable material tiers per shot. Producer reuses matching hash-bound evidence and generates missing material. Verified native 3D or independently observed licensed real-mechanism footage supplies core evidence, with full provenance and independent QA. [Historical asset-first hybrid v1](asset-first-media.md)

For existing ledgers pinned to 3D-only, follow their scene, spatial motion and render provenance requirements, source and product correspondence, independent QA, studio style, Neil narration, subtitles, cover ratios, cleanup and five-goal growth evidence. New episodes follow the current production contract. [Production contract](production-contract.md)
