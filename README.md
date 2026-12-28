<div align="center">

# 指尖之光 · 汉语盲文转换工具

**中文 → 国家通用盲文（GF 0019-2018）的六点方阵、逐字对照与打印排版**

Python · Flask · jieba · pypinyin · SQLite

</div>

---

## 一、这个项目解决什么问题

汉语盲文规则（21 声母、34 韵母、调号、标点、分词连写、简写）对普通人门槛很高：
想为视障朋友做一份可触摸的材料，却不知道“这个字该点哪几个点、逗号占几个方”。

**指尖之光**让使用者**不需要懂盲文**：粘贴一句话，立刻得到点序、六点方阵与可直接打印的排版。
面向**普通师生、特殊教育教师、助残志愿者**。

| 输入 | 字数 | 输出方数 | 说明 |
|---|---|---|---|
| `今天天气很好` | 6 | **18 方** | 每字 3 方（声母+韵母+调号） |
| `今天天气很好，出太阳了` | 11 | **29 方** | 含 1 个逗号（1 方），满足方数不变量 |

## 二、效果演示

### 转换结果与逐字对照

<img src="screenshots/ui-result.png" alt="转换结果与逐字对照" width="720">

### 打印排版与六点可视化（默认每行 20 方，Ctrl+P 直接打印）

<img src="screenshots/ui-print.png" alt="打印排版与六点图" width="720">

### 系统架构

<img src="screenshots/arch.png" alt="系统功能架构图" width="720">

### 自检通过（`python selfcheck.py`）

<img src="screenshots/selfcheck.png" alt="selfcheck 自检通过" width="720">

> 更多页面：[首页](screenshots/home.png) · [完整页面全览](screenshots/fullpage.png)

## 三、功能

- **整句转换**：汉字 → 盲文点序 + Unicode 盲文串 + 六点方阵
- **规则落地**：21 声母 / 34 韵母 / 4 调号；9.2 声母自成音节、9.4 他/它特殊拼写、
  10.2.1~10.2.8 声调省写、11.1 六字简写、第 8 章多方标点、附录 B 数字
- **分词连写**：jieba 分词，4 字以上长词按语节切分（12.2.3）
- **打印排版**：每行方数可调（默认 20 方），浏览器 Ctrl+P 直接打印
- **历史记录**：SQLite 本地保存，支持单条删除、选中删除、清空全部
- **容错**：生僻字进入“无法转换”提示且不中断；规则表脏数据在转换入口拦截

## 四、技术栈与架构

| 层 | 文件 | 职责 |
|---|---|---|
| 规则层 | `braille_table.py` | 纯数据：声母/韵母/调号/标点/简写，**改方案规则不必改代码** |
| 转换层 | `converter.py`、`layout.py` | 分词 → 拼音 → 声韵切分 → 点号串；每行方数切分 |
| 展示层 | `app.py`、`templates/index.html` | 路由、视图组装（`cells` / `lines` / `detail`）、渲染 |
| 校验 | `selfcheck.py` | 表项合法性 + 方数不变量 + 方案例词比对 |
| 存储 | `data/history.db` | SQLite（运行期自动生成，`*.db` 不进仓库） |

三层之间的唯一契约是**点号串**：`'235'` 表示一方，`['5','23']` 表示两方。

## 五、环境依赖

- Python **3.9+**（开发环境 3.11；Flask 3.1 要求 Python ≥ 3.9）
- `flask>=3.1.2`、`pypinyin>=0.56.0`、`jieba>=0.42.1`（见 [`requirements.txt`](requirements.txt)）
- 前端 Bootstrap 5 已本地化到 `static/`，**断网也能跑**

## 六、安装与启动

```bash
# 1) 克隆（或下载 zip 解压）
git clone https://github.com/Clysmy3/fingers-of-light.git
cd fingers-of-light

# 2) 装依赖（国内网络慢可加清华源）
pip install -r requirements.txt
#   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 3) 启动
python app.py
```

