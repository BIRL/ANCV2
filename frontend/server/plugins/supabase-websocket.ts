import ws from "ws";

/** Supabase Realtime on Node < 22 needs a WebSocket implementation (SSR / Nitro). */
export default defineNitroPlugin(() => {
  if (typeof globalThis.WebSocket === "undefined") {
    globalThis.WebSocket = ws as unknown as typeof WebSocket;
  }
});
