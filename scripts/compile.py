#!/usr/bin/env python3
"""把多行 MVEL 源码编译成 Thanox 情景模式 JSON。

用法:
    python3 compile.py <源.mvel> [输出.json] [--name=..] [--desc=..] [--priority=..] [--delay=..] [--condition=..]

位置参数：源码文件路径、输出 JSON 路径（可选）。
其余字段均为 --xxx=xxx 形式（也支持 --xxx value）。

示例:
    python3 compile.py rule_normal.mvel out.json \
        --name="MM clean all" \
        --desc="锁屏/切走后清理" \
        --priority=1 \
        --delay=30000 \
        --condition='screenOff == true || (frontPkgChanged == true && from == "com.tencent.mm")'
"""
import argparse
import json
import sys

# ---- 字段默认值 ----
DEFAULTS = {
    "name": "MM clean all",
    "description": "锁屏或从微信切走，延迟30秒后，按通话/小程序保护标记清理微信进程",
    "priority": 1,
    "delay": 30000,
    "condition": 'screenOff == true || (frontPkgChanged == true && from == "com.tencent.mm")',
}


def flatten(src: str) -> str:
    """把 MVEL 源码拍成单行字符串：去注释、保字符串字面量、压空白。"""
    out = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]

        # 行注释 //
        if c == '/' and i + 1 < n and src[i + 1] == '/':
            i += 2
            while i < n and src[i] != '\n':
                i += 1
            continue

        # 块注释 /* */
        if c == '/' and i + 1 < n and src[i + 1] == '*':
            i += 2
            while i + 1 < n and not (src[i] == '*' and src[i + 1] == '/'):
                i += 1
            i += 2
            continue

        # 字符串字面量：单引号 / 双引号，内部原样保留（含转义）
        if c in ("'", '"'):
            quote = c
            out.append(c)
            i += 1
            while i < n:
                if src[i] == '\\' and i + 1 < n:
                    out.append(src[i])
                    out.append(src[i + 1])
                    i += 2
                    continue
                if src[i] == quote:
                    out.append(src[i])
                    i += 1
                    break
                out.append(src[i])
                i += 1
            continue

        # 空白压成单个空格
        if c.isspace():
            if out and out[-1] != ' ':
                out.append(' ')
            i += 1
            continue

        out.append(c)
        i += 1

    return ''.join(out).strip()


def main():
    p = argparse.ArgumentParser(description="编译多行 MVEL 源码为 Thanox JSON")
    p.add_argument("src", help="多行 MVEL 源码文件")
    p.add_argument("out", nargs="?", default=None, help="输出 JSON 路径；默认与源码同名 .json")
    p.add_argument("--name", default=DEFAULTS["name"], help="规则名（默认: %(default)s）")
    p.add_argument("--desc", dest="description", default=DEFAULTS["description"], help="规则描述")
    p.add_argument("--priority", type=int, default=DEFAULTS["priority"], help="优先级，整数（默认: %(default)s）")
    p.add_argument("--delay", type=int, default=DEFAULTS["delay"], help="触发延迟毫秒数（默认: %(default)s）")
    p.add_argument("--condition", default=DEFAULTS["condition"], help="触发条件，MVEL 表达式")
    args = p.parse_args()

    with open(args.src, 'r', encoding='utf-8') as f:
        src = f.read()

    action = flatten(src)

    rule = {
        "name": args.name,
        "description": args.description,
        "priority": args.priority,
        "delay": args.delay,
        "condition": args.condition,
        "actions": [action],
    }

    out_path = args.out or (args.src.rsplit('.', 1)[0] + '.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump([rule], f, ensure_ascii=False, indent=2)

    print(f"已编译: {args.src} -> {out_path}")
    print(f"name={args.name!r} priority={args.priority} delay={args.delay}")
    print(f"动作长度: {len(action)} 字符")


if __name__ == '__main__':
    main()
