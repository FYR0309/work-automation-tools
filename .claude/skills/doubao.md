# 豆包 (Doubao) Skill

通过火山引擎 Ark API 调用豆包模型，支持文本对话和图片理解。

## 可用端点

| 端点 ID | 模型 | 用途 |
|---------|------|------|
| `ep-20260616232549-wr6bn` | 豆包视觉/对话模型 | 图片理解、文本对话 |
| `ep-20260621113354-8w2qq` | doubao-seedream-4-5 | 文生图（不支持图片理解） |

## 使用方式

### 纯文本对话
```bash
./doubao.sh "请用 Python 写一个快速排序"
```

### 图片理解
```bash
./doubao.sh -i "c:/path/to/image.png" "请描述这张图片"
```

### 指定模型
```bash
./doubao.sh -m "ep-other-endpoint-id" "你的问题"
```
