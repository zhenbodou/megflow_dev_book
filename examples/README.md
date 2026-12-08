# Examples 索引

| 目录 | 内容 | 运行 |
| --- | --- | --- |
| `model_audit/` | 只读模型目录审计：MD5、输入 shape/batch、输出映射 | `python3 examples/model_audit/audit_model.py <model-dir>` |
| `graph_trace/` | 渲染/解析生成 TOML，打印图拓扑并检查 event/model 路径 | `python3 examples/graph_trace/trace_toml.py <toml> --workspace <repo>` |

`model_audit` 只依赖标准库；`graph_trace` 需要 `toml` Python 包（仓库工具链已使用）。
