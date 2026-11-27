# Thanox 情景模式代码片段（thanox_profile_mode_snippets）

Thanox 情景模式的 MVEL 规则代码片段合集，含一套「多行源码 → Thanox JSON」的编译工具链，以及实测经验笔记。

## 目录结构

```
.
├── compile_all.sh        # 顶层：一行一个 snippet，批量编译
├── scripts/
│   ├── compile.py        # 单文件编译（字段走 --xxx=xxx 传参）
│   └── flatten.py        # MVEL 拍扁（去注释、保字符串、压空白）
├── src/                  # MVEL 源码（多行、带注释，人读）
│   └── wechat_clean.mvel
├── dist/                 # 编译产物（Thanox 可导入 JSON）
│   └── wechat_clean.json
├── docs/
│   └── mvel-notes.md     # MVEL 行为实测经验
└── README.md
```

## 用法

编译单个 snippet（字段走命令行传参）：

```bash
python3 scripts/compile.py src/xxx.mvel dist/xxx.json \
    --name="规则名" --desc="描述" --priority=1 --delay=30000 \
    --condition='frontPkgChanged == true && from == "com.tencent.mm"'
```

批量编译（一行一个 snippet，见 `compile_all.sh`）：

```bash
./compile_all.sh
```

新增 snippet：在 `src/` 写 `xxx.mvel`，在 `compile_all.sh` 加一行 `compile_one`，跑一次即可。

## snippet：微信进程清理

锁屏或从微信切走后，延迟 30 秒按保护标记清理微信进程：

- 通话中（`VoipNewForegroundService` 存在）→ 跳过主进程
- recents 有小程序卡片（`AppBrandUI`）→ 跳过 appbrand 进程
- 其余 `com.tencent.mm*` 进程开杀

## 参考资料

- [Thanox 情景模式官方文档](https://tornaco.github.io/Thanox-Docs/zh/guide/profile.html)
- [MVEL 语法](http://mvel.documentnode.com)
- 实测经验见 [`docs/mvel-notes.md`](docs/mvel-notes.md)
