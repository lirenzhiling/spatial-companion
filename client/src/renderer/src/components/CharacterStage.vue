<script setup lang="ts">
defineProps<{
  src: string
  alt: string
}>()
</script>

<template>
  <section
    class="character-stage"
    aria-label="桌宠角色"
  >
    <img
      class="character-image"
      :src="src"
      :alt="alt"
      draggable="false"
    />
  </section>
</template>

