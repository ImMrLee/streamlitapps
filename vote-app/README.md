# Streamlit 多人实时投票应用（一个问题 · 八个大选项）

一个可以直接部署到 **Streamlit Community Cloud** 的多人同时在线投票应用：

- **一个问题 + 八个大选项**：问题和 8 个大选项集中在项目根目录的 [`poll.toml`](poll.toml) 文件中，默认内容为空；填好后自动同步到应用，投票页以 2 列大按钮卡片的形式展示 8 个选项
- **输入 QQ 号投票（每个 QQ 号一票）**：参与者打开链接，输入自己的 QQ 号作为投票凭据即可投票，管理员不需要发投票码；同一个 QQ 号只能投一票，换浏览器/无痕窗口也无法重复投
- 「投票」页面：输入 QQ 号 → 点击一个大选项 → 确认投票 → 查看实时结果（每 3 秒自动刷新，多人在线同时看到最新票数）
- 「管理」页面：密码登录、查看投票状态、结束/重新开放投票、清空票数、下载投票结果 CSV、查看并下载 QQ 号投票记录 CSV
- **临时数据库**：数据保存在应用容器本地的 SQLite 文件里，不需要配置外部数据库；适合只收集一天、事后就删除的场景
- 界面：中文、亮/暗色主题自适应、原生 Streamlit 组件、图表带无障碍描述

## 如何修改投票内容（重点）

只需要改一个文件：**项目根目录的 `poll.toml`**。

本地路径：`/home/arthur/项目/vote-app/poll.toml`（部署到 GitHub 后，也可以直接在 GitHub 仓库里点开 `poll.toml` 用网页编辑并提交）。

默认内容为空：

```toml
question = ""
options = [
  "", "", "", "", "", "", "", "",
]
```

填写示例（`question` 填问题，`options` 必须正好 **8 个非空字符串**，不能重复）：

```toml
question = "你最喜欢的水果？"
options = [
  "苹果", "香蕉", "橙子", "葡萄",
  "西瓜", "草莓", "芒果", "桃子",
]
```

### 给每个选项加说明

在 `poll.toml` 里加一个可选的 `descriptions` 字段，它会显示在各自大选项按钮的下方：

```toml
descriptions = [
  "常见品种，口感清脆",
  "软糯香甜，补充能量",
  "酸甜多汁，维 C 丰富",
  "皮薄无籽，清甜爽口",
  "夏天消暑必备",
  "香气浓郁，酸甜可口",
  "果肉细腻，香甜软糯",
  "脆甜多汁，果香浓郁",
]
```

规则：

- `descriptions` 必须正好 **8 项**（和 8 个选项一一对应），每一项是字符串，可以留空 `""` 表示该选项不显示说明；不写 `descriptions` 时默认全部为空。
- `descriptions` 里的文字不需要和选项一样互不相同；每项最多 200 个字符。
- 如果 `descriptions` 不是 8 项，管理页会提示配置错误，不会更新当前投票。

同步规则：

- 本地保存 `poll.toml` 后刷新页面即可同步；线上提交到 GitHub 后 Community Cloud 会自动重新部署并同步。
- **注意：部署后、投票开始前把 `poll.toml` 改好**。投票当天不要推送代码或改 Secrets，否则应用会重新部署/重启，临时数据库里的票数会被清空。
- 如果填写有误（例如不是正好 8 个选项、有空白项、选项重复、问题为空、说明不是 8 项），管理页会显示配置提示，不会更新当前投票。
- **一旦已经有人投票，修改 `poll.toml`（包括修改选项说明）不会覆盖当前投票**；如需修改，先在「管理」页点「清空票数」，再改 `poll.toml`。

## 参与方式：输入 QQ 号（无需发投票码）

1. 把应用链接（或链接二维码）发到群里即可，**不需要管理员逐个发投票码**。
2. 参与者打开链接，在「投票」页输入自己的 QQ 号（5–11 位数字，不能以 0 开头），点「进入投票」。
3. 投票页显示问题和 8 个大选项按钮：点击一个大选项选中（可改选），再点「确认投票」提交；提交后不能修改。
4. 系统把 QQ 号作为投票凭据和所选选项一起记录；同一个 QQ 号只能投一票：换标签页、换浏览器、无痕窗口重新输入同一个 QQ 号都会显示「已投票」，无法再投。
5. 管理员在「管理」页下方「投票记录（QQ 号）」可以看到每条记录的 QQ 号、所选选项和投票时间，并可点击「下载投票记录 CSV」留档。

> 说明：QQ 号只做格式校验和去重记录，不是真正的 QQ 登录验证，理论上有人填别人的 QQ 号无法完全阻止；适合内部/信任范围内的活动。QQ 号会显示在管理员页面并保存在临时数据库中，活动结束删除应用或让应用休眠重置后即清空。