浏览器访问 <http://127.0.0.1:5000/>，看到输入框即成功。

## 七、使用步骤

1. 在文本框输入中文，例如 `今天天气很好，出太阳了`；
2. 点「转换」，页面显示「转换结果（N 方）」、盲文串与逐字对照表；
3. 核对每个字的**拼音、点序、六点方阵**；
4. 需要纸质材料：用「打印排版」（默认每行 20 方），`Ctrl+P` 打印；
5. 想留档：保存到历史记录，可单条删除、选中删除、清空全部；
6. 遇到生僻字：会列入“无法转换”提示，其余字符照常转换。

## 八、自检（改规则表后必须运行）

```bash
python selfcheck.py
```

**期望输出**：

```
PUNCT 非法项： 无
总方数 29 / 逐字累加 29
自检通过
```

校验三件事：① 规则表无非法点号串；② **总方数 = 逐字方数累加**（不变量）；
③ 与方案原文例词逐条比对（省调、简写、特殊拼写、多方标点、数字）。

## 九、目录结构

```
fingers-of-light/
├── app.py               # Flask 入口与视图组装
├── converter.py         # 转换核心（分词 / 拼音 / 点位 / 省调 / 简写）
├── braille_table.py      # 规则数据表（纯数据，与逻辑分离）
├── layout.py             # 每行方数排版切分
├── selfcheck.py          # 自检脚本
├── requirements.txt      # 依赖清单
├── LICENSE               # MIT
├── README.md
├── AI对话记录.md          # 开发过程、提示词原文与七轮迭代
├── templates/index.html  # 单页模板
├── static/               # 本地化 Bootstrap，离线可用
├── screenshots/          # 运行截图（README 引用，英文文件名）
├── data/                 # 运行期 SQLite 库（.gitkeep 占位，*.db 不进仓库）
└── .gitignore
```

## 十、设计要点（四条工程结论）

1. **规则与逻辑分离**：方案条目只写在 `braille_table.py`，改规则不动代码；
2. **字符串 = 一方，列表 = 多方**：`'，': '5'`、`'。': ['5','23']`，
   避免把“两个方”误读成“一方两点”；
3. **校验前移（fail-fast）**：脏数据在 `convert()` 入口拦截，而不是在渲染层抛 `int()` 错误；
4. **命名即文档**：`cells`（扁平方列表）与 `lines`（分行二维列表）严格区分，
   避免“名为行、实为方”的语义错位。

## 十一、常见问题 FAQ

| 现象 | 原因 | 解决 |
|---|---|---|
| `OSError: [WinError 10048] ... 5000` | 5000 端口被占用 | `app.py` 里改 `app.run(port=5001)`，或关掉占用端口的进程 |
| 装依赖很慢/超时 | 默认 PyPI 源 | `pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple` |
| 某些字提示“无法转换” | 生僻字/符号不在规则表 | 属预期行为，其余字符照常转换；可在表中补条目后跑自检 |
| Ctrl+P 没反应 | 打印区域被 `@media print` 隐藏 | 先点“打印排版”区域再 Ctrl+P，或用打印预览确认 |
| 多音字读音不对 | pypinyin 默认读音 | 属已知限制（见 AI对话记录.md），如“地道”需人工校订 |

## 十二、数据来源与原创声明

- 规则依据：教育部、国家语委、中国残联《国家通用盲文方案》（GF 0019-2018）
  第 5、6、7、8、9、10、11 章及附录 B，逐表手工录入并与方案扫描原件逐项核对；
- 代码为本项目原创，未复制他人实现；第三方库（Flask、jieba、pypinyin）遵循各自开源协议；
- 开发过程使用 AI 辅助（Trae / GLM + 智谱清言），**所有 AI 生成内容均经人工对照方案原文校验**，
  七轮缺陷迭代与提示词原文见 [`AI对话记录.md`](AI对话记录.md)。

## 十三、许可

本项目采用 [MIT License](LICENSE)。
