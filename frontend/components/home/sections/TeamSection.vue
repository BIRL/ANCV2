<template>
  <div id="team" class="py-12 sm:py-16 lg:py-20 px-4 sm:px-6 lg:px-8 bg-white">
    <div class="max-w-7xl mx-auto">
      <!-- Section Header -->
      <div class="text-center mb-12 sm:mb-16">
        <h2
          class="text-3xl sm:text-4xl lg:text-5xl font-bold text-gray-900 mb-4"
        >
          Meet the Team
        </h2>
        <p class="text-lg text-gray-600 max-w-2xl mx-auto">
          Our talented and passionate team members who make everything possible
        </p>
      </div>

      <!-- Team Grid -->
      <div
        class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8"
      >
        <div
          v-for="(member, index) in teamMembers"
          :key="index"
          class="bg-white border border-gray-200 p-6 shadow-md rounded-lg text-center hover:shadow-lg transition-shadow duration-300"
        >
          <div class="flex flex-col items-center space-y-4">
            <img
              :src="member.image"
              :alt="`${member.name} profile image`"
              class="w-24 h-24 sm:w-28 sm:h-28 lg:w-32 lg:h-32 rounded-full object-cover shadow-md"
            />
            <div class="space-y-2">
              <h3 class="text-lg sm:text-xl font-semibold text-gray-900">
                {{ member.name }}
              </h3>
              <p class="text-sm sm:text-base text-gray-600">
                {{ member.role }}
              </p>
              <a
                :href="member.socials.linkedin"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center justify-center w-10 h-10 bg-[#0077B5] hover:bg-[#0077B5]/90 text-white rounded-full transition-colors duration-200 mt-3"
                aria-label="LinkedIn Profile"
              >
                <Icon name="mdi:linkedin" class="text-lg" />
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
import { Card, CardContent } from "@/components/ui/card";

const teamMembers = [
  {
    name: "Safee Ullah Chaudhary",
    role: "Group Lead",
    image: "Images/DrSafee.png",
    socials: {
      linkedin: "https://www.linkedin.com/in/safee",
    },
  },
  {
    name: "Muhammad Shoaib",
    role: "Group Lead",
    image: "Images/DrShoaib.png",
    socials: {
      linkedin: "https://www.linkedin.com/in/muhammad-shoaib-8b33657",
    },
  },
  {
    name: "Umer Sultan",
    role: "Software Team Lead",
    image: "Images/umer.png",
    socials: {
      linkedin: "https://www.linkedin.com/in/umer-sultan-a3a815257",
    },
  },
  {
    name: "Zainab Nasir",
    role: "Case Study Team Lead",
    image: "Images/ZainabNasir.jpeg",
    socials: {
      linkedin: "https://www.linkedin.com/in/zainab-nasir-a120a1144",
    },
  },
];
</script>