## 临时数据库说明（一天活动适用）

- 应用未配置外部数据库时会使用容器本地的 `votes.db`（SQLite），无需任何额外服务。
- Community Cloud 的容器文件系统是**临时的**：
  - 应用连续 **12 小时无访问流量**会休眠；
  - 休眠唤醒、手动 Reboot、修改 Secrets、向 GitHub 推送代码触发重新部署，都会清空 `votes.db`。
- 因此投票当天请：
  1. 提前把 `poll.toml` 改好、部署完成；
  2. 投票当天不要推送代码、不要修改 Secrets；
  3. 如果投票跨越两个时间段，注意中间不要超过 12 小时没人访问（可以提前打开页面保持活跃）；
  4. 活动结束后，在「管理」页点击 **「下载结果 CSV」** 和 **「下载投票记录 CSV」** 留档，然后再关闭/删除应用（或让它自然休眠）。
- 不要把 `votes.db` 提交到 GitHub（`.gitignore` 已忽略 `*.db`）；也不要把管理员密码提交到仓库。
- 如果以后想换成长期持久化的数据库，可在 Secrets 配置 `[database] url` 指向 PostgreSQL，并在 `requirements.txt` 加上 `psycopg2-binary`（代码已支持，默认不需要）。

## 项目结构

```
vote-app/
├── streamlit_app.py          # 入口：初始化数据库、同步 poll.toml、多页面导航
├── poll.toml                 # ★ 唯一的问题和 8 个大选项在这里修改
├── app_pages/
│   ├── vote.py               # 投票页（QQ 号入口、8 个大选项、实时结果）
│   └── admin.py              # 管理页（登录、投票管理、结果导出、QQ 投票记录）
├── db.py                     # SQLAlchemy 表结构与数据读写
├── poll_config.py            # 读取 poll.toml 并同步到数据库
├── voter_utils.py            # QQ 号格式校验与规范化
├── poll_utils.py             # 投票内容校验（问题 + 正好 8 个选项）
├── settings.py               # 从环境变量 / st.secrets 读取配置
├── tests/                    # pytest + Streamlit AppTest 测试
├── requirements.txt
└── .streamlit/
    ├── config.toml           # 主题配置
    ├── secrets.toml.example  # Secrets 模板
    └── secrets.toml          # 本地开发用（已 gitignore，不会提交）
```

## 本地运行

```bash
cd 项目/vote-app
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

本地默认读取 `.streamlit/secrets.toml` 里的管理员密码（当前为 `admin123`，仅本地开发用），数据库默认是项目目录下的 `votes.db`（SQLite）。

运行测试：

```bash
pip install pytest
pytest -q
```

## 部署到 Streamlit Community Cloud（临时数据库模式）

### 1. 把代码推到 GitHub

`.gitignore` 已排除 `.streamlit/secrets.toml` 和本地数据库文件，**不要把密码或 `votes.db` 提交到仓库**。

```bash
cd 项目/vote-app
git init -b main
git add .
git commit -m "Streamlit voting app: one question with 8 options"
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```

（也可以直接用 GitHub 网页或 GitHub Desktop 上传该文件夹。**投票当天不要推送新提交**，因为推送会触发重新部署并清空临时数据库。）

### 2. 在 Streamlit Community Cloud 部署

1. 打开 <https://share.streamlit.io>，用 GitHub 登录，点击 **Create app**。
2. 选择仓库、分支 `main`、入口文件 `streamlit_app.py`。
3. 点击 **Advanced settings**：
   - **Python version**：选 `3.12` 或 `3.13`
   - **Secrets**：只需要填管理员密码（不需要配置 `[database]`）：
     ```toml
     [admin]
     password = "换成一个强密码"
     ```
4. 点击 **Deploy**，等待构建完成，得到形如 `https://<app-name>.streamlit.app` 的公开链接。
5. 把链接或二维码发给大家即可；活动结束后下载结果 CSV 和投票记录 CSV。

## 需要知道的限制

- **临时数据库会随容器重置**：应用休眠唤醒、重启、重新部署、修改 Secrets 后，票数和 QQ 投票记录都会清空；重要结果请在活动结束前下载 CSV。
- **QQ 号仅作记录凭据**：没有验证 QQ 号归属，无法完全阻止填写他人 QQ 号；每个 QQ 号只能投一票由数据库唯一约束保证。
- **Community Cloud 免费实例**：应用连续 12 小时无人访问会休眠；再次访问需点击唤醒。
- **实时刷新频率**：结果区每 3 秒查询一次数据库，人数很多时可把 `app_pages/vote.py` 里的 `run_every="3s"` 调大（如 `"5s"` 或 `"10s"`）以降低负载。
