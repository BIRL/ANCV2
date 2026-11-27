<template>
  <div
    id="integrations"
    class="max-w-full flex flex-col justify-center items-center py-8 sm:py-12 lg:py-16 px-4 sm:px-6 lg:px-10 bg-gray-100"
  >
    <div
      class="max-w-full sm:max-w-[90%] lg:max-w-[80%] flex flex-col justify-center items-center py-4 sm:py-6 lg:py-8 px-4 sm:px-6 lg:px-10"
    >
      <div
        class="w-full flex justify-center items-center mb-6 sm:mb-8 lg:mb-10"
      >
        <h2
          class="text-3xl sm:text-4xl lg:text-5xl font-bold text-gray-900 text-center"
        >
          Integrations
        </h2>
      </div>

      <div
        class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 sm:gap-6 md:gap-8 lg:gap-10 justify-items-center items-center w-full"
      >
        <div
          v-for="(image, index) in integrationImages"
          :key="index"
          class="flex justify-center items-center p-2 sm:p-3 lg:p-4 hover:scale-105 transition-transform duration-200"
        >
          <img
            :src="image.src"
            :alt="image.alt"
            :class="getResponsiveImageClass(image.class)"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
const integrationImages = [
  {
    src: Picture2,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  {
    src: Picture1,
    alt: "Integration image",
    class: "w-60 h-32 object-contain",
  },
  {
    src: Picture3,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  {
    src: Picture5,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  { src: acs, alt: "Integration image", class: "w-48 h-32 object-contain" },
  {
    src: drugbank,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  { src: enrichr, alt: "Integration image", class: "w-48 h-32 object-contain" },
  { src: msigdb, alt: "Integration image", class: "w-48 h-32 object-contain" },
  { src: iimcb, alt: "Integration image", class: "w-48 h-32 object-contain" },
  { src: indra, alt: "Integration image", class: "w-48 h-32 object-contain" },
  { src: fda, alt: "Integration image", class: "w-48 h-32 object-contain" },
  {
    src: pandrugs,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  {
    src: signorLogo,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  {
    src: Picture15,
    alt: "Integration image",
    class: "w-48 h-32 object-contain",
  },
  { src: trrust, alt: "Integration image", class: "w-96 h-32 object-contain" },
  { src: ttd, alt: "Integration image", class: "w-48 h-32 object-contain" },
];

// Function to get responsive image classes
const getResponsiveImageClass = (originalClass: string) => {
  // Use fixed responsive sizes for better consistency and visibility
  return `w-20 h-16 sm:w-24 sm:h-20 md:w-32 md:h-24 lg:w-40 lg:h-28 xl:w-48 xl:h-32 object-contain`;
};

// Import all images
import Picture2 from "~/assets/Images/Picture2.png";
import Picture1 from "~/assets/Images/Picture1.png";
import Picture3 from "~/assets/Images/Picture3.png";
import Picture5 from "~/assets/Images/Picture5.png";
import acs from "~/assets/Images/acs.png";
import drugbank from "~/assets/Images/drugbank.png";
import enrichr from "~/assets/Images/enrichr.png";
import msigdb from "~/assets/Images/msigdb.png";
import iimcb from "~/assets/Images/iimcb.png";
import indra from "~/assets/Images/indra.png";
import fda from "~/assets/Images/fda.png";
import pandrugs from "~/assets/Images/pandrugs.png";
import signorLogo from "~/assets/Images/signor_logo.png";
import Picture15 from "~/assets/Images/Picture15.png";
import trrust from "~/assets/Images/trrust.png";
import ttd from "~/assets/Images/ttd.png";
</script>
