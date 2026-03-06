/** @type {import('@capacitor/cli').CapacitorConfig} */
module.exports = {
  appId: "com.voicenotes.app",
  appName: "Voice Notes",
  webDir: "dist",
  server: {
    // For live reload during dev with npm run dev:
    // url: "http://192.168.1.7:5173",
    // cleartext: true,
  },
  android: {
    allowMixedContent: true,
  },
};

