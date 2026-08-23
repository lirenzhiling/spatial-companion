<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import characterImage from './assets/character/gemini.png'
import CharacterStage from './components/CharacterStage.vue'
import DialogueBox from './components/DialogueBox.vue'
import { ReplyPaginator, streamReply } from './services/chat'
import { TranscriptionSession } from './services/transcription'

const speaker = ref('你')
const dialogue = ref('正在连接语音识别服务……')
const isListening = ref(false)
const TURN_SETTLE_DELAY_MS = 1_000
let replyVersion = 0
let activeReplyController: AbortController | null = null
let pendingReplyTimer: number | null = null
let transcriptVersion = 0
let finalizedTranscript = ''

const transcription = new TranscriptionSession({
  onStatus(message) {
    dialogue.value = message
  },
  onTranscript(text, isFinal) {
    const version = ++transcriptVersion
    cancelPendingReply()
    if (text) cancelActiveReply()

    if (isFinal) {
      finalizedTranscript = appendTranscript(finalizedTranscript, text)
    }

    const displayedTranscript = isFinal
      ? finalizedTranscript
      : appendTranscript(finalizedTranscript, text)
    speaker.value = '你'
    dialogue.value = displayedTranscript || '请继续说……'
    isListening.value = !isFinal

    if (isFinal && finalizedTranscript) {
      const completedTranscript = finalizedTranscript
      pendingReplyTimer = window.setTimeout(() => {
        pendingReplyTimer = null
        void handOffToAi(completedTranscript, version)
      }, TURN_SETTLE_DELAY_MS)
    }
  },
  onListeningChange(listening) {
    isListening.value = listening
  }
})

async function handOffToAi(text: string, version: number): Promise<void> {
  speaker.value = '你'
  dialogue.value = text

  await nextTick()
  await nextAnimationFrame()
  if (transcriptVersion !== version) return

  finalizedTranscript = ''
  await replyToUser(text)
}

async function replyToUser(text: string): Promise<void> {
  cancelActiveReply()
  const controller = new AbortController()
  const version = ++replyVersion
  activeReplyController = controller
  speaker.value = 'Gemini'
  dialogue.value = '正在思考……'

  try {
    const paginator = new ReplyPaginator()
    let displayedPage = ''
    let displayTask = Promise.resolve()
    const queuePages = (pages: string[]) => {
      for (const page of pages) {
        displayTask = displayTask.then(async () => {
          if (replyVersion !== version) return
          if (displayedPage) await waitForReading(displayedPage)
          if (replyVersion !== version) return
          dialogue.value = page
          displayedPage = page
        })
      }
    }

    await streamReply(
      text,
      (delta) => queuePages(paginator.push(delta)),
      controller.signal
    )
    queuePages(paginator.finish())
    await displayTask
  } catch (error) {
    if (replyVersion !== version || isAbortError(error)) return
    dialogue.value = error instanceof Error ? error.message : 'AI 回复失败，请稍后再试'
  } finally {
    if (replyVersion === version) {
      activeReplyController = null
    }
  }
}

function cancelActiveReply(): void {
  if (!activeReplyController) return

  replyVersion += 1
  activeReplyController.abort()
  activeReplyController = null
}

function cancelPendingReply(): void {
  if (pendingReplyTimer === null) return

  window.clearTimeout(pendingReplyTimer)
  pendingReplyTimer = null
}

function appendTranscript(current: string, next: string): string {
  if (!current) return next
  if (!next) return current
  return `${current}${next}`
}

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

function waitForReading(text: string): Promise<void> {
  const duration = Math.min(5_000, 1_900 + text.length * 45)
  return new Promise((resolve) => window.setTimeout(resolve, duration))
}

function nextAnimationFrame(): Promise<void> {
  return new Promise((resolve) => window.requestAnimationFrame(() => resolve()))
}

onMounted(() => {
  void transcription.start()
})

onBeforeUnmount(() => {
  cancelPendingReply()
  cancelActiveReply()
  void transcription.stop()
})
</script>

<template>
  <main class="companion-shell">
    <CharacterStage
      :src="characterImage"
      alt="Gemini 静态角色图片"
    />
    <DialogueBox
      :speaker="speaker"
      :text="dialogue"
      :listening="isListening"
    />
  </main>
</template>
