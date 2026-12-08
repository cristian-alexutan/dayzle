<!--
  SignInPrompt: shown to guests where signed-in players see their streaks or stats. The message
  links to the sign-in page, which brings the player back here afterwards.
-->
<script setup lang="ts">
import { useRoute } from 'vue-router'

defineProps<{ message: string }>()

const route = useRoute()
</script>

<template>
  <RouterLink
    class="sign-in-prompt"
    :to="{ path: '/login', query: route ? { next: route.fullPath } : {} }"
    data-test="sign-in-prompt"
  >
    <i class="pi pi-sign-in" aria-hidden="true" />
    <span>{{ message }}</span>
  </RouterLink>
</template>

<style scoped>
.sign-in-prompt {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--dz-primary-strong);
  font-weight: 600;
  text-decoration: none;
}

.sign-in-prompt:hover {
  text-decoration: underline;
}
</style>
