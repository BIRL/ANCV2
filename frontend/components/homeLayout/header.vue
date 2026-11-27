<template>
  <div>
    <header
      class="px-3 sm:px-6 md:px-12 lg:px-20 py-2 gap-2 h-14 sm:h-16 w-full flex flex-row items-center justify-between border-b fixed top-0 bg-white/95 backdrop-blur-sm z-50"
    >
      <!-- Logo Section -->
      <HomeLayoutHeaderIcon />

      <!-- Desktop Navigation -->
      <HomeLayoutHeaderNavSection class="hidden lg:flex" />

      <!-- Desktop Quick Section -->
      <div class="hidden lg:flex items-center gap-4">
        <Separator orientation="vertical" class="h-6" />
        <HomeLayoutHeaderQuickSection />
      </div>

      <!-- Mobile Menu Button -->
      <button
        @click="toggleMobileMenu"
        class="lg:hidden p-2 rounded-md hover:bg-gray-100 transition-colors"
        aria-label="Toggle mobile menu"
      >
        <Icon
          :name="
            isMobileMenuOpen
              ? 'material-symbols:close'
              : 'material-symbols:menu'
          "
          class="text-2xl"
        />
      </button>
    </header>

    <!-- Mobile Menu Overlay -->
    <div
      v-if="isMobileMenuOpen"
      class="lg:hidden fixed inset-0 bg-black/50 z-40"
      @click="closeMobileMenu"
    ></div>

    <!-- Mobile Menu -->
    <div
      v-if="isMobileMenuOpen"
      class="lg:hidden fixed top-14 sm:top-16 right-0 w-64 h-full bg-white border-l shadow-lg z-50 transform transition-transform duration-300"
    >
      <div class="p-4">
        <!-- Mobile Navigation -->
        <nav class="mb-6">
          <ul class="space-y-3">
            <li v-for="item in navItems" :key="item">
              <NuxtLink
                :to="`/#${item.toLowerCase()}`"
                class="block py-2 px-3 text-base font-medium hover:text-primary hover:bg-gray-50 rounded-md transition-colors"
                @click="closeMobileMenu"
              >
                {{ item }}
              </NuxtLink>
            </li>
          </ul>
        </nav>

        <Separator class="my-4" />

        <!-- Mobile Quick Section -->
        <div class="flex flex-col space-y-3">
          <HomeLayoutHeaderQuickSection />
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
import { Separator } from "@/components/ui/separator";

const isMobileMenuOpen = ref(false);
const navItems = [
  "Integrations",
  "Pipeline",
  "Publications",
  // "Team",
  "Help",
  "Contact",
];

const toggleMobileMenu = () => {
  isMobileMenuOpen.value = !isMobileMenuOpen.value;
};

const closeMobileMenu = () => {
  isMobileMenuOpen.value = false;
};

// Close mobile menu on window resize
onMounted(() => {
  window.addEventListener("resize", () => {
    if (window.innerWidth >= 1024) {
      closeMobileMenu();
    }
  });
});
</script>

<style></style>
