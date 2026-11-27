<template>
  <div
    id="contact"
    class="py-12 sm:py-16 lg:py-20 px-4 sm:px-6 lg:px-8 bg-gray-100"
  >
    <div class="max-w-7xl mx-auto">
      <!-- Section Header -->
      <div class="text-center mb-12 sm:mb-16">
        <h2
          class="text-3xl sm:text-4xl lg:text-5xl font-bold text-gray-900 mb-4"
        >
          Contact Us
        </h2>
        <p class="text-lg text-gray-600 max-w-2xl mx-auto">
          Get in touch with our team for questions, support, or collaboration
          opportunities
        </p>
      </div>

      <!-- Contact Content -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-8 sm:gap-12">
        <!-- Contact Information -->
        <div class="space-y-8">
          <!-- Lab Information -->
          <div
            class="bg-white border border-gray-200 rounded-lg p-6 sm:p-8 shadow-md"
          >
            <div class="mb-6">
              <img
                src="assets/Images/lums.jpg"
                alt="BIRL Logo"
                class="h-20 w-24 sm:h-24 sm:w-28 mb-4"
              />
              <h3 class="text-xl sm:text-2xl font-semibold text-gray-900 mb-4">
                Research Laboratory
              </h3>
              <div
                class="text-sm sm:text-base text-gray-600 leading-relaxed space-y-2"
              >
                <p>
                  <a
                    href="https://birl.lums.edu.pk"
                    target="_blank"
                    class="font-semibold text-blue-600 hover:text-blue-800 transition-colors"
                  >
                    Biomedical Informatics and Engineering Research Laboratory
                    (BIRL)
                  </a>
                </p>
                <p>
                  Department of Life Sciences, School of Science and Engineering
                </p>
                <p>
                  <a
                    href="https://lums.edu.pk"
                    target="_blank"
                    class="font-semibold text-blue-600 hover:text-blue-800 transition-colors"
                  >
                    Lahore University of Management Sciences (LUMS)
                  </a>
                </p>
                <p>Lahore, Pakistan</p>
              </div>
            </div>

            <!-- Contact Details -->
            <div class="space-y-4">
              <div class="flex items-center gap-3">
                <div class="flex-shrink-0">
                  <Icon name="mdi:email" class="text-xl text-gray-500" />
                </div>
                <a
                  href="mailto:safee.ullah.chaudhary@gmail.com"
                  class="text-sm sm:text-base text-blue-600 hover:text-blue-800 hover:underline transition-colors"
                >
                  safee.ullah.chaudhary@gmail.com
                </a>
              </div>
              <div class="flex items-center gap-3">
                <div class="flex-shrink-0">
                  <Icon name="mdi:phone" class="text-xl text-gray-500" />
                </div>
                <span class="text-sm sm:text-base text-gray-700"
                  >+92 (42) 3560 8352</span
                >
              </div>
            </div>
            <div class="pt-4 h-64 sm:h-80">
              <iframe
                src="https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d3403.247721463851!2d74.41170147558734!3d31.470942349803913!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3919076225fcb8cb%3A0x1addf4b23962247!2sDepartment%20of%20Physics%2C%20LUMS!5e0!3m2!1sen!2s!4v1709881343441!5m2!1sen!2s"
                width="100%"
                height="100%"
                style="border: 0"
                :allowfullscreen="true"
                loading="lazy"
                referrerpolicy="no-referrer-when-downgrade"
                title="LUMS Location Map"
              ></iframe>
            </div>
          </div>

          <!-- Map -->
          <div
            class="bg-white border border-gray-200 rounded-lg overflow-hidden shadow-md"
          ></div>
        </div>

        <!-- Contact Form -->
        <div
          class="bg-white border border-gray-200 rounded-lg p-6 sm:p-8 shadow-md h-fit"
        >
          <div class="mb-6">
            <h3 class="text-xl sm:text-2xl font-semibold text-gray-900 mb-2">
              Send us a Message
            </h3>
            <p class="text-sm sm:text-base text-gray-600">
              Fill out the form below and we'll get back to you as soon as
              possible
            </p>
          </div>

          <form @submit="onSubmit" class="space-y-4 sm:space-y-6">
            <div class="space-y-2">
              <Label
                for="name"
                class="text-sm sm:text-base font-medium text-gray-700"
                >Your Name</Label
              >
              <Field name="name" v-slot="{ field, errorMessage }">
                <Input
                  v-bind="field"
                  placeholder="Enter your full name"
                  class="w-full"
                  :class="{ 'border-red-500': errorMessage }"
                />
                <span v-if="errorMessage" class="text-sm text-red-500">{{
                  errorMessage
                }}</span>
              </Field>
            </div>

            <div class="space-y-2">
              <Label
                for="email"
                class="text-sm sm:text-base font-medium text-gray-700"
                >Your Email</Label
              >
              <Field name="email" v-slot="{ field, errorMessage }">
                <Input
                  v-bind="field"
                  type="email"
                  placeholder="Enter your email address"
                  class="w-full"
                  :class="{ 'border-red-500': errorMessage }"
                />
                <span v-if="errorMessage" class="text-sm text-red-500">{{
                  errorMessage
                }}</span>
              </Field>
            </div>

            <div class="space-y-2">
              <Label
                for="subject"
                class="text-sm sm:text-base font-medium text-gray-700"
                >Subject</Label
              >
              <Field name="subject" v-slot="{ field, errorMessage }">
                <Input
                  v-bind="field"
                  placeholder="Enter message subject"
                  class="w-full"
                  :class="{ 'border-red-500': errorMessage }"
                />
                <span v-if="errorMessage" class="text-sm text-red-500">{{
                  errorMessage
                }}</span>
              </Field>
            </div>

            <div class="space-y-2">
              <Label
                for="message"
                class="text-sm sm:text-base font-medium text-gray-700"
                >Message</Label
              >
              <Field name="message" v-slot="{ field, errorMessage }">
                <Textarea
                  v-bind="field"
                  placeholder="Enter your message here..."
                  class="h-32 sm:h-40 w-full resize-none"
                  :class="{ 'border-red-500': errorMessage }"
                />
                <span v-if="errorMessage" class="text-sm text-red-500">{{
                  errorMessage
                }}</span>
              </Field>
            </div>

            <Button
              type="submit"
              class="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 transition-colors duration-200"
              :disabled="isSubmitting"
            >
              {{ isSubmitting ? "Sending..." : "Send Message" }}
            </Button>
          </form>
        </div>
      </div>
    </div>
    <Toaster />
  </div>
