# 我的工作室

Windows 11 本地个人工作台，用于统一管理项目、考试、学习任务以及关注与收藏。数据保存在本机 SQLite 数据库中。

## 使用

- 首次安装请在项目目录运行 `.\setup.ps1`，随后运行 `.\start.ps1` 启动，按 Ctrl+C 停止。
- 已配置本机快捷方式的用户可双击“我的工作室”启动，双击“停止我的工作室服务”停止。快捷方式仅保存在本机。
- 仅关闭网页不会停止后台服务。

默认关闭调试。首次运行会在本机生成 `data/django-secret`，也可通过环境变量 `DJANGO_SECRET_KEY` 指定。请勿分享数据目录或环境配置文件。

## 主要功能

- 项目：自定义类型、项目进度、工作任务、归档与搜索。
- 考试：自定义考试类型、倒计时、学习进度和学习任务。
- 关注与收藏：人物、文章、课程、GitHub 项目、渠道、多标签、搜索及卡片/列表视图。
- 总览：按项目、考试、关注与收藏三个层级聚合重要信息。
- 设置：修改工作台名称。

## 技术与数据

- Django 5.2、SQLite、HTML/CSS/JavaScript、Bootstrap、SortableJS。
- 数据库位置：`data/studio.sqlite3`。
- 历史考试表仍保留用于旧数据兼容，新功能使用统一学习任务模型。

## 验证

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe -m pytest
```
