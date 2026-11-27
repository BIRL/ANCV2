/**
 * Statcounter analytics (autonetcan.lums.edu.pk)
 * @see https://statcounter.com/
 */
export default defineNuxtPlugin(() => {
  if (import.meta.dev) return;

  useHead({
    script: [
      {
        key: "statcounter-config",
        type: "text/javascript",
        innerHTML:
          'var sc_project=13271126; var sc_invisible=1; var sc_security="8317108f";',
      },
      {
        key: "statcounter-counter",
        type: "text/javascript",
        src: "https://www.statcounter.com/counter/counter.js",
        async: true,
      },
    ],
    noscript: [
      {
        key: "statcounter-noscript",
        innerHTML:
          '<div class="statcounter"><a title="Web Analytics Made Easy - Statcounter" href="https://statcounter.com/" target="_blank"><img class="statcounter" src="https://c.statcounter.com/13271126/0/8317108f/1/" alt="Web Analytics Made Easy - Statcounter" referrerpolicy="no-referrer-when-downgrade"></a></div>',
      },
    ],
  });
});
