<template>
  <div
    id="pipeline"
    class="max-w-full flex flex-col justify-center items-center py-8 sm:py-12 lg:py-16 px-4 sm:px-6 lg:px-10 bg-white"
  >
    <div
      class="max-w-full sm:max-w-[90%] lg:max-w-[80%] flex flex-col justify-center items-center py-6 sm:py-8 lg:py-10 px-4 sm:px-6 lg:px-10"
    >
      <!-- Section Header -->
      <div class="w-full text-center mb-8 sm:mb-12 lg:mb-16">
        <h1
          class="text-3xl sm:text-4xl lg:text-5xl font-bold text-gray-900 mb-4"
        >
          AutoNetCan Pipeline
        </h1>
        <p
          class="text-base sm:text-lg lg:text-xl text-gray-600 max-w-3xl mx-auto"
        >
          A comprehensive workflow for constructing biomolecular networks for
          translational cancer systems biology
        </p>
      </div>

      <!-- Pipeline Steps Container -->
      <div class="w-full space-y-4 sm:space-y-6 lg:space-y-8">
        <!-- Step 1 -->
        <div class="w-full">
          <div
            class="flex flex-col lg:flex-row gap-6 sm:gap-8 lg:gap-12 items-start"
          >
            <div class="flex-1 space-y-4 order-1 lg:order-1">
              <div class="flex items-center gap-3 sm:gap-4">
                <span
                  class="bg-primary text-white rounded-full w-8 h-8 sm:w-10 sm:h-10 lg:w-12 lg:h-12 flex items-center justify-center text-sm sm:text-base lg:text-lg font-bold flex-shrink-0"
                >
                  1
                </span>
                <h2
                  class="text-xl sm:text-2xl lg:text-3xl font-bold text-gray-800"
                >
                  Acquisition of Nodes
                </h2>
              </div>
              <p
                class="text-sm sm:text-base lg:text-lg text-gray-600 leading-relaxed"
              >
                The development of a biomolecular cancer model starts with the
                acquisition of nodes from diverse multiscale sources. We
                integrate omics datasets from Genomic Data Commons (GDC),
                frequently mutated nodes, cancer signature genes, and
                therapeutic targets to ensure biological relevance and
                translational potential.
              </p>
            </div>
            <div
              class="w-full flex-1 flex justify-center items-center order-2 lg:order-2"
            >
              <img
                src="@/assets/Images/step1b.png"
                alt="Step 1: Acquisition of Nodes"
                class="w-72 h-44 sm:w-96 sm:h-72 lg:w-[28rem] lg:h-[21rem] object-contain"
              />
            </div>
          </div>
          <div class="w-full flex justify-center items-center">
            <Icon
              name="ri:arrow-down-wide-fill"
              class="text-3xl sm:text-4xl lg:text-5xl text-gray-400 h-12 w-12 sm:h-16 sm:w-16 lg:h-20 lg:w-20"
            />
          </div>
        </div>

        <!-- Step 2 -->
        <div class="w-full">
          <div
            class="flex flex-col lg:flex-row-reverse gap-6 sm:gap-8 lg:gap-12 items-start"
          >
            <div class="flex-1 space-y-4 order-1 lg:order-2">
              <div class="flex items-center gap-3 sm:gap-4">
                <span
                  class="bg-primary text-white rounded-full w-8 h-8 sm:w-10 sm:h-10 lg:w-12 lg:h-12 flex items-center justify-center text-sm sm:text-base lg:text-lg font-bold flex-shrink-0"
                >
                  2
                </span>
                <h2
                  class="text-xl sm:text-2xl lg:text-3xl font-bold text-gray-800"
                >
                  Node Enrichment
                </h2>
              </div>
              <p
                class="text-sm sm:text-base lg:text-lg text-gray-600 leading-relaxed"
              >
                Node enrichment is performed by leveraging Enrichr, MSigDB, and
                curated pathway databases to represent molecular functions,
                cellular compartmentalization, and biological processes. This
                enrichment populates the network model with key interactions and
                pathways essential for modelling cancer biology.
              </p>
            </div>
            <div
              class="w-full flex-1 flex justify-center items-center order-2 lg:order-1"
            >
              <img
                src="@/assets/Images/step2.png"
                alt="Step 2: Node Enrichment"
                class="w-72 h-44 sm:w-96 sm:h-72 lg:w-[28rem] lg:h-[21rem] object-contain"
              />
            </div>
          </div>
          <div class="flex justify-center items-center">
            <Icon
              name="ri:arrow-down-wide-fill"
              class="text-3xl sm:text-4xl lg:text-5xl text-gray-400 h-12 w-12 sm:h-16 sm:w-16 lg:h-20 lg:w-20"
            />
          </div>
        </div>

        <!-- Step 3 -->
        <div class="w-full">
          <div
            class="flex flex-col lg:flex-row gap-6 sm:gap-8 lg:gap-12 items-start"
          >
            <div class="flex-1 space-y-4 order-1 lg:order-1">
              <div class="flex items-center gap-3 sm:gap-4">
                <span
                  class="bg-primary text-white rounded-full w-8 h-8 sm:w-10 sm:h-10 lg:w-12 lg:h-12 flex items-center justify-center text-sm sm:text-base lg:text-lg font-bold flex-shrink-0"
                >
                  3
                </span>
                <h2
                  class="text-xl sm:text-2xl lg:text-3xl font-bold text-gray-800"
                >
                  Connecting Maps & Interactome
                </h2>
              </div>
              <p
                class="text-sm sm:text-base lg:text-lg text-gray-600 leading-relaxed"
              >
                The enriched node set is integrated into a comprehensive
                interactome using public databases such as INDRA, TRRUST,
                SIGNOR, and Omnipath. These resources inform activations and
                inhibitions, enabling the construction of a biologically
                informed network that maps essential molecular interactions and
                regulatory mechanisms.
              </p>
            </div>
            <div
              class="w-full flex-1 flex justify-center items-center order-2 lg:order-2"
            >
              <img
                src="@/assets/Images/step3.png"
                alt="Step 3: Connecting Maps & Interactome"
                class="w-72 h-44 sm:w-96 sm:h-72 lg:w-[28rem] lg:h-[21rem] object-contain"
              />
            </div>
          </div>
          <div class="flex justify-center items-center">
            <Icon
              name="ri:arrow-down-wide-fill"
              class="text-3xl sm:text-4xl lg:text-5xl text-gray-400 h-12 w-12 sm:h-16 sm:w-16 lg:h-20 lg:w-20"
            />
          </div>
        </div>

        <!-- Step 4 -->
        <div class="w-full">
          <div
            class="flex flex-col lg:flex-row-reverse gap-6 sm:gap-8 lg:gap-12 items-start"
          >
            <div class="flex-1 space-y-4 order-1 lg:order-2">
              <div class="flex items-center gap-3 sm:gap-4">
                <span
                  class="bg-primary text-white rounded-full w-8 h-8 sm:w-10 sm:h-10 lg:w-12 lg:h-12 flex items-center justify-center text-sm sm:text-base lg:text-lg font-bold flex-shrink-0"
                >
                  4
                </span>
                <h2
                  class="text-xl sm:text-2xl lg:text-3xl font-bold text-gray-800"
                >
                  Logical Modeling
                </h2>
              </div>
              <p
                class="text-sm sm:text-base lg:text-lg text-gray-600 leading-relaxed"
              >
                Using RNA sequencing data and interactome maps, we annotate
                network nodes to construct optimal Boolean network models. These
                models enable simulation and analysis, supporting downstream
                applications in cancer research and therapeutic discovery.
              </p>
            </div>
            <div
              class="w-full flex-1 flex justify-center items-center order-2 lg:order-1"
            >
              <img
                src="@/assets/Images/step4.png"
                alt="Step 4: Logical Modeling"
                class="w-72 h-44 sm:w-96 sm:h-72 lg:w-[28rem] lg:h-[21rem] object-contain"
              />
            </div>
          </div>
          <div class="flex justify-center items-center">
            <Icon
              name="ri:arrow-down-wide-fill"
              class="text-3xl sm:text-4xl lg:text-5xl text-gray-400 h-12 w-12 sm:h-16 sm:w-16 lg:h-20 lg:w-20"
            />
          </div>
        </div>

        <!-- Step 5 -->
        <div class="w-full">
          <div
            class="flex flex-col lg:flex-row gap-6 sm:gap-8 lg:gap-12 items-start"
          >
            <div class="flex-1 space-y-4 order-1 lg:order-1">
              <div class="flex items-center gap-3 sm:gap-4">
                <span
                  class="bg-primary text-white rounded-full w-8 h-8 sm:w-10 sm:h-10 lg:w-12 lg:h-12 flex items-center justify-center text-sm sm:text-base lg:text-lg font-bold flex-shrink-0"
                >
                  5
                </span>
                <h2
                  class="text-xl sm:text-2xl lg:text-3xl font-bold text-gray-800"
                >
                  <span class="italic">In-Silico</span> Cancer Models
                </h2>
              </div>
              <p
                class="text-sm sm:text-base lg:text-lg text-gray-600 leading-relaxed"
              >
                The resulting models capture the regulatory logic of
                tumor-specific networks and serve as scaffolds for downstream
                data annotation and analysis. These models can be integrated
                with external tools to explore patient-specific behaviors,
                therapeutic responses, and personalized treatment
                strategies—advancing translational applications in precision
                oncology.
              </p>
            </div>
            <div
              class="w-full flex-1 flex justify-center items-center order-2 lg:order-2"
            >
              <img
                src="@/assets/Images/step5.png"
                alt="Step 5: In-Silico Cancer Models"
                class="w-72 h-44 sm:w-96 sm:h-72 lg:w-[28rem] lg:h-[21rem] object-contain"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
