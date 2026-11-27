# Thanox MVEL 实测经验

本文件记录在 Thanox Action Console / 情景模式里对 MVEL 行为的实测结论。以实测为准，官方文档未覆盖的部分以此为准。

## 1. Console 输出 = stdout

- Action Console 的 output 区是 **stdout**，裸表达式的返回值会直接打印。
- 例：`1 + 1` 显示 `2`。
- `log.log("...")` 是 **void**，返回 `Unit`（Kotlin），**不写 stdout**，所以 Console 里看不到它的内容。

结论：调试时想知道某个表达式的值，直接**裸写该表达式**（如 `1+1`、`inCall`），不要靠 `log.log()`。

## 2. log.log() 的落点

- `log.log(msg)` 写进 Thanox 的日志**文件**：
  - `/data/system/thanos_<随机串>/logging/server_logging/log/profile.log`（tag `[Profile]`，级别 `W`）
  - `/data/system/thanos_<随机串>/logging/server_logging/log/thanox-core.log`（tag `Thanox-Core`，级别 `E`，含 `Unable to evaluate expression: '...'` 报错）
- 要用 shell `grep` 这两个文件查看，`<随机串>` 通过 `ls /data/system/ | grep thanos` 确定。
- GUI 查看入口：情景模式页面 → 右上角汉堡菜单 → Log → 点击「logs」按钮开始记录，最上面几行会显示 log 落盘位置。

## 3. 不支持 try/catch

- MVEL 里没有 `try/catch` 语法。写 `try { ... } catch(e) { ... }` 会报：
  `[Error: unresolvable property or identifier: try]`
- 因为 `try` 被 MVEL 当成标识符/属性去解析了（`ReflectiveAccessorOptimizer.getBeanProperty`）。

结论：**无法用 try/catch 优雅捕获运行时错误**。错误定位只能：
- 分段 `log.log()` 标记「走到哪一步」+ 查 Thanox 日志流；
- 在 Console 裸跑单句看报错。

## 4. 循环体内访问对象成员（重点，已实测定位真凶）

MVEL 的 `foreach`/`for` 中，**循环体里访问「R8 混淆过的 Thanox/Android 类」的成员（字段或方法）会抛**：

```
UnsupportedOperationException: can't load this type of class file
```

真凶：`ASMAccessorOptimizer.compileAccessor` 生成字节码时，找不到**被 R8 混淆后的类/方法**。

### 实测边界（2026-11 复现确认）

| 循环体内容 | 结果 |
|-----------|------|
| `x + 1`（纯算术） | ✅ 正常 |
| `Math.max(x, 0)`（JDK 静态方法） | ✅ 正常 |
| `s.length()`（String 方法） | ✅ 正常 |
| `s.length` / `d.time`（JDK 字段） | ✅ 正常 |
| `foreach(p : thanos.getActivityManager().getRunningAppProcess()) { p.getProcessName() }` | ❌ 必炸 |

### 关键结论

- **不是「循环体碰成员」就炸，而是「循环体碰 R8 混淆类的成员」才炸。**
- JDK 标准类（`String`/`Date`/`Math`/`Integer`）字节码完好，ASM 能生成访问器 → 安全。
- Thanox 注入的类（`ProcessRecord` 等经 R8 混淆）→ ASM 找不到混淆后的类/方法 → 必炸。

### 规避原则

- 遍历**进程/组件等混淆类列表**，一律下放 shell（一条 `su.exe`/`sh.exe`）。
- MVEL 只写纯变量循环，或不写循环；访问 JDK 类成员可放心用。

## 5. 字符串转义

- MVEL 字符串里 `$` 不是可转义字符，`\$` 会报 `illegal escape sequence: $`。
- 需要 shell 变量透传时，外层用**单引号**包 shell 串，让 MVEL 不处理内部的 `$`。
- 取 PID 等场景优先用 `cut` 替代 `awk "{print $1}"`，可避免 `\$1` 里那个 `$`。

## 6. actions 多字符串变量作用域（实测坐实）

- **`actions` 数组里多个字符串元素之间，变量【不共享】**，每个字符串是独立的 MVEL 求值上下文。
- 实测：第 1 个字符串 `myVar = 42; log.log("A1=" + myVar)` 正常打出 `A1=42`；第 2 个字符串 `log.log("A2=" + myVar)` 报 `Unable to evaluate expression`（变量未定义）。
- **写作准则**：跨 action 复用的变量，必须把定义和使用塞进**同一个字符串**里（用 `;` 串联），不能拆到两个 actions 元素。跨字符串传值只能靠**文件**（`io.write`/`io.read`）。

## 7. 全局变量 globalVarOf$xxx（实测，只读）

- `globalVarOf$xxx` 指向 Thanox「全局变量设置页面」里定义的变量，**只能读**。
- 实测（已定义 `mykey=[]`、`nfc=[cn.oneplus.wallet]`）：

| 测试 | 结果 |
|------|------|
| 读已定义变量 `log.log("nfc=" + globalVarOf$nfc)` | ✅ 读到 `[cn.oneplus.wallet]` |
| 同字符串内赋值再读 `globalVarOf$mykey=["x"]; log.log(...)` | `after=[x]`（**局部遮蔽**，看似生效） |
| 跨字符串：第 1 条赋值 `["hello"]`，第 2 条读 | 读回 `[]`（旧值），**赋值不持久、不跨字符串** |

- **结论**：`globalVarOf$xxx = 值` 只是当前字符串作用域里的局部覆盖，**不写回全局库、不跨字符串传递**。
- **跨 action 传值的正确方式**：文件（`io.write`/`io.read`），或把逻辑塞进同一个字符串。
