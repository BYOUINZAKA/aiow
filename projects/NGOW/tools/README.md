# a_sys_ai_name 生成工具

把「职业选手 → 英雄池」名单转换为 `规则("系统-职业选手")` 使用的
`全局.a_sys_ai_name` 分块数组（按 `sys_hero_hp` 索引编码，以完整条目分块，运行时原地展开），结果可直接粘贴回 `app.ow`。

## 文件

| 文件 | 说明 |
|---|---|
| `pro_players.txt` | 数据源。每行 `玩家名: 英雄1\|英雄2\|...`（英雄用竖线分隔，逗号 `,` `，` 顿号 `、` 也兼容），英雄名须与 `sys_hero_hp` 内一致 |
| `gen_ai_name.py` | 生成脚本。读取 `app.ow` 的 `sys_hero_hp` 建立索引映射，输出数组字面量 |

## 用法

```bash
cd projects/NGOW/tools

# 默认：读 ../app.ow + pro_players.txt，输出到屏幕
python gen_ai_name.py

# 调整每个 自定义字符串 的最大字符数（改变拆分结构）
python gen_ai_name.py --max-len 80

# 写入文件（UTF-8，避免 Windows 控制台中文乱码）
python gen_ai_name.py -o result.txt
```

参数：

| 参数 | 默认 | 说明 |
|---|---|---|
| `-s/--source` | `../app.ow` | 解析 `sys_hero_hp` 的源码 |
| `-i/--input` | `pro_players.txt` | 职业选手数据源 |
| `-o/--output` | stdout | 输出路径 |
| `-m/--max-len` | `120` | 单个 `自定义字符串` 内容最大字符数 |
| `--var-name` | `全局.a_sys_ai_name` | 赋值左侧变量名 |
| `--all-heroes` | `False` | 关闭 AI 可用英雄白名单过滤，输出全部英雄 |
| `--stats` | `False` | 将各英雄的选手数量分布打印到 stderr |

> Windows 控制台直接打印会因 GBK 代码页显示中文乱码（仅显示问题，数据正确）。
> 需要查看时用 `-o` 写入文件，或先执行 `chcp 65001`。

## 输出格式

```text
全局.a_sys_ai_name = 数组(
    自定义字符串("玩家名|i1|i2|...|;玩家名2|..."),
    ...
);
```

- 按完整条目分块（每段 ≤ 120 字节，不从条目中间切断），在 `app.ow` 的 `规则("常量")` 中通过 `While` 逐段 `字符串分割(..., ";")` + `添加至数组` 原地展平。

- 每个玩家一条 `玩家名|idx|idx|...|`，**行尾保留 `|`**，使每个索引（含首个）都被 `|` 双边界包裹，
  与规则中的 `字符串包含(当前数组元素, "|{0}|")` 单条匹配一致，避免 `2`/`12`、`1`/`11` 子串误命中。
- 玩家名与索引、索引之间统一用 `|` 分隔；提取玩家名时 `字符串分割(条目, "|")[0]` 即可。
- 索引为 `sys_hero_hp` 的 0-based 下标，按数值升序排列，与 `事件玩家.sys_current_hero[0]` 对应。
- 默认只输出 `AI_PLAYABLE_HEROES` 白名单内（电脑 AI 实际会选用的 33 位英雄）的索引；`pro_players.txt` 仍保留完整英雄池，传 `--all-heroes` 可全量输出。
- 不在 `sys_hero_hp` 中的英雄会被跳过并在 stderr 告警。

## 工作流

1. 编辑 `pro_players.txt` 增删选手或英雄。
2. 跑 `python gen_ai_name.py -o result.txt`。
3. 把 `result.txt` 内容替换 `app.ow` 中的 `全局.a_sys_ai_name = 数组(...)` 整块。
4. 若新增了英雄，确认它已存在于 `sys_hero_hp`，否则会被跳过。
