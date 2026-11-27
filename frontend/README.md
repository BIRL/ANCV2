# Nuxt 3 Minimal Starter

Look at the [Nuxt 3 documentation](https://nuxt.com/docs/getting-started/introduction) to learn more.

## Setup

Make sure to install the dependencies:

```bash
# npm
npm install

# pnpm
pnpm install

# yarn
yarn install

# bun
bun install
```

## Development Server

Start the development server on `http://localhost:3000`:

```bash
# npm
npm run dev

# pnpm
pnpm run dev

# yarn
yarn dev

# bun
bun run dev
```

## Production

Build the application for production:

```bash
# npm
npm run build

# pnpm
pnpm run build

# yarn
yarn build

# bun
bun run build
```

Locally preview production build:

```bash
# npm
npm run preview

# pnpm
pnpm run preview

# yarn
yarn preview

# bun
bun run preview
```
Check out the [deployment documentation](https://nuxt.com/docs/getting-started/deployment) for more information.

## TailwindCSS Nesting Issue Fix

If you encounter the "Package subpath './nesting' is not defined by exports" error when starting the Nuxt server, this is related to TailwindCSS nesting features. The issue has been fixed by:

1. Adding PostCSS configuration to `nuxt.config.ts`:
   ```js
   postcss: {
     plugins: {
       'postcss-nesting': {},
       tailwindcss: {},
       autoprefixer: {},
     },
   },
   ```

2. Installing the postcss-nesting package:
   ```bash
   npm install postcss-nesting --save-dev
   ```

## Known Issues

- There's currently an issue with adding shadcn-vue components using `npx shadcn-vue add [component]`. This will be addressed in a future update.

