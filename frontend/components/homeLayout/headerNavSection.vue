<template>
  <nav class="flex-1 flex justify-end pr-5">
    <ul class="flex gap-4 sm:gap-6 lg:gap-8">
      <li v-for="item in navItems" :key="item">
        <NuxtLink
          :to="`/#${item.toLowerCase()}`"
          class="text-sm sm:text-base font-medium hover:text-primary transition-colors duration-200"
        >
          {{ item }}
        </NuxtLink>
      </li>
    </ul>
  </nav>
</template>

<script lang="ts" setup>
const navItems = [
  "Integrations",
  "Pipeline",
  "Publications",
  // "Team",
  "Help",
  "Contact",
];
</script>

<style></style>