</template>

<script lang="ts" setup>
import { ref } from "vue";
import { toTypedSchema } from "@vee-validate/yup";
import { useForm, Field } from "vee-validate";
import Button from "@/components/ui/button/Button.vue";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardContent,
  CardHeader,
  CardDescription,
  CardTitle,
} from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { contactFormSchema } from "@/schemas/contactForm";
import { toast } from "@/components/ui/toast/use-toast";
import Toaster from "@/components/ui/toast/Toaster.vue";
import { h } from "vue";

const config = useRuntimeConfig();

interface ContactForm {
  name: string;
  email: string;
  subject: string;
  message: string;
}

const schema = toTypedSchema(contactFormSchema);
const isSubmitting = ref(false);

const form = useForm<ContactForm>({
  validationSchema: schema,
  initialValues: {
    name: "",
    email: "",
    subject: "",
    message: "",
  },
});

const onSubmit = form.handleSubmit(async (values) => {
  try {
    isSubmitting.value = true;

    const response = await fetch(
      `${config.public.NUXT_PUBLIC_API_HOST}/emails/contact`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          accept: "application/json",
        },
        body: JSON.stringify(values),
      }
    );

    if (!response.ok) {
      throw new Error(`Request failed with status: ${response.status}`);
    }

    toast({
      title: "✅ Message Sent Successfully!",
      description: `Thank you for reaching out. We'll respond to your message at ${values.email} soon.`,
      variant: "default",
      duration: 5000,
    });

    form.resetForm();
  } catch (error) {
    console.error("Submission error:", error);
    toast({
      title: "❌ Error Sending Message",
      description:
        error instanceof Error
          ? error.message
          : "Failed to send message. Please try again.",
      variant: "destructive",
      duration: 5000,
    });
  } finally {
    isSubmitting.value = false;
  }
});
</script>
