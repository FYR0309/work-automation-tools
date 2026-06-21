#!/bin/bash
# ============================================================
# 豆包 (Doubao) Skill — 调用火山引擎 Ark API
# ============================================================
# 用法:
#   doubao.sh "你的问题"                              # 纯文本对话
#   doubao.sh -i "图片路径" "请描述这张图片"            # 图片理解
#   doubao.sh -m ep-xxx "你的问题"                     # 指定模型端点
#   doubao.sh --setup                                  # 交互式配置
# ============================================================
# API Key 优先级: 环境变量 > ~/.doubao/config > 项目 .env
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# --- 加载 API Key（按优先级）---
load_api_key() {
    # 1) 环境变量
    if [ -n "${DOUBAO_API_KEY:-}" ]; then
        API_KEY="$DOUBAO_API_KEY"
        return
    fi

    # 2) 用户级配置 ~/.doubao/config
    if [ -f "$HOME/.doubao/config" ]; then
        source "$HOME/.doubao/config"
        if [ -n "${DOUBAO_API_KEY:-}" ]; then
            API_KEY="$DOUBAO_API_KEY"
            return
        fi
    fi

    # 3) 项目级 .env
    if [ -f "$PROJECT_ROOT/.env" ]; then
        source "$PROJECT_ROOT/.env"
        if [ -n "${DOUBAO_API_KEY:-}" ]; then
            API_KEY="$DOUBAO_API_KEY"
            return
        fi
    fi

    echo "❌ 未找到 DOUBAO_API_KEY，请先配置：" >&2
    echo "   方式1: export DOUBAO_API_KEY='your-key'" >&2
    echo "   方式2: 运行 doubao.sh --setup" >&2
    echo "   方式3: 在项目根目录创建 .env 文件，写入 DOUBAO_API_KEY=your-key" >&2
    exit 1
}

# --- 交互式配置 ---
do_setup() {
    echo "============================================"
    echo "  豆包 Skill — 初始配置"
    echo "============================================"
    echo ""
    echo "请粘贴你的火山引擎 Ark API Key:"
    read -r input_key
    if [ -z "$input_key" ]; then
        echo "❌ API Key 不能为空"
        exit 1
    fi

    echo ""
    echo "请粘贴默认端点 ID (如 ep-20260616232549-wr6bn):"
    read -r input_ep
    if [ -z "$input_ep" ]; then
        echo "❌ 端点 ID 不能为空"
        exit 1
    fi

    mkdir -p "$HOME/.doubao"
    cat > "$HOME/.doubao/config" <<EOF
# 豆包 API 配置
DOUBAO_API_KEY="$input_key"
DOUBAO_DEFAULT_ENDPOINT="$input_ep"
EOF
    chmod 600 "$HOME/.doubao/config"
    echo ""
    echo "✅ 配置已保存到 ~/.doubao/config (权限 600，仅你自己可读)"
    echo "   在新电脑上只需再次运行 doubao.sh --setup 即可"
    exit 0
}

# --- 加载配置 ---
load_api_key

# 默认端点（也支持配置文件覆盖）
DEFAULT_ENDPOINT="${DOUBAO_DEFAULT_ENDPOINT:-ep-20260616232549-wr6bn}"
API_URL="https://ark.cn-beijing.volces.com/api/v3/chat/completions"

# --- 解析参数 ---
IMAGE_PATH=""
ENDPOINT="$DEFAULT_ENDPOINT"
MAX_TOKENS=4096

while [[ $# -gt 0 ]]; do
    case "$1" in
        --setup)
            do_setup
            ;;
        -i|--image)
            IMAGE_PATH="$2"
            shift 2
            ;;
        -m|--model)
            ENDPOINT="$2"
            shift 2
            ;;
        -t|--tokens)
            MAX_TOKENS="$2"
            shift 2
            ;;
        --endpoints)
            echo "可用端点:"
            echo "  ep-20260616232549-wr6bn  豆包视觉/对话模型 (默认)"
            echo "  ep-20260621113354-8w2qq  doubao-seedream-4-5 (文生图)"
            exit 0
            ;;
        -h|--help)
            echo "豆包 Skill — 调用火山引擎 Ark API"
            echo ""
            echo "用法: doubao.sh [选项] <提示词>"
            echo ""
            echo "选项:"
            echo "  -i, --image <路径>    图片理解模式"
            echo "  -m, --model  <端点ID>  指定模型端点"
            echo "  -t, --tokens <数量>   最大输出 token (默认 4096)"
            echo "  --endpoints           列出可用端点"
            echo "  --setup               交互式配置 API Key"
            echo ""
            echo "配置:"
            echo "  方式1: export DOUBAO_API_KEY='your-key'"
            echo "  方式2: ./doubao.sh --setup"
            echo "  方式3: 项目根目录创建 .env 文件"
            echo ""
            echo "首次使用请先运行: doubao.sh --setup"
            exit 0
            ;;
        *)
            PROMPT="$1"
            shift
            ;;
    esac
