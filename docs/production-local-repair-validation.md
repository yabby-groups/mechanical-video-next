# 局部修订与正式导出回归

从 `main` 的 `e6c62a7fc1fc810836da8a4a14a7cd43b365a5ee` 开始。暂存区为空，已有两个未跟踪的选题登记文件。历史 SHA `52e82d2` 在当前仓库无法解析。

六秒三镜夹具复用了旋风除尘器的两段存档画面、CosyVoice 句级录音和 V7 配乐。中间一镜用实际 Blender 渲染。命令、输入夹具、预演报告和耗时保存在本地 `work/local-repair-regression/`。普通沙箱运行 Blender 遇到 `GRAPHICS_INIT_ERROR (SIGABRT)`，渲染验证使用本机 Blender。Token 未测。

## 定向预演

```sh
export UV_CACHE_DIR=work/uv-cache
fixture=work/local-repair-regression/mvn-local-repair-fixture
cache=work/local-repair-regression/cache
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit stale.json --preview-shot detail
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit stale.json --preview-range 2.8 3.2
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit stale.json --preview-shot pickup
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit stale-shared.json --preview-shot detail
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit stale-target-evidence.json --preview-shot detail
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit stale-target-scene.json --preview-shot detail
```

修复前前两条命令分别在 0.08 和 0.09 秒因无关镜头的 `Timeline source is missing or changed: …/action-0.py` 退出。修复后单镜实际渲染并于 2.61 秒完成，范围预演命中画面缓存并于 0.22 秒完成。其余四条仍报错，分别定位到 `pickup` 的动作文件、`detail` 共享的动作文件、`detail` 的研究文件和 `detail` 的场景依赖。

持有 `work/production.lock` 时另起进程运行下列命令。修复前等了 2 秒仍未退出，释放锁后命中机械和画面缓存。修复后两项缓存仍命中，持锁期间 0.463 秒返回。

```sh
uv run --no-sync python -m mechanical_video_next produce --episode productions/cyclone-dust-separator/v2 --work-dir work/local-repair-validation/cyclone-mechanics --preview-shot tangent
```

## 正式入口和完整候选

```sh
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache"
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit retake-proof.json --preview-shot detail
uv run --no-sync python -m mechanical_video_next produce --episode "$fixture" --work-dir "$cache" --edit retake-proof.json
uv run --no-sync python -m mechanical_video_next produce --episode work/local-repair-regression/mvn-local-repair-normal --work-dir work/local-repair-regression/cold-final-cache
```

- 修复前普通正式入口和摄影换版 `--edit retake.json` 都在旁白测量处退出，耗时 66.08 和 3.26 秒。错误为 `Subtitle timing belongs to a different recording: v2-01`。字幕绑定的原句来自 MPS，当下配置使用 CPU。夹具工作目录用已存档的原 PCM 和收据建立测量收据，复用时继续验证句级收据、字幕绑定和 PCM 内容。
- 修复后基准、单镜预演和摄影换版正式导出依次耗时 18.14、1.69 和 11.40 秒。正式导出中前后两镜命中缓存且片源 SHA 相同，`detail` 重渲 12 帧，Blender 用时 1.366 秒。连续 PCM、测量收据、混音、前版 MP4 和 SRT 保持原 SHA-256。候选采用了相同的 AAC 包哈希和 SRT 哈希。
- 普通正式入口使用空工作目录，以当前配置进入旁白测量、混音和完整合成，21.69 秒导出 `output/mvn-local-repair-normal/fixture-cold-candidate.mp4`。
- `output/mvn-local-repair-fixture/fixture-camera-v2-candidate.mp4` 和普通候选均通过下列 FFmpeg 命令，实测 1920×1080、180 帧、6.000 秒。摄影换版的两个字幕 cue 与前版一致。帧对 `[83, 84]` 和 `[95, 96]` 通过解码画面顺序和片源匹配检查。长看和听审状态为 `UNKNOWN`。逐镜 SHA、AAC、SRT 和切点记录见 `work/local-repair-regression/export-verification.log`。

```sh
ffmpeg -v error -xerror -i output/mvn-local-repair-fixture/fixture-camera-v2-candidate.mp4 -map 0:v:0 -map 0:a:0 -f null -
ffmpeg -v error -xerror -i output/mvn-local-repair-normal/fixture-cold-candidate.mp4 -map 0:v:0 -map 0:a:0 -f null -
```

## 共享依赖和同名候选

```sh
shared=work/local-repair-regression/mvn-local-repair-shared
uv run --no-sync python -m mechanical_video_next produce --episode "$shared" --work-dir "$cache"
uv run --no-sync python -m mechanical_video_next produce --episode "$shared" --work-dir "$cache" --edit retake.json
```

保留原剪辑和原场景文件，用同一时间轴的 `--edit` 引用换版场景和共享文件，基准及换版用时 17.05 和 14.70 秒。前两镜重新渲染，分别耗时 5.274 和 1.607 秒。第三镜、旁白和混音命中，AAC 和 SRT 哈希与基准一致。两次指定相同文件名，输出按内容哈希另存，旧 MP4 的 SHA-256 复核一致。换版候选通过完整音画解码。这个路径使用原版片段的已登记规则重新检查候选，直接覆盖原路径而使原登记签名失效时仍需用于该版本的有效规则。
