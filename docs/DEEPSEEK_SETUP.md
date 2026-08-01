# DeepSeek 单次回复配置

在 `server/.env` 新增下面这一行，并填入你自己的 DeepSeek API Key：

```dotenv
DEEPSEEK_API_KEY=your-deepseek-api-key
```

可选配置（通常不需要）：

```dotenv
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

应用会在语音识别产生一句最终文本后，将**仅这一句话**发送给 DeepSeek。后端以 SSE 将模型的流式输出持续推送给界面；界面会按自然断句排队、逐段显示，所以回答可以很长，但不会撑高对话框。不会发送先前对话、不会创建记忆库、也不会将 API Key 传给 Electron 前端。

填好后按 `Esc` 退出正在运行的应用，再在仓库根目录运行：

```powershell
.\scripts\start.ps1
```

如果你在模型回复还在显示时重新说话，客户端会取消上一回合的 SSE 请求并丢弃待显示的旧片段，只显示新一句话对应的回复。
