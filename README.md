# Spatial Companion

一个按里程碑渐进实现的桌面空间陪伴应用。

当前状态：**Phase 1 — 全屏静态角色外壳**。

## 规划顺序

1. Electron + Vue 3 无边框全屏角色外壳
2. Python / FastAPI WebSocket 与 MiniMax 流式语音
3. 受限文件系统与应用调起工具
4. Playwright 浏览器陪逛
5. OpenCV 视觉感知与打包

第一阶段暂时使用静态角色图片。画面全屏显示，图片保持原始比例并放大到宽度或高度贴合屏幕，保证完整、不裁切，未覆盖的空间使用纯黑色填充。渲染层通过 `CharacterStage` 组件隔离角色实现，后续可替换为 Live2D，而不改变窗口、对话和音频模块。

详细目录说明见 [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md)。

## 前端开发

需要 Node.js 20 或更高版本；仓库当前固定使用 Node.js 22.14.0。

```powershell
nvm use 22.14.0
cd client
npm install
npm run dev
```

应用不显示标题栏、按钮、边框或阴影。按 `Esc` 退出。

## 实时语音识别

语音识别使用阿里云百炼 `paraformer-realtime-v2`。复制
`server/.env.example` 为 `server/.env`，填写本地密钥和业务空间：

```dotenv
DASHSCOPE_API_KEY=your-api-key
```

默认使用百炼共享 WebSocket 地址，不要求填写 Workspace ID。若 API Key
使用自定义权限，需要允许 `paraformer-realtime-v2`，并确认 IP 白名单允许
当前网络访问。

安装并启动后端：

```powershell
cd server
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

后端启动后再运行前端。应用会自动申请麦克风权限，并把实时识别结果显示在底部对话框中。

完成首次安装后，也可以从仓库根目录一键启动：

```powershell
nvm use 22.14.0
.\scripts\start.ps1
```

该脚本会同时管理后端和 Electron；按 `Esc` 退出应用后，后端也会停止。
