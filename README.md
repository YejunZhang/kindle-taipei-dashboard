# Kindle 台北天气墨水屏仪表盘 (1072×1448)

使用 **GitHub Actions** 每 30 分钟自动从 [Open-Meteo](https://open-meteo.com/) 拉取台北实时天气与未来 5 日预报，渲染成 8-bit 灰度 PNG（1072×1448，适配 Kindle Paperwhite 3 / Voyage），供越狱后的 Kindle 通过 Wi-Fi 定时拉取并休眠显示。

## 1. 启用云端自动渲染
1. 将本目录推送到一个 **Public** GitHub 仓库（如 `kindle-taipei-dashboard`）。
2. 在 GitHub 仓库打开 **Actions** 标签页，手动点击一次 **Run workflow** 测试运行。
3. 运行成功后，仪表盘图片的永久访问地址为：
   ```text
   https://raw.githubusercontent.com/<你的用户名>/<仓库名>/output/dashboard.png
   ```

## 2. 配置 Kindle 端
编辑 Kindle 里的 `/Volumes/Kindle/extensions/weatherdash/config.txt`，把 `IMAGE_URL=` 改为上面的地址即可。

在 Kindle 书架打开 **KUAL → Taipei Weather Dashboard**：
- **立即刷新一次（测试）**：不退出原生系统，直接刷屏预览效果（按电源键或触摸可恢复原生界面）。
- **启动自动仪表盘（省电循环）**：关闭原生 UI，每 30 分钟自动联网拉图刷新并进入深度休眠；如需恢复正常看书，长按电源键重启 Kindle 即可。