done

if [ -z "${PROMPT:-}" ]; then
    echo "❌ 请提供提示词。用法: doubao.sh [-i 图片] <提示词>"
    exit 1
fi

# --- 构建 JSON ---
TMPDIR="${TMPDIR:-/tmp}"
PAYLOAD_FILE="$TMPDIR/doubao_payload_$$.json"
RESPONSE_FILE="$TMPDIR/doubao_response_$$.json"

cleanup() { rm -f "$PAYLOAD_FILE" "$RESPONSE_FILE"; }
trap cleanup EXIT

if [ -n "$IMAGE_PATH" ]; then
    # ===== 图片理解模式 =====
    if [ ! -f "$IMAGE_PATH" ]; then
        echo "❌ 图片文件不存在: $IMAGE_PATH"
        exit 1
    fi

    # 推断 MIME 类型
    EXT="${IMAGE_PATH##*.}"
    case "${EXT,,}" in
        jpg|jpeg) MIME="image/jpeg" ;;
        gif)      MIME="image/gif" ;;
        webp)     MIME="image/webp" ;;
        bmp)      MIME="image/bmp" ;;
        *)        MIME="image/png" ;;
    esac

    B64=$(base64 -w0 "$IMAGE_PATH" 2>/dev/null || base64 "$IMAGE_PATH" | tr -d '\n')
    echo "📷 图片已编码 (${#B64} 字符, MIME: $MIME)，正在发送给豆包..." >&2

    # 用 python 构建 JSON 避免 bash 转义问题
    python3 - "$ENDPOINT" "$PROMPT" "$B64" "$MIME" "$MAX_TOKENS" <<'PYEOF' > "$PAYLOAD_FILE"
import json, sys

endpoint = sys.argv[1]
prompt = sys.argv[2]
b64_data = sys.argv[3]
mime_type = sys.argv[4]
max_tokens = int(sys.argv[5])

payload = {
    "model": endpoint,
    "messages": [{
        "role": "user",
        "content": [
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime_type};base64,{b64_data}"}
            },
            {
                "type": "text",
                "text": prompt
            }
        ]
    }],
    "max_tokens": max_tokens
}

json.dump(payload, sys.stdout, ensure_ascii=False)
PYEOF

else
    # ===== 纯文本模式 =====
    python3 - "$ENDPOINT" "$PROMPT" "$MAX_TOKENS" <<'PYEOF' > "$PAYLOAD_FILE"
import json, sys

payload = {
    "model": sys.argv[1],
    "messages": [{"role": "user", "content": sys.argv[2]}],
    "max_tokens": int(sys.argv[3])
}

json.dump(payload, sys.stdout, ensure_ascii=False)
PYEOF

fi

# --- 调用 API ---
HTTP_CODE=$(curl -s -w "%{http_code}" -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $API_KEY" \
    --data-binary "@$PAYLOAD_FILE" \
    -o "$RESPONSE_FILE")

# --- 输出结果 ---
if [ "$HTTP_CODE" = "200" ]; then
    # 尝试多种方式提取 content
    if command -v jq &>/dev/null; then
        jq -r '.choices[0].message.content' "$RESPONSE_FILE" 2>/dev/null || cat "$RESPONSE_FILE"
    elif command -v python3 &>/dev/null; then
        python3 -c "
import json
with open('$RESPONSE_FILE', 'r', encoding='utf-8') as f:
    d = json.load(f)
print(d['choices'][0]['message']['content'])
" 2>/dev/null || cat "$RESPONSE_FILE"
    else
        cat "$RESPONSE_FILE"
    fi
else
    echo "❌ API 错误 (HTTP $HTTP_CODE):"
    cat "$RESPONSE_FILE"
    exit 1
fi
