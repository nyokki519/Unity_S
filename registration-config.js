/* Public entry names only. Existing three answers work; metadata is optional. */
window.UnityRegistrationConfig = {
  enabled: true,
  catalogUrl: "https://unity-analytics.vercel.app/api/public/registration-catalog",
  catalogTimeoutMs: 22000,
  feedUrl: "https://unity-analytics.vercel.app/api/public/registration-events",
  monthlyFeedUrl: "https://unity-analytics.vercel.app/api/public/events",
  timeoutMs: 8000,
  // Safe offline default; trusted remote config enables the actual optional entry.
  qrClaimEnabled: false,
  qrInfoUrl: "https://unity-qr-free-79cc330c2434.kukki519.workers.dev/api/v2/form/config",
  entries: {
    eventName: "entry.1834327533",
    date: "entry.2119680669",
    name: "entry.1786168698",
    experience: "entry.232206764",
    eventId: "entry.603909823",
    mode: "entry.1146545082",
    qrClaim: null,
  },
};
