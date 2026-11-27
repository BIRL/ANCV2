module.exports = {
  apps: [
    {
      name: "ANC-Client",
      exec_mode: "cluster",
      instances: 5, // Or a number of instances
      script: ".output/server/index.mjs",
      interpreter: "node",
      args: "start",
      env: {
        NODE_ENV: "production",
        PORT: "5000",
        NITRO_PORT: "5000",
        NITRO_HOST: "0.0.0.0",
      },
    },
  ],
};
