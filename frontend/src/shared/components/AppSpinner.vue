<!-- AppSpinner: the app's loading indicator, over PrimeVue's ProgressSpinner. -->
<script setup lang="ts">
import ProgressSpinner from 'primevue/progressspinner'
</script>

<template>
  <ProgressSpinner class="app-spinner" style="width: 3rem; height: 3rem" stroke-width="5" />
</template>

<style scoped>
/* One ink color, instead of PrimeVue's changing ones. */
.app-spinner :deep(.p-progressspinner-circle) {
  stroke: var(--dz-ink) !important;
  animation-name: p-progressspinner-dash !important;
  stroke-linecap: round;
}
</style>
