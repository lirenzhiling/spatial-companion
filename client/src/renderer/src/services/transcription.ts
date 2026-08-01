import { MicrophoneCapture } from './microphone'

const TRANSCRIPTION_URL = 'ws://127.0.0.1:8765/ws/v1/transcribe'
const HEALTH_URL = 'http://127.0.0.1:8765/health'

interface TranscriptionCallbacks {
  onStatus: (message: string) => void
  onTranscript: (text: string, isFinal: boolean) => void
  onListeningChange: (listening: boolean) => void
}

interface ServerMessage {
  type: 'status' | 'partial' | 'final' | 'error'
  text?: string
  message?: string
}

export class TranscriptionSession {
  private readonly microphone = new MicrophoneCapture()
  private socket: WebSocket | null = null
  private stopped = false

  constructor(private readonly callbacks: TranscriptionCallbacks) {}

  async start(): Promise<void> {
    this.stopped = false
    this.callbacks.onStatus('正在连接语音识别服务……')

    try {
      await this.ensureServiceReady()
      this.socket = await this.connect()
      const pendingFrames: ArrayBuffer[] = []
      let configured = false

      const sampleRate = await this.microphone.start((frame) => {
        if (!configured) {
          pendingFrames.push(frame)
          return
        }

        if (this.socket?.readyState === WebSocket.OPEN) {
          this.socket.send(frame)
        }
      })

      this.socket.send(
        JSON.stringify({
          type: 'start',
          version: 1,
          format: 'pcm',
          sampleRate
        })
      )
      configured = true

      for (const frame of pendingFrames) {
        if (this.socket.readyState === WebSocket.OPEN) {
          this.socket.send(frame)
        }
      }

      this.callbacks.onListeningChange(true)
      this.callbacks.onStatus('麦克风已开启，请说话……')
    } catch (error) {
      await this.microphone.stop()
      this.callbacks.onListeningChange(false)
      this.callbacks.onStatus(this.describeError(error))
    }
  }

  private async ensureServiceReady(): Promise<void> {
    let response: Response

    try {
      response = await fetch(HEALTH_URL, {
        signal: AbortSignal.timeout(3_000)
      })
    } catch {
      throw new Error('语音识别服务未启动')
    }

    if (!response.ok) {
      throw new Error('语音识别服务状态异常')
    }

    const health = (await response.json()) as {
      transcriptionConfigured?: boolean
    }
    if (!health.transcriptionConfigured) {
      throw new Error(
        '语音服务未配置，请先填写 server/.env 中的百炼 API Key'
      )
    }
  }

  async stop(): Promise<void> {
    this.stopped = true
    await this.microphone.stop()
    this.socket?.close(1000, 'client stopped')
    this.socket = null
    this.callbacks.onListeningChange(false)
  }

  private connect(): Promise<WebSocket> {
    return new Promise((resolve, reject) => {
      const socket = new WebSocket(TRANSCRIPTION_URL)
      socket.binaryType = 'arraybuffer'

      const timeout = window.setTimeout(() => {
        socket.close()
        reject(new Error('语音识别服务连接超时'))
      }, 5_000)

      socket.onopen = () => {
        window.clearTimeout(timeout)
        resolve(socket)
      }

      socket.onerror = () => {
        window.clearTimeout(timeout)
        reject(new Error('语音识别服务未启动'))
      }

      socket.onmessage = (event: MessageEvent<string>) => {
        const message = JSON.parse(event.data) as ServerMessage

        if (message.type === 'partial' || message.type === 'final') {
          this.callbacks.onTranscript(
            message.text ?? '',
            message.type === 'final'
          )
          return
        }

        if (message.type === 'status') {
          this.callbacks.onStatus(message.message ?? '请说话……')
          return
        }

        if (message.type === 'error') {
          this.callbacks.onListeningChange(false)
          this.callbacks.onStatus(message.message ?? '语音识别失败')
        }
      }

      socket.onclose = () => {
        if (!this.stopped) {
          this.callbacks.onListeningChange(false)
        }
      }
    })
  }

  private describeError(error: unknown): string {
    if (error instanceof DOMException && error.name === 'NotAllowedError') {
      return '麦克风权限被拒绝，请在系统设置中允许访问麦克风'
    }

    if (error instanceof DOMException && error.name === 'NotFoundError') {
      return '没有检测到可用的麦克风'
    }

    return error instanceof Error ? error.message : '无法启动语音识别'
  }
}
