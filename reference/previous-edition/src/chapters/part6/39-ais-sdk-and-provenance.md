# 第 39 章 AIS SDK、模型获取与远程构建边界

> **本章解决什么问题**：模型/算法包/构建日志都可能在 AIS 上。`ais download` 失败时，是 URL 解析、认证、存储还是权限问题？远程 Kaniko 构建失败时，是本地源码还是远端环境？本章划清边界。

> **前置知识**：第 17、21、38 章。  
> **完成后你能**：用 AIS SDK 获取模型/算法包，记录 revision/哈希，并区分本地与远端失败。

## 39.1 包与命令

- Python 分发包：`aissdk`（版本以安装为准，参考快照 2.2.2）。
- 导入包：`ais`。
- CLI：`ais`（`ais.cli:cli`）。

命令组：

```text
ais config
ais datahub upload/download
ais modelhub upload/download/convert_schema_answer
ais evalhub upload/download
ais algohub download/algocabin_model_param
ais algocard generate
ais download
ais website
ais info app_types/devices
```

> **证据（文档记录 + 源码）**：`aissdk / setup.py`、`ais/cli.py`；版本是参考快照，不是当前安装必然值。

## 39.2 `ais download` 的路径

`ais/download.py::download_whatever`：

```text
s3://
  → AJobClient.download_oss_dir（目录）
  → smart_copy（文件）
其他 URL：
  → Datahub.download_dataset
  → Evalhub.download_evaluation
  → Modelhub.download_model
  → Algohub.download_algocabin
```

它会捕获部分解析/下载异常继续尝试，因此最终 `unknown input` 可能掩盖了真正的客户端错误。**先确认 URL 类型，再看对应 client 的 parse/download。**

## 39.3 模型下载

`ais/modelhub/client.py`：

- `parse_string`：解析 AIS URL/查询参数。
- `download_model`：下载模型/转换产物。
- `get_converts`：转换列表。
- `get_convert_schema_answer`：转换 schema。
- `get_raw_revision`：原始 revision。

URL 可能包含：

```text
model / revision / rawRevision / convertName / project / tenant
```

**记录四个独立值：**

```text
模型 ID
原始 revision
转换 revision
设备/平台
```

不要用“设备名”推断具体转换版本。

## 39.4 算法包下载

`ais/algohub/client.py`：

```text
/api/v1/algocabins/{id}/revisions/{rev}/subversions/{sub}/results/download?name=...
CABIN_MAP: pkg → PKG, tgz → B4T/TGZ, b4h_pkg → B4H/PKG
```

Kaniko：

```text
POST /api/v1/kanikotasks
GET  /api/v1/kanikotasks/{id}
```

`pplpack` 的 `build_image_by_kaniko.py` 调用这些接口。

## 39.5 配置优先级

`ais/common/config.py`：

```text
AIS_TENANT / AIS_PROJECT / AIS_ACCESS_KEY / AIS_SECRET_KEY / AIS_ENDPOINT
  > ~/.ais/config.yaml
    > 默认值
```

`AIS_INSECURE` 可关闭 TLS 校验。`load_config` 有缓存；改配置后要注意进程生命周期。

**不要在日志/书里打印 access key、secret、Authorization header。** 可以记录 endpoint 类型与租户名（若允许），不要记录凭据。

## 39.6 远程构建边界

```text
本地：
  源码、Dockerfile、context、Cargo/Python 环境
远程：
  Kaniko pod、基础镜像拉取、构建缓存、推送权限
```

Kaniko 失败时：

1. 看任务创建是否成功（API 权限）。
2. 看任务日志（`ais.log`）。
3. 看 context 是否上传（S3）。
4. 看基础镜像/registry 权限。
5. 看目标架构/平台参数。

**不要用本地 `docker build` 成功证明远程 Kaniko 会成功。**

## 39.7 模型来源证据

```text
[ ] AIS URL / S3 path（脱敏）
[ ] 模型 ID / raw revision / conversion revision
[ ] device/platform
[ ] 下载时间
[ ] param.json SHA256
[ ] 二进制 SHA256
[ ] anchor SHA256
[ ] 实际消费版本（镜像日志）
```

`docs/bw10-model-provenance.json` 是模板。

## 39.8 常见故障

| 症状 | 首查 |
| --- | --- |
| `unknown input` | URL 类型、客户端 parse、原始异常 |
| 401/403 | 凭据、租户、项目、endpoint |
| 下载到旧转换 | revision/convertName 解析 |
| S3 文件缺失 | bucket/路径/权限 |
| Kaniko 任务创建失败 | API/权限/endpoint |
| Kaniko 构建失败 | 日志、基础镜像、context、架构 |
| 本地成功远端失败 | 环境/缓存/网络/架构差异 |

## 39.9 本地 checkout 与安装包

```bash
python3 -c 'import ais; print(ais.__file__)'
python3 -m pip show aissdk
```

旁边的 `aissdk/` checkout 不等于实际导入的包。**先确认版本与路径，再判断行为。**

## 本章检查清单

- [ ] 能说出 `ais download` 的四类解析。
- [ ] 能区分模型 raw/conversion revision。
- [ ] 知道配置优先级与凭据边界。
- [ ] 能区分本地与 Kaniko 失败。
- [ ] 能记录完整 provenance。

## 练习

1. **概念题**：为什么 `ais download` 的 `unknown input` 不能直接当根因？
2. **源码追踪题**：在 `ais/modelhub/client.py` 中找到 `parse_string`/`download_model`。
3. **实操题**：为一个模型写 provenance 记录（URL 脱敏）。
4. **故障诊断题**：Kaniko 任务失败，列出本地/远端各三条检查。

## 与下一章的关系

拿到镜像/包后，要用 pplinf 启动和测试。下一章讲 launcher、backend、runner 与测试配置。
