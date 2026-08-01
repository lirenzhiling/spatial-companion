const WORKLET_NAME = 'pcm-capture-processor'
const TARGET_SAMPLE_RATE = 16_000

export class MicrophoneCapture {
  private stream: MediaStream | null = null
  private context: AudioContext | null = null
  private source: MediaStreamAudioSourceNode | null = null
  private worklet: AudioWorkletNode | null = null
  private silentOutput: GainNode | null = null

  async start(onAudioFrame: (frame: ArrayBuffer) => void): Promise<number> {
    if (this.context) {
      return this.context.sampleRate
    }

    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        autoGainControl: true,
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true
      },
      video: false
    })

    this.context = new AudioContext({
      latencyHint: 'interactive',
      sampleRate: TARGET_SAMPLE_RATE
    })
    const workletUrl = new URL(
      'pcm-capture-worklet.js',
      window.location.href
    ).href
    await this.context.audioWorklet.addModule(workletUrl)

    this.source = this.context.createMediaStreamSource(this.stream)
    this.worklet = new AudioWorkletNode(this.context, WORKLET_NAME)
    this.silentOutput = this.context.createGain()
    this.silentOutput.gain.value = 0

    this.worklet.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
      onAudioFrame(event.data)
    }

    this.source
      .connect(this.worklet)
      .connect(this.silentOutput)
      .connect(this.context.destination)

    if (this.context.state === 'suspended') {
      await this.context.resume()
    }

    return this.context.sampleRate
  }

  async stop(): Promise<void> {
    this.source?.disconnect()
    this.worklet?.disconnect()
    this.silentOutput?.disconnect()
    this.stream?.getTracks().forEach((track) => track.stop())

    if (this.context && this.context.state !== 'closed') {
      await this.context.close()
    }

    this.stream = null
    this.context = null
    this.source = null
    this.worklet = null
    this.silentOutput = null
  }
}
