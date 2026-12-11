<!-- AppSelect: the app's dropdown, over PrimeVue's Select. Props and events pass straight through. -->
<script setup lang="ts">
import Select from 'primevue/select'
</script>

<template>
  <Select>
    <template v-for="name in Object.keys($slots)" #[name]="slotProps">
      <slot :name="name" v-bind="slotProps" />
    </template>
  </Select>
</template>
