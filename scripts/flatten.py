#!/usr/bin/env python3
"""把多行 MVEL 脚本拍扁成单行表达式字符串。

规则：
- 保留字符串字面量（单引号/双引号）内部内容，含其中的空格与特殊字符
- 去除 // 行注释 与 /* */ 块注释
- 其余空白（换行、缩进、连续空格）压成单个空格
- 语句间用 ';' 分隔（原样保留用户写的分号）
"""
import sys


def flatten(src: str) -> str:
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

        # 字符串字面量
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
            # 若上一个是空格或没有输出，跳过
            if out and out[-1] != ' ':
                out.append(' ')
            i += 1
            continue

        out.append(c)
        i += 1

    return ''.join(out).strip()


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r', encoding='utf-8') as f:
            src = f.read()
    else:
        src = sys.stdin.read()
    print(flatten(src))


if __name__ == '__main__':
    main()
