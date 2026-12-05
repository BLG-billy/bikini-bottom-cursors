# 比奇堡居民鼠标指针 · 动作版

![动作版指针预览](motion-preview.gif)

适用于 Windows 10 和 Windows 11。17 种指针中有 16 种使用 Windows 原生 `.ani` 动画，默认海绵宝宝箭头保持静态。忙碌时派大星蹦跳，悬停链接时派大星举手，文字选择时章鱼哥探头。每段动画的点击位置固定。

## 安装与恢复

1. 下载并解压 [动作版安装包](https://github.com/BLG-billy/bikini-bottom-cursors/releases/latest)。
2. 双击 `install.cmd` 应用主题，无需管理员权限。
3. 双击 `restore.cmd` 恢复首次安装前的指针设置。重复安装会保留这份备份。

动画按 Windows 指针状态播放。主题无需常驻程序。

## 从源码构建

使用 Python 3.10 或更新版本。

```powershell
python -m pip install Pillow
python build.py
```

把透明背景角色放在 `art/`，在 `build.py` 中分配角色与指针状态，在 `poses.py` 中调整角色姿态。构建输出为 `cursors/`、`roles.txt` 和预览图。`ani.py` 负责封装 Windows 动画指针。

## 许可与素材

源码、安装脚本和文档使用 [MIT 许可证](LICENSE)。第三方角色图像及其衍生预览和指针图形的权利归各自权利人，素材来源见 [ARTWORK.md](ARTWORK.md)。这是爱好者主题。

项目受 [65636/naiwa-cursor](https://github.com/65636/naiwa-cursor) 的 Windows 指针主题部署方式启发。
