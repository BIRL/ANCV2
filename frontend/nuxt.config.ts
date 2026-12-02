// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: "2024-04-03",
  devtools: { enabled: true },

  runtimeConfig: {
    public: {
      // Default API host (can be overridden by .env files)
      NUXT_PUBLIC_API_HOST: process.env.NUXT_PUBLIC_API_HOST || 'http://localhost:8000',
      // Feature flag for the flowchart view of Create Network (/createNetworkFlow).
      // Turn on with NUXT_PUBLIC_ENABLE_FLOW_BUILDER=true
      enableFlowBuilder: false,
    },
  },

  // Optimize source maps for production
  sourcemap: {
    server: false,
    client: false,
  },

  app: {
    pageTransition: { name: "page", mode: "out-in" },
    // Ensure assets are served correctly in production
    baseURL: process.env.NODE_ENV === 'production' ? '/' : '/',
  },

  components: [
    "~/components",
    { path: "~/components/home/sections", pathPrefix: false },
  ],

  modules: [
    "@nuxtjs/tailwindcss",
    "shadcn-nuxt",
    "@nuxtjs/color-mode",
    "@nuxt/icon",
    "@nuxtjs/supabase",
    "@vee-validate/nuxt",
    "nuxt-anchorscroll",
  ],

  css: ['~/assets/css/tailwind.css'],

  postcss: {
    plugins: {
      'postcss-nesting': {},
      tailwindcss: {},
      autoprefixer: {},
    },
  },



  nitro: {
    preset: 'node-server',
    externals: {
      inline: [],
    },
  },

  // Build optimizations
  vite: {
    build: {
      chunkSizeWarningLimit: 1000,
      rollupOptions: {
        output: {
          manualChunks: undefined,
          experimentalMinChunkSize: 10000,
        }
      }
    },
    optimizeDeps: {
      include: ['vee-validate', 'yup', 'zod', '@vueuse/core'],
      exclude: ['ws'],
    },
  },

  supabase: {
    redirect: false,
    redirectOptions: {
      login: "/auth/login",
      callback: "/",
      //exclude: ["/", "/about", "/auth/*"],
      //include: ["/admin/(/*)"],
    },
  },
  veeValidate: {
    autoImports: true,
    componentNames: {
      Form: "vee-Form"
    }
  },
  plugins: ["~/plugins/auth.ts"],
  // colorMode: {
  //   preference: "light", // default value of $colorMode.preference
  //   fallback: "light", // fallback value if not system preference found
  //   hid: "nuxt-color-mode-script",
  //   globalName: "__NUXT_COLOR_MODE__",
  //   componentName: "ColorScheme",
  //   classPrefix: "",
  //   classSuffix: "",
  //   storage: "localStorage", // or 'sessionStorage' or 'cookie'
  //   storageKey: "nuxt-color-mode",
  // },
  shadcn: {
    /**
     * Prefix for all the imported component
     */
    prefix: "",
    /**
     * Directory that the component lives in.
     * @default "./components/ui"
     */
    componentDir: "./components/ui",
  },
});