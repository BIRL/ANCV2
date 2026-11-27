<template>
  <div class="min-h-screen">
    <HeroSection />
    <IntegrationsSection />
    <PipelineSection />
    <PublicationsSection />
    <!-- <TeamSection /> -->
    <HelpSection />
    <ContactSection />
  </div>
</template>

<script lang="ts" setup>
import { onMounted, watch } from "vue";
import { useRoute } from "vue-router";

const route = useRoute();

const scrollToSection = (hash: string) => {
  const id = hash.slice(1);
  setTimeout(() => {
    const element = document.getElementById(id);
    if (element) {
      element.scrollIntoView({ behavior: "smooth" });
    }
  }, 100);
};

onMounted(() => {
  if (route.hash) {
    scrollToSection(route.hash);
  }
});

watch(
  () => route.hash,
  (newHash) => {
    if (newHash) {
      scrollToSection(newHash);
    }
  }
);
</script>

<style></style>
