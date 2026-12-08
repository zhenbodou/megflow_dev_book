# Labs 索引

| 目录 | 内容 | 运行 |
| --- | --- | --- |
| `minimal-pipeline/` | 教学模拟流水线：Envelope/帧/跟踪/AlarmV2 过滤链/describe | `python3 -m unittest -v test_sim.py` |
| `performance/` | NCHW→NMC 行序与拷贝语义的教学模拟 | `python3 -m unittest -v test_nchw_view.py` |

所有 Lab 都是**教学模拟**，不是 MegFlow/MPP/PPLCore 的真实实现。通过测试只证明教学语义，不证明设备行为。

## 真实框架维护实验（第16—20课）

| 实验 | 起始 | 完成 |
| --- | --- | --- |
| `megflow-node/` | 2 failed | 2 passed |
| `pplcore-rs-filter/` | 3 failed | 5 passed |
| `pplcore-std-filler/` | 1 failed | 2 passed |
| `mmcv-c-harness/` | callbacks=0 | callbacks=1 |
| `glider-pipeline/` | 2 failed | 4 passed |
| `warehouse-slice/`（第29课） | 6 AlarmV2，新卡缺失 | 8 AlarmV2，共享模型数不变 |

这些脚本把参考源码复制到 `labs/.work/` 后编译/运行，不修改参考仓。真实算法仓切片需要 `BOOK_PYTHON` 指向已安装 `pplpack/pplcore_template/megflow_compile` 的 Python。
