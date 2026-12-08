# 附录 M 离线故障实验与验收记录

本实验补足第 49—56、69 章的动手环节。它不依赖设备、AIS 或私有 registry，
用可控故障练习“复现→首错→最小修复→原命令回归”。模型文件是教学字节，不能送入 MPP。

## M.1 构造已知基线

在本书根目录执行下列完整 Python 命令，仅写新临时目录。
它调用与正文相同的审计函数，先证实基线，再修改载荷制造故障：

```bash
python3 - <<'PY'
import hashlib, importlib.util, json, tempfile
from pathlib import Path
spec = importlib.util.spec_from_file_location('audit', 'examples/model_audit/audit_model.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    payload = b'teaching payload, not a model'
    (root/'model.bin').write_bytes(payload)
    param = {
        'model_type': 'TeachingOnly', 'model_framework': 'MOCK', 'device': 'CPU',
        'files': [{'name': 'model.bin', 'md5': hashlib.md5(payload).hexdigest()}],
        'inputs': [{'tensor_shape': [1,3,2,2], 'batch_size': 1}],
        'outputs': [{'tensor_name': 'scores'}],
    }
    (root/'param.json').write_text(json.dumps(param))
    assert audit.audit(root)[0] == []
    print('baseline: static pass')
    (root/'model.bin').write_bytes(b'corrupt')
    errors, _ = audit.audit(root)
    assert any('MD5 mismatch' in e for e in errors), errors
    print('injected fault: MD5 mismatch detected')
    # 修复载荷来源，而不是把 checksum 改成错误文件的新值。
    (root/'model.bin').write_bytes(payload)
    assert audit.audit(root)[0] == []
    print('regression: static pass')
PY
```

预期为三行 baseline、injected fault、regression。真正的事故中，
MD5 不匹配还需判断下载不完整、传错 revision 还是声明过期，不能直接照例恢复任意文件。
基线只证明审计器列明的文件/结构检查，MOCK 不是实际 runtime 支持的模型类型。

## M.2 为什么负例也必须通过

正确的检查器应当拒绝错误输入。执行：

```bash
# 本书根目录；全部使用临时教学数据，不修改业务仓。
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts -p test_review_tools.py -v
```

检查范围：空模型配置、错哈希、缺文件、输入 batch 不一致、目录逃逸、
未知模板变量、复杂模板、嵌套缺配置文件、缺 HTML 锚点/资源。
另测缺 MD5 时标为未验证、稀疏合法 mapping 不被强行要求连续。
测试预期失败的对象是错误样本；测试自身应通过。

## M.3 模板变量故障：不要静默补 0

在副本的生成图中把 `PORT` 拼成 `PORTT`，然后运行：

```bash
python3 examples/graph_trace/trace_toml.py <graph-copy.toml> --workspace <warehouse-copy>
```

预期非零状态，指出 `unresolved template variables: PORTT`。
修复模板源并重新生成，而非在派生图中长期保留手改补丁。
本书追踪器只支持简单变量替换，复杂模板要交回所属编译器。

## M.4 原命令退出码的陷阱

在 Bash 中执行教学失败命令：

```bash
# 不在这个演练中启用 set -e；日志仅含教学文本。
python3 -c 'import sys; print("teaching failure"); sys.exit(7)' 2>&1 | tee /tmp/megflow-teaching-failure.log
command_exit=${PIPESTATUS[0]}
printf 'original command exit=%s\n' "$command_exit"
```

预期 `original command exit=7`。直接读取流水线 `$?` 通常得到最后一个 `tee` 的 0，
会把失败写成成功。`PIPESTATUS` 也会被后续命令覆盖，所以必须立即保存。
启用 `set -e` 时要在明确处理失败的条件结构中运行命令，不能指望失败后仍自动执行保存语句。

## M.5 一份可以评审的诊断记录

| 字段 | 本实验结果 |
| --- | --- |
| 精确输入 | 临时 param.json、声明 checksum、教学 model.bin |
| 基线 | 同输入在未修改前静态通过 |
| 故障 | 二进制字节被替换，声明 checksum 保持原值 |
| 首个因果证据 | model MD5 mismatch，附文件路径与 expected/actual |
| 最小修复 | 恢复可信来源的正确载荷 |
| 回归 | 原函数/原参数再次无静态错误 |
| 未证明项 | 模型能否加载、输出语义、真实报警、设备性能 |

项目七要求把这张表迁移到真实事故，并附命令、日志、实际镜像与消费者。
没有真实事故时可以提交教学演练，但必须标教学，不能据此完成真实设备排障验收。

## M.6 效果与性能的验收规则

集成触发测试和效果评测分开记录：前者检查固定正负例的预期行为，
后者需要有标签的代表性真实数据。Precision=TP/(TP+FP)，Recall=TP/(TP+FN)，
分母为 0 时记录 undefined 并说明处理策略，不能自动写 100%。
报警评价还要先定义“一个事件”的时间合并/匹配窗口，不能把每帧检测框直接当独立报警真值。

性能实验先记录输入速率、并发、batch、目标密度、阈值和设备负载，
预热后测端到端 p50/p95 与各阶段耗时。CPU 教学模型的数字不能外推到 NPU/DCU。
本书 NCHW 实验验证行序及源数据共享；Python list 的 row 仍会分配列表，
因此既不等于 ndarray 指针测试，也不是设备性能基准。
