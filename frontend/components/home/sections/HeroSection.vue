<!-- Hero Section -->
<template>
  <div
    id="home"
    class="relative min-h-[60vh] sm:h-[70vh] lg:h-[75vh] flex flex-col bg-white"
  >
    <!-- Background -->
    <div class="video-container absolute inset-0 z-0">
      <img
        src="/assets/Images/17930.jpg"
        alt="Background"
        class="w-full h-full object-cover"
      />
    </div>

    <!-- Content overlay -->
    <div
      class="relative z-10 flex flex-col justify-between px-4 sm:px-8 lg:px-16 pt-16 sm:pt-20 lg:pt-20 pb-8 sm:pb-12 lg:pb-20 w-full h-full"
    >
      <!-- Mobile Layout: Text at top, button below -->
      <div class="lg:hidden flex flex-col h-full text-center">
        <!-- Text content -->
        <div class="max-w-full">
          <h1
            class="text-3xl sm:text-4xl md:text-5xl lg:text-6xl xl:text-7xl font-bold mb-3 sm:mb-4 lg:mb-6 leading-tight"
          >
            Welcome to AutoNetCan
          </h1>
          <p
            class="text-base sm:text-lg md:text-xl lg:text-2xl xl:text-3xl backdrop-blur-sm leading-relaxed"
          >
            An Automated Web Server to Construct Biomolecular Networks for
            Translational Cancer Systems Biology
          </p>
        </div>

        <!-- Button container -->
        <div class="flex justify-center items-center mt-8 sm:mt-10">
          <a href="/createNetwork">
            <Button
              class="text-lg sm:text-xl lg:text-2xl shadow-lg p-4 sm:p-5 lg:p-7 flex items-center gap-2 text-white hover:scale-105 transition-transform duration-200"
            >
              Start Creating Network
              <Icon
                name="material-symbols:arrow-right-alt-rounded"
                class="text-lg sm:text-xl lg:text-2xl"
              />
            </Button>
          </a>
        </div>
      </div>

      <!-- Desktop Layout: Centered content -->
      <div
        class="hidden lg:flex flex-col items-center justify-center h-full text-center"
      >
        <!-- Text content -->
        <div class="max-w-4xl mb-8">
          <h1
            class="text-3xl sm:text-4xl md:text-5xl lg:text-6xl xl:text-7xl font-bold mb-3 sm:mb-4 lg:mb-6 leading-tight"
          >
            Welcome to AutoNetCan
          </h1>
          <p
            class="text-base sm:text-lg md:text-xl lg:text-2xl xl:text-3xl backdrop-blur-sm leading-relaxed"
          >
            An Automated Web Server to Construct Biomolecular Networks for
            Translational Cancer Systems Biology
          </p>
        </div>

        <!-- Button -->
        <div class="flex justify-center items-center">
          <a href="/createNetwork">
            <Button
              class="text-lg sm:text-xl lg:text-2xl shadow-lg p-4 sm:p-5 lg:p-7 flex items-center gap-2 text-white hover:scale-105 transition-transform duration-200"
            >
              Start Creating Network
              <Icon
                name="material-symbols:arrow-right-alt-rounded"
                class="text-lg sm:text-xl lg:text-2xl"
              />
            </Button>
          </a>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
import { Button } from "@/components/ui/button";
</script>
