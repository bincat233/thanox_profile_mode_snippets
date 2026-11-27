#!/bin/sh
# 编译所有源码：一行一个 snippet，字段明文写在这里。
# 用法: ./compile_all.sh
# 新增 snippet：照下面格式加一行 compile_one。

set -e
cd "$(dirname "$0")"
mkdir -p dist

compile_one() {
    local src="$1" out="$2" name="$3" desc="$4" priority="$5" delay="$6" condition="$7"
    python3 scripts/compile.py "src/$src" "dist/$out" \
        --name "$name" --desc "$desc" --priority "$priority" --delay "$delay" --condition "$condition"
}

# compile_one <源文件> <产物文件> <name> <desc> <priority> <delay> <condition>
compile_one wechat_clean.mvel wechat_clean.json \
    "MM clean all" \
    "锁屏或从微信切走，延迟30秒后，按通话/小程序保护标记清理微信进程" \
    1 \
    30000 \
    'screenOff == true || (frontPkgChanged == true && from == "com.tencent.mm")'

echo "编译完成 -> dist/"
