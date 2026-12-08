# 第12课 开发一个可调用服务：请求、校验与错误边界

本节成品：运行loopback图像服务，以HTTP请求获得检测结果。

前置与起点：第11课；仅在本机监听。

## 先理解这一层

服务负责协议解析、输入大小、身份、管线选择和错误响应；模型逻辑只是其中一层。本课HTTP接口为了零外部依赖，接收小型JSON RGB数组，明确拒绝未知pipeline。真实Glider采用proto/gRPC，二者不能互换。本课不提供认证、生产并发、取消和资源配额。

request_id用于匹配响应；stream_id用于状态隔离，两者不能混为一谈。字段类型检查应排除Python中bool作为int子类的意外接受。输入长度必须与width×height×3一致。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

先阅读analyze的验证顺序，再读Handler怎样把校验异常映射为400。完整代码如下。
```python
{{#include ../../labs/full-chain/service.py}}
```

```bash
python3 labs/full-chain/service.py --port 18081
```

该命令持续运行；在第二个终端从书根执行：
```bash
python3 - <<'PYCODE'
import urllib.request,json
r={'pipeline':'red-image','request_id':'req-1','width':1,'height':1,'rgb':[255,0,0]}
q=urllib.request.Request('http://127.0.0.1:18081/analyze',data=json.dumps(r).encode(),headers={'Content-Type':'application/json'})
print(urllib.request.urlopen(q).read().decode())
PYCODE
```

预期request_id=req-1、pipeline=red-image、一个原图框[0,0,1,1]。第一个终端Ctrl-C停止，不能让后台进程占用端口。

## 故意做错一次

将pipeline改为missing，预期HTTP400；改访问端口产生连接错误。这是协议拒绝和服务未监听两类不同证据。

## 修复与验收

恢复正确pipeline/port。真实Glider选图还可能回退默认图，必须读build_graph的实际分支。

## 对照真实源码与继续阅读

- [深入阅读第47章](../chapters/part7/47-glider-service-and-monitor.md)
- [深入阅读第50章](../chapters/part8/50-launcher-vs-runner.md)
- [深入阅读第77章](../chapters/part11/77-glider-maintainer.md)
