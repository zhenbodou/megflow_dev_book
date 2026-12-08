# 附录 B 命令与配置速查

> 所有命令都假定在对应仓库根目录执行。`<...>` 是占位符，不要照抄。

## B.1 环境与版本

```bash
python3 --version
python3 -c 'import sys; print(sys.executable); print("\n".join(sys.path))'
python3 -c 'import pplcore_template, megflow_compile; print(pplcore_template.__file__)'
command -v python3 cargo pplpack pplinf cross
cargo --version
mdbook --version
```

## B.2 Git

```bash
git status --short
git diff
git log --oneline -10
git log --follow --oneline -- <path>
git show <commit> -- <path>
git diff --exit-code HEAD -- <path>
git hash-object <path>
```

## B.3 算法仓静态检查

```bash
python3 scripts/check_bw10.py
python3 scripts/check_layout.py
cargo fmt --check
cargo check --locked
cargo check --locked --features python
cargo test --locked --lib
```

## B.4 编图与打包

```bash
make graph-bw10
make graph-mc40
make pack-bw10
make pack-mc40
# 等价：
python3 -m pplpack.scripts.compile_graph -p specs/v3.0.0/bw10/project.toml
pplpack pack all -p specs/v3.0.0/bw10/project.toml
```

## B.5 repacker

```bash
make init-bw10
# 等价：
repacker install -c specs/v3.0.0/bw10/repacker.toml
```

## B.6 测试

```bash
make test-bw10-image IMAGE=<image-tag>
make test-bw10-video IMAGE=<image-tag>
# 等价：
pplinf -c tests/pplinf.bw10.image.yaml -a <image-tag>
pplinf -c tests/pplinf.bw10.video.yaml -a <image-tag>
```

## B.7 日志与进程

```bash
find dist/test -type f -name '*.log' -printf '%T@ %p\n' | sort -nr | head
rg -n -i -C 8 'panicked|caused by|error|failed|not found|missing field|abort' dist/test -g '*.log'
ps -eo pid,ppid,user,etime,args | grep -E 'server.py|pplinf' | grep -v grep
tr '\0' '\n' < /proc/<pid>/environ | sort
ls -l /proc/<pid>/cwd /proc/<pid>/exe
grep -E 'libmpp|libavc|libmcvsdk' /proc/<pid>/maps
```

## B.8 动态库

```bash
file libs/bw10/libmpp.so
readelf -h libs/bw10/libmpp.so | grep -E 'Class|Machine|OS/ABI'
readelf -d libs/bw10/libmpp.so | grep -E 'NEEDED|RPATH|RUNPATH'
ldd libs/bw10/libmpp.so
strings libs/bw10/libmpp.so | grep -E 'GLIBC_|mppContext'
```

## B.9 TOML/JSON/YAML

```bash
python3 -m json.tool <file>.json > /dev/null
python3 -c 'import yaml,sys; yaml.safe_load(open(sys.argv[1])); print("YAML_OK")' <file>.yaml
python3 - <<'PY'
import toml
from jinja2 import Template
s = Template(open('ppls/v3.0.0/bw10/building_all.toml').read()).render(
    WORKSPACE='.', PORT=8424, GPU_ID=0, WIDTH=1280, HEIGHT=720,
    KEY_FRAME_ONLY='false', DECODE_INTERVAL=0, MAX_QUOTA=1)
toml.loads(s); print('TOML_OK')
PY
```

## B.10 模型审计

```bash
python3 examples/model_audit/audit_model.py models/bw10/hvc_det
python3 examples/graph_trace/trace_toml.py ppls/v3.0.0/bw10/building_all.toml --workspace .
```

## B.11 关键配置片段

`project.toml`：

```toml
[package]
name = "mf-building-bw10-video-image"
version = "3.0.0"
type = "server"
device = "bw10"

[publish]
target = "x86_64-unknown-linux-gnu"

[pipelines.building_image_with_video_all]
path = "ppls/v3.0.0/bw10/building_all.toml"
definition = "ppls/v3.0.0/building_bw10.graph.py"
[pipelines.building_image_with_video_all.params]
graph_type = "server"
configs_path = "configs/v3.0.0/bw10"
models_path = "models/bw10"
device = "bw10"
```

报警过滤链：

```json
{
  "process_name": "threshold_filter",
  "params": {
    "threshold_type": "model",
    "default_threshold": {"EVENT__CATEGORY": 0.5}
  }
}
```

自定义过滤器注册：

```rust
register_filter_v2!("[namespace]my_filter", MyFilter);
```

## B.12 环境变量

| 变量 | 作用 |
| --- | --- |
| `PPLCORE_RS_DESCRIBE` | 报警过滤器 describe |
| `PPLCORE_STD_DESCRIBE` | 标准节点/模型 describe |
| `PPLCORE_STD_DUMP_MODELS` | dump 总开关/选择器 |
| `PPLCORE_STD_DUMP_DIR` | dump 目录 |
| `PPLCORE_STD_DUMP_MAX_SAMPLES` | 最大样本 |
| `PPLCORE_STD_DUMP_EVERY_N` | 采样间隔 |
| `MPP_LIB_PATH` | libmpp 显式路径 |
| `LD_LIBRARY_PATH` | 动态库搜索路径 |
| `AVRS_BACKEND` | `mavc`/`megcodec` |
| `MONITOR_OPEN` | 监控开关 |
| `PPLNAME_VIDEO`/`PPLNAME_IMAGE` | pipeline 名 |
| `GLOBAL_PIPELINE_INIT` | 全局图片流 |
| `RUST_LOG` | Rust 日志级别 |

## B.13 镜像 tag 解析

```text
registry/name:3.0.0-A01.49e5ac1e.build20261207174512
              └version┘└stage┘└commit8┘└buildtime┘
```

## B.14 本书验证

```bash
mdbook build
python3 scripts/check_book.py
python3 scripts/run_labs.py
python3 scripts/check_sources.py
```
