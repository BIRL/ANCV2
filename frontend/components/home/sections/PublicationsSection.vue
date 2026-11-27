<template>
  <div
    id="publications"
    class="py-12 sm:py-16 lg:py-20 px-4 sm:px-6 lg:px-8 bg-gray-100""
  >
    <div class="max-w-7xl mx-auto">
      <!-- Section Header -->
      <div class="text-center mb-12 sm:mb-16">
        <h2
          class="text-3xl sm:text-4xl lg:text-5xl font-bold text-gray-900 mb-4"
        >
          Publications
        </h2>
        <p class="text-lg text-gray-600 max-w-2xl mx-auto">
          Our research contributions to cancer systems biology and personalized
          therapeutics
        </p>
      </div>

      <!-- Publications List -->
      <div class="space-y-8 sm:space-y-12">
        <!-- Publication 1 -->
        <div
          class="bg-white border border-gray-200 p-6 sm:p-8 shadow-md rounded-lg"
        >
          <div class="flex flex-col lg:flex-row gap-6 lg:gap-8">
            <div class="flex-1">
              <h3 class="text-xl sm:text-2xl font-semibold text-gray-900 mb-3">
                Atlantis - Attractor Landscape Analysis Toolbox for Cell Fate
                Discovery and Reprogramming
              </h3>
              <p class="text-gray-600 mb-4">Scientific Reports - Nature</p>
              <a
                href="https://www.nature.com/articles/s41598-018-22031-3"
                class="inline-flex items-center gap-2 text-blue-600 hover:text-blue-800 font-medium"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Icon name="mdi:book-open-page-variant" class="text-lg" />
                Read Publication
              </a>
            </div>
            <div class="flex-shrink-0 lg:w-96">
              <img
                src="@/assets/Images/atlantis.png"
                alt="Atlantis publication figure"
                class="w-full h-auto max-h-64 object-contain"
              />
            </div>
          </div>
        </div>

        <!-- Publication 2 -->
        <div
          class="bg-white border border-gray-200 p-6 sm:p-8 shadow-md rounded-lg"
        >
          <div class="flex flex-col lg:flex-row-reverse gap-6 lg:gap-8">
            <div class="flex-1">
              <h3 class="text-xl sm:text-2xl font-semibold text-gray-900 mb-3">
                Navigating Multi-scale Cancer Systems Biology towards
                Model-driven Personalized Therapeutics
              </h3>
              <p class="text-gray-600 mb-4">
                Frontiers in Oncology - Special Issue on "Combinatorial
                Approaches for Cancer Treatment"
              </p>
              <a
                href="https://www.frontiersin.org/journals/oncology/articles/10.3389/fonc.2021.712505/full"
                class="inline-flex items-center gap-2 text-blue-600 hover:text-blue-800 font-medium"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Icon name="mdi:book-open-page-variant" class="text-lg" />
                Read Publication
              </a>
            </div>
            <div class="flex-shrink-0 lg:w-96">
              <img
                src="@/assets/Images/multiscale.png"
                alt="Multi-scale publication figure"
                class="w-full h-auto max-h-64 object-contain"
              />
            </div>
          </div>
        </div>

        <!-- Publication 3 -->
        <div
          class="bg-white border border-gray-200 p-6 sm:p-8 shadow-md rounded-lg"
        >
          <div class="flex flex-col lg:flex-row gap-6 lg:gap-8">
            <div class="flex-1">
              <h3 class="text-xl sm:text-2xl font-semibold text-gray-900 mb-3">
                A Personalized Therapeutics Approach Using an In silico
                Drosophila Patient Model Reveals Optimal Chemo- and Targeted
                Therapy Combinations for Colorectal Cancer
              </h3>
              <p class="text-gray-600 mb-4">
                Frontiers in Oncology - Special Issue on "Combinatorial
                Approaches for Cancer Treatment"
              </p>
              <a
                href="https://www.frontiersin.org/journals/oncology/articles/10.3389/fonc.2021.692592/full"
                class="inline-flex items-center gap-2 text-blue-600 hover:text-blue-800 font-medium"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Icon name="mdi:book-open-page-variant" class="text-lg" />
                Read Publication
              </a>
            </div>
            <div class="flex-shrink-0 lg:w-96">
              <img
                src="@/assets/Images/drosophila.png"
                alt="Drosophila publication figure"
                class="w-full h-auto max-h-64 object-contain"
              />
            </div>
          </div>
        </div>

        <!-- Publication 4 -->
        <div
          class="bg-white border border-gray-200 p-6 sm:p-8 shadow-md rounded-lg"
        >
          <div class="flex flex-col lg:flex-row-reverse gap-6 lg:gap-8">
            <div class="flex-1">
              <h3 class="text-xl sm:text-2xl font-semibold text-gray-900 mb-3">
                CanSeer: A Method for Development and Clinical Translation of
                Personalized Cancer Therapeutics
              </h3>
              <p class="text-gray-600 mb-4">
                bioRxiv - the preprint server for Biology
              </p>
              <a
                href="https://pubmed.ncbi.nlm.nih.gov/40301468/"
                class="inline-flex items-center gap-2 text-blue-600 hover:text-blue-800 font-medium"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Icon name="mdi:book-open-page-variant" class="text-lg" />
                Read Publication
              </a>
            </div>
            <div class="flex-shrink-0 lg:w-96">
              <img
                src="@/assets/Images/canseer.png"
                alt="CanSeer publication figure"
                class="w-full h-auto max-h-64 object-contain"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
