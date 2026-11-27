<template>
  <HomeLayoutHeader />
  <slot />
  <!-- Footer -->
  <footer class="w-full py-4 sm:py-6 border-t bg-white shadow-lg mt-auto">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div
        class="flex flex-col sm:flex-row justify-center items-center gap-2 sm:gap-1"
      >
        <p
          class="text-gray-600 text-xs sm:text-sm text-center font-medium leading-relaxed"
        >
          © {{ new Date().getFullYear() }}
          <a
            href="https://birl.lums.edu.pk/"
            target="_blank"
            rel="noopener noreferrer"
            class="text-blue-600 hover:text-blue-800 hover:underline transition-colors font-semibold"
            >Biomedical Informatics & Engineering Research Laboratory (BIRL)</a
          >.
        </p>
      </div>
    </div>
  </footer>
</template>

<script lang="ts" setup>
const colorMode = useColorMode();
import { vAutoAnimate } from "@formkit/auto-animate/vue";
</script>

<style></style>
