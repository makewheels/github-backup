# GitHub 数据整理与备份 — 待办

> 建立于 2026.11.21。用户要求：**代码留在 git/GitHub，数据文件（视频/模型/PDF/音频）移到百度网盘**；真正减小仓库体积需要重写 git 历史，等授权后做。
> 现在这轮的产出：数据文件已导出到 iCloud，等用户自己上传网盘。

## 已完成（2026.11.21）

- [x] 核查账号：`makewheels`，**222 个仓库、2.87 GB**（私有 29 个）
- [x] 核查大仓库构成：lol-api 672MB、geektime-courses 290MB、gta6-gift-card 249MB、AiTrainRollABall 207MB、Taobao 204MB、LibraryAppServer 193MB、WeFlow-archive 149MB、BalanceBall 137MB（前 8 个占 2.1GB）
- [x] 核对贺卡项目重复：A2 三份 md5 相同、A3 三份相同、A4 三份不同 → 可去重 200MB（工作区）
- [x] 写数据导出脚本 `export_data.py`（按扩展名+体积挑数据文件，按 sha256 去重，保留仓库内相对路径）
- [x] 导出到 `~/Library/Mobile Documents/com~apple~CloudDocs/GitHub数据-2026.11.21/`

## 待办

### 1. 用户手动上传网盘（他回去做）

iCloud 目录：`GitHub数据-2026.11.21/` → 百度网盘 `/apps/bdpan/github-backup/2026.11.21/`

> 我（助手）只能写 `/apps/bdpan/` 下自己的应用目录，且**不删网盘任何既有文件**。

### 2. 贺卡项目结构改造（gta6-gift-card）

```
打印/
  _共用/A2-Leonida地图.pdf     ← 三份完全相同，只留一份
  _共用/A3-十页.pdf            ← 三份完全相同，只留一份
  黑龙江-邓化臻/A4-贺卡.pdf
  广东-林耀勇/A4-贺卡.pdf
  上海-张敏/A4-贺卡.pdf
```

工作区 303MB → 102MB。**仅去重不减仓库体积**（历史里大文件还在）。

### 3. 真正减体积：重写 git 历史（等授权）

- 方案 B（推荐）：`git filter-repo --path <大文件> --invert-paths` 摘掉历史大文件，force push，仓库降到约 60–100MB
- 方案 C：重建干净仓库，历史全丢
- 涉及仓库：gta6-gift-card、geektime-courses、AiTrainRollABall、LibraryAppServer、BalanceBall、BookPosition、sign-app、three-minute-class 等
- **不可逆，必须用户明确点头**

### 4. 定期备份（脚本已规划，未实现定时）

- 每月 1 号 03:30，保留 3 份（约 9GB）
- 内容：全部 222 个仓库的 `git clone --mirror` + `git bundle --all` + issues/PR/releases JSON
- 存放：百度网盘 `/apps/bdpan/github-backup/`（对象存储要花钱，网盘免费）
- 失败飞书告警
- 本机只做中转，跑完即删

### 5. GitHub 官方全量导出（等权限）

- `POST /user/migrations` 可一次导出「代码 + issues + PR + releases + wiki」的 tar.gz
- 现状：**403，缺 `admin:org` scope**
- 解决：`gh auth refresh -h github.com -s admin:org`（需要用户在浏览器点一次授权）
- 备选（已实测可用，无需额外权限）：mirror clone + REST API 自己导

### 6. 顺手记下：微信聊天记录备份

用户提过想把微信聊天记录也导出备份（"就跟把微信聊天记录导出了备份一样"）——**他说"这个再说"**，暂不做。