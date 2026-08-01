const REPLY_STREAM_URL = 'http://127.0.0.1:8765/api/v1/reply/stream'
const MIN_PAGE_LENGTH = 22
const MAX_PAGE_LENGTH = 46

export class ReplyPaginator {
  private buffer = ''

  push(delta: string): string[] {
    this.buffer += delta
    return this.takePages(false)
  }

  finish(): string[] {
    return this.takePages(true)
  }

  private takePages(isFinal: boolean): string[] {
    const pages: string[] = []

    while (this.buffer.length > 0) {
      if (!isFinal && this.buffer.length < MAX_PAGE_LENGTH) break

      const splitAt = this.findSplitAt(isFinal)
      pages.push(this.buffer.slice(0, splitAt).trim())
      this.buffer = this.buffer.slice(splitAt).trimStart()
    }

    return pages.filter(Boolean)
  }

  private findSplitAt(isFinal: boolean): number {
    if (isFinal && this.buffer.length <= MAX_PAGE_LENGTH) {
      return this.buffer.length
    }

    const limit = Math.min(MAX_PAGE_LENGTH, this.buffer.length - 1)
    for (let index = limit; index >= MIN_PAGE_LENGTH; index -= 1) {
      if (/[，。！？；、,.!?;:：\n]/.test(this.buffer[index])) {
        return index + 1
      }
    }

    return limit + 1
  }
}

export async function streamReply(
  text: string,
  onDelta: (delta: string) => void,
  signal: AbortSignal
): Promise<void> {
  const response = await fetch(REPLY_STREAM_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
    signal
  })

  if (!response.ok || !response.body) {
    throw new Error('AI service request failed. Please try again.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let remainder = ''

  while (true) {
    const { done, value } = await reader.read()
    remainder += decoder.decode(value, { stream: !done }).replace(/\r/g, '')

    const events = remainder.split('\n\n')
    remainder = events.pop() ?? ''

    for (const event of events) {
      const completed = consumeEvent(event, onDelta)
      if (completed) return
    }

    if (done) break
  }

  if (remainder) consumeEvent(remainder, onDelta)
}

function consumeEvent(event: string, onDelta: (delta: string) => void): boolean {
  const eventName = event.match(/^event: (.+)$/m)?.[1]
  const dataText = event
    .split('\n')
    .filter((line) => line.startsWith('data:'))
    .map((line) => line.slice(5).trimStart())
    .join('\n')

  if (!eventName || !dataText) return false

  const data = JSON.parse(dataText) as { text?: string; message?: string }
  if (eventName === 'delta' && data.text) {
    onDelta(data.text)
    return false
  }

  if (eventName === 'error') {
    throw new Error(data.message ?? 'AI streaming reply failed.')
  }

  return eventName === 'done'
}
