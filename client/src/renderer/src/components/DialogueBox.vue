<script setup lang="ts">
defineProps<{
  speaker: string
  text: string
  listening: boolean
}>()
</script>

<template>
  <section
    class="dialogue-box"
    aria-live="polite"
    aria-label="当前对话"
  >
    <div class="dialogue-nameplate">
      <span
        class="listening-indicator"
        :class="{ active: listening }"
        aria-hidden="true"
      />
      <span>{{ speaker }}</span>
    </div>

    <p class="dialogue-text">
      {{ text }}
    </p>
  </section>
</template>

