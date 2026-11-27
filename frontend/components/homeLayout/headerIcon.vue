<template>
  <NuxtLink
    to="/#home"
    class="flex flex-row flex-grow lg:flex-none items-center space-x-1 sm:space-x-2 cursor-pointer hover:opacity-80 transition-opacity"
    @click.prevent="scrollToTop"
  >
    <Icon
      name="carbon:network-4-reference"
      class="text-2xl sm:text-3xl lg:text-4xl"
    />
    <h1 class="font-extrabold text-lg sm:text-xl lg:text-2xl">AutoNetCan</h1>
  </NuxtLink>
</template>

<script lang="ts" setup>
const route = useRoute();

const scrollToTop = async () => {
  if (route.path !== "/") {
    await navigateTo("/");
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
};
</script>

<style></style>
