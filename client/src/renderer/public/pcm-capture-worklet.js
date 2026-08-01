const FRAME_SAMPLES = 1600

class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.frame = new Int16Array(FRAME_SAMPLES)
    this.offset = 0
  }

  process(inputs) {
    const samples = inputs[0]?.[0]
    if (!samples) {
      return true
    }

    for (let index = 0; index < samples.length; index += 1) {
      const sample = Math.max(-1, Math.min(1, samples[index]))
      this.frame[this.offset] =
        sample < 0 ? sample * 0x8000 : sample * 0x7fff
      this.offset += 1

      if (this.offset === FRAME_SAMPLES) {
        const completedFrame = this.frame
        this.port.postMessage(completedFrame.buffer, [completedFrame.buffer])
        this.frame = new Int16Array(FRAME_SAMPLES)
        this.offset = 0
      }
    }

    return true
  }
}

registerProcessor('pcm-capture-processor', PcmCaptureProcessor)

