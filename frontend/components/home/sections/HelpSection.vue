<template>
  <div
    id="help"
    class="py-12 sm:py-16 lg:py-20 px-4 sm:px-6 lg:px-8 bg-indigo-50"
  >
    <div class="max-w-7xl mx-auto">
      <!-- Section Header -->
      <div class="text-center mb-12 sm:mb-16">
        <h2
          class="text-3xl sm:text-4xl lg:text-5xl font-bold text-gray-900 mb-4"
        >
          Help & Resources
        </h2>
        <p class="text-lg text-gray-600 max-w-2xl mx-auto">
          Get started with AutoNetCan using our comprehensive documentation and
          video tutorials
        </p>
      </div>

      <!-- Download Manual Section -->
      <div class="text-center mb-12 sm:mb-16">
        <a
          href="/manual/AutoNetCan User Manual - v4.pdf"
          download="AutoNetCan-User-Manual.pdf"
          class="inline-flex items-center gap-3 bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 sm:px-8 sm:py-4 rounded-lg font-medium text-base sm:text-lg transition-colors duration-200 shadow-md hover:shadow-lg"
        >
          <Icon name="uil:file-download-alt" class="text-xl sm:text-2xl" />
          Download User Manual
        </a>
      </div>

      <!-- Video Tutorials Section -->
      <div class="mb-8">
        <h3
          class="text-2xl sm:text-3xl font-bold text-gray-900 text-center mb-8 sm:mb-12"
        >
          Video Tutorials
        </h3>

        <!-- Tutorials Grid -->
        <div
          class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6 sm:gap-8 items-stretch"
        >
          <!-- Tutorial 1 -->
          <div
            class="flex flex-col h-full min-w-0 bg-white border border-gray-200 rounded-lg p-4 sm:p-6 shadow-md hover:shadow-lg transition-shadow duration-300"
          >
            <h4
              class="text-lg sm:text-xl font-semibold text-gray-900 mb-3 min-h-[4rem] sm:min-h-[4.5rem]"
            >
              Tutorial 1: Breast Cancer Network
            </h4>
            <p
              class="text-sm sm:text-base text-gray-600 mb-4 min-h-[2.5rem] sm:min-h-[3rem]"
            >
              A walkthrough of breast cancer network construction
            </p>
            <div class="relative mt-auto w-full aspect-video shrink-0">
              <iframe
                class="absolute inset-0 w-full h-full rounded border"
                src="https://www.youtube.com/embed/G-pg4teshIw?si=yTmgXkZGAM1jEAB7"
                title="YouTube video player"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
          </div>

          <!-- Tutorial 2 -->
          <div
            class="flex flex-col h-full min-w-0 bg-white border border-gray-200 rounded-lg p-4 sm:p-6 shadow-md hover:shadow-lg transition-shadow duration-300"
          >
            <h4
              class="text-lg sm:text-xl font-semibold text-gray-900 mb-3 min-h-[4rem] sm:min-h-[4.5rem]"
            >
              Tutorial 2: Prostate Cancer Network
            </h4>
            <p
              class="text-sm sm:text-base text-gray-600 mb-4 min-h-[2.5rem] sm:min-h-[3rem]"
            >
              A walkthrough of prostate cancer network construction
            </p>
            <div class="relative mt-auto w-full aspect-video shrink-0">
              <iframe
                class="absolute inset-0 w-full h-full rounded border"
                src="https://www.youtube.com/embed/Dj3QyF8FgNg?si=mdKEg8ifEDVAST0R&amp;controls=0"
                title="YouTube video player"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
          </div>

          <!-- Tutorial 3 -->
          <div
            class="flex flex-col h-full min-w-0 bg-white border border-gray-200 rounded-lg p-4 sm:p-6 shadow-md hover:shadow-lg transition-shadow duration-300"
          >
            <h4
              class="text-lg sm:text-xl font-semibold text-gray-900 mb-3 min-h-[4rem] sm:min-h-[4.5rem]"
            >
              Tutorial 3: Cytoscape Visualization
            </h4>
            <p
              class="text-sm sm:text-base text-gray-600 mb-4 min-h-[2.5rem] sm:min-h-[3rem]"
            >
              Network construction and visualization in Cytoscape
            </p>
            <div class="relative mt-auto w-full aspect-video shrink-0">
              <iframe
                class="absolute inset-0 w-full h-full rounded border"
                src="https://www.youtube.com/embed/YF9FBXg5B2I?si=vlptQs77Ozzf4wWX"
                title="AutoNetCan Tutorial 3: Cytoscape Visualization"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
          </div>

          <!-- Tutorial 4 -->
          <div
            class="flex flex-col h-full min-w-0 bg-white border border-gray-200 rounded-lg p-4 sm:p-6 shadow-md hover:shadow-lg transition-shadow duration-300"
          >
            <h4
              class="text-lg sm:text-xl font-semibold text-gray-900 mb-3 min-h-[4rem] sm:min-h-[4.5rem]"
            >
              Tutorial 4: TISON Analysis
            </h4>
            <p
              class="text-sm sm:text-base text-gray-600 mb-4 min-h-[2.5rem] sm:min-h-[3rem]"
            >
              Network construction with visualization and analysis in TISON
            </p>
            <div class="relative mt-auto w-full aspect-video shrink-0">
              <iframe
                class="absolute inset-0 w-full h-full rounded border"
                src="https://www.youtube.com/embed/GT80XkIajq4?si=7ofqIqR7ZMPuuRBe"
                title="AutoNetCan Tutorial 4: TISON Analysis"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
          </div>

          <!-- Tutorial 5 -->
          <div
            class="flex flex-col h-full min-w-0 bg-white border border-gray-200 rounded-lg p-4 sm:p-6 shadow-md hover:shadow-lg transition-shadow duration-300"
          >
            <h4
              class="text-lg sm:text-xl font-semibold text-gray-900 mb-3 min-h-[4rem] sm:min-h-[4.5rem]"
            >
              Tutorial 5: Cosmograph Visualization
            </h4>
            <p
              class="text-sm sm:text-base text-gray-600 mb-4 min-h-[2.5rem] sm:min-h-[3rem]"
            >
              Network visualization using Cosmograph
            </p>
            <div class="relative mt-auto w-full aspect-video shrink-0">
              <iframe
                class="absolute inset-0 w-full h-full rounded border"
                src="https://www.youtube.com/embed/r6pPq9ORewQ?si=E15jQfk1u1zL_mmf"
                title="AutoNetCan Tutorial 5: Cosmograph Visualization"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
          </div>

          <!-- Tutorial 6 -->
          <div
            class="flex flex-col h-full min-w-0 bg-white border border-gray-200 rounded-lg p-4 sm:p-6 shadow-md hover:shadow-lg transition-shadow duration-300"
          >
            <h4
              class="text-lg sm:text-xl font-semibold text-gray-900 mb-3 min-h-[4rem] sm:min-h-[4.5rem]"
            >
              Tutorial 6: Creating a Personalized Network
            </h4>
            <p
              class="text-sm sm:text-base text-gray-600 mb-4 min-h-[2.5rem] sm:min-h-[3rem]"
            >
              A walkthrough of creating a personalized network
            </p>
            <div class="relative mt-auto w-full aspect-video shrink-0">
              <iframe
                class="absolute inset-0 w-full h-full rounded border"
                src="https://www.youtube.com/embed/g-AlKNuiL80?si=coIS2_Nul-4XH4pr"
                title="AutoNetCan Tutorial 6: Creating a Personalized Network"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
// No imports needed anymore
</script>

<style scoped>
/* No additional styles needed */
</style>
