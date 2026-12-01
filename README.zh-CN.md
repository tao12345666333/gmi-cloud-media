# gmi-cloud-media

[English](README.md) | 简体中文

一套面向批处理的配方和辅助脚本,用 [GMI Cloud](https://www.gmicloud.ai/) 推理引擎生成**图片、视频、音乐和语音**,并用 `ffmpeg` 把成品组装为完整素材(品牌套件、宣传片、网页无缝循环、插画集)。

所有模型都走同一个统一的请求队列 API,所以一个约 100 行、只用标准库的辅助脚本就能驱动全部模型。除 Python 3 和 ffmpeg 外零依赖。

## 目录结构

| 路径 | 用途 |
| --- | --- |
| `SKILL.md` | 面向 agent 的 skill 定义:API 工作方式、模型速查、一致性提示词、常见坑 |
| `references/models.md` | 模型目录及实测参数表 |
| `references/prompting.md` | 角色/风格锁定块,各素材类型的提示词写法 |
| `references/pipeline.md` | 端到端配方:品牌套件、宣传片、音乐+旁白、网页循环、社交素材 |
| `scripts/gmi.py` | 任意模型的「提交 → 轮询 → 下载」一步到位 |
| `scripts/upload.py` | 上传本地文件换取公开 URL(图生视频、参考图编辑必需) |
| `examples/` | 用这些配方实际产出的完整发布套件——见下 |

## 示例成果

`examples/` 里是一套真实、完整的发布套件,全部由本 skill 生成:吉祥物概念图和姿势集、36 秒宣传片、配乐和品牌音效、小于 1 MB 的网页无缝循环,以及 OG 卡片/横幅/贴纸素材。五个子目录与 `references/pipeline.md` 里的五个配方一一对应,可以边读配方边看实际产出。

从 [`examples/README.md`](examples/README.md) 开始看。

![examples 中的 Ankacloud 发布套件横幅](examples/05-illustrations-and-social/readme-banner-light.png)

## 前置条件

- 环境变量 `GMI_API_KEY`(来自 GMI Cloud 控制台)。**切勿提交进仓库**。
- `python3`(只用标准库,无需 pip 安装)
- `ffmpeg` / `ffprobe`

## 快速上手

健康检查(约 2 秒,消耗一张低质量图片的额度):

```bash
export GMI_API_KEY=...

python3 scripts/gmi.py gpt-image-2.6-sunburst-generate /tmp/gmi-check \
  '{"prompt":"a friendly round cloud creature","size":"1024x1024","quality":"low","n":1}'
```

从一张图生成视频片段:

```bash
python3 scripts/upload.py hero.png            # 打印公开 URL
python3 scripts/gmi.py kling-v3-image-to-video shot1 \
  '{"image":"https://...","prompt":"the cloud creature blinks and waves","duration":"5","mode":"pro"}'
```

列出全部可用模型及某个模型的参数 schema:

```bash
curl -s -H "Authorization: Bearer $GMI_API_KEY" \
  https://console.gmicloud.ai/api/v1/ie/requestqueue/apikey/models | python3 -m json.tool
```

## 典型工作流

上面的单次调用是积木;一个完整成品走的是这条流水线——每一步的完整命令见 [`references/pipeline.md`](references/pipeline.md),每一步的真实产出见 [`examples/`](examples/README.md):

1. **先便宜地大量探索**——每个概念生成 4+ 个变体(`quality: low/medium`),用 ffmpeg 拼出 contact sheet,从中挑一个。
2. **冻结角色**——写一段可复用的角色描述块,生成一张参考图,用 `scripts/upload.py` 上传,之后每个 prompt 都带上这个 URL。纯文字重新描述会漂移。
3. **每个镜头先出关键帧**——同一角色锁定下,每个场景生成一张静帧,再用图生视频模型逐帧动画化。所有镜头一次性提交、并行轮询(一条片段要 2–10 分钟)。
4. **音频并行做**——同一 brief 生成 3 个音乐/语音变体,挑一个,用 ffmpeg 按剪辑长度裁剪,不要拉伸。
5. **剪辑组装**——统一时间基,交叉淡入拼接,混音并 `loudnorm`,导出 H.264 mp4(网页用途再加 VP9 webm 和 poster 图)。

## 模型速查

| 任务 | 模型 |
| --- | --- |
| 图片(通用) | `gpt-image-2.6-sunburst-generate` / `-edit` |
| 图片(风格化) | `seedream-5.0-pro`、`gemini-3-pro-image` |
| 图生视频 | `kling-v3-image-to-video`(稳定、便宜)、`veo-3.1-generate-001`(带音频) |
| 文生视频 | `seedance-2-5-260628`、`kling-v3-text-to-video` |
| 音乐 | `minimax-music-3.0` |
| 语音 | `elevenlabs-tts-v3`、`minimax-tts-speech-2.8-hd` |

模型目录里有大量失效和测试条目;上表是可以放心用的那些。模型 id 和参数会随时间变化——依赖任何参数列表之前,以 `GET /models` 和 `GET /models/{id}` 的实时结果为准。

## 作为 agent skill 使用

本仓库同时可以作为编码类 agent(如 [Amp](https://ampcode.com/))的 skill 定义:安装到 agent 的 skills 目录后,agent 就拿到完整的配方书(`SKILL.md` + `references/`),可以按需产出媒体素材。当然,在普通终端里手动使用也完全没问题。

## 许可证

[MIT](LICENSE)
