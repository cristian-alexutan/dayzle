<!--
  SignInPrompt: what a guest sees instead of something only accounts have, with a link to sign
  in that comes back here. A stand-in until the shared locked-page component exists.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'

import AppMessage from '@/shared/components/AppMessage.vue'

defineProps<{ message: string }>()

const { t } = useI18n()
const route = useRoute()
</script>

<template>
  <div class="sign-in-prompt" data-test="sign-in-prompt">
    <i class="pi pi-lock sign-in-prompt__icon" aria-hidden="true" />
    <AppMessage severity="secondary">{{ message }}</AppMessage>
    <RouterLink
      :to="{ path: '/login', query: { next: route.fullPath } }"
      class="sign-in-prompt__link"
      data-test="sign-in-link"
    >
      <i class="pi pi-user" aria-hidden="true" />
      {{ t('header.login') }}
    </RouterLink>
  </div>
</template>

<style scoped>
.sign-in-prompt {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding: 1.5rem 0;
  text-align: center;
}

.sign-in-prompt__icon {
  color: var(--dz-text-muted);
  font-size: 1.75rem;
}

.sign-in-prompt__link {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  border-radius: 9999px;
  background: var(--dz-primary);
  color: var(--dz-on-primary);
  font-weight: 700;
  text-decoration: none;
}

.sign-in-prompt__link:hover {
  background: var(--dz-primary-hover);
}
</style>
