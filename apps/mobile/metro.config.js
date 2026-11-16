const { getDefaultConfig } = require("expo/metro-config");
const path = require("node:path");

const config = getDefaultConfig(__dirname);
const isWindows = process.platform === "win32";

// Watch the mobile app, shared packages, and root node_modules (pnpm stores
// packages here, and Metro needs to hash them for web bundling). Narrowing is safe
// on Windows/Linux/WSL — watching repo root caused "Failed to start watch mode".
config.watchFolders = [
  __dirname,
  path.resolve(__dirname, "../../packages"),
  path.resolve(__dirname, "../../node_modules"),
];

// Windows: metro-file-map's native watcher can fail to initialize. Disable health-check
// so startup doesn't time out. Allow forcing polling watcher via EXPO_USE_POLLING=1.
if (isWindows || process.env.EXPO_USE_POLLING === "1") {
  config.watcher = {
    ...(config.watcher || {}),
    healthCheck: { enabled: false },
    ...(process.env.EXPO_USE_POLLING === "1" ? { watchman: false, useWatchman: false } : {}),
  };
}

const defaultResolveRequest = config.resolver.resolveRequest;
config.resolver.resolveRequest = (context, moduleName, platform) => {
  if (platform === "web" && moduleName === "react-native-get-random-values") {
    try {
      return {
        type: "sourceFile",
        filePath: require.resolve("react-native-get-random-values/index.web.js", {
          paths: [__dirname],
        }),
      };
    } catch {
      // fall through to default resolution
    }
  }
  if (platform === "web" && moduleName === "@copilotkit/react-native/polyfills") {
    try {
      return {
        type: "sourceFile",
        filePath: require.resolve("@copilotkit/react-native/polyfills", {
          paths: [__dirname],
        }),
      };
    } catch {
      // fall through to default resolution
    }
  }
  if (moduleName === "jose" || moduleName.startsWith("jose/")) {
    return context.resolveRequest(
      { ...context, unstable_conditionNames: ["browser", "require", "import"] },
      moduleName,
      platform,
    );
  }
  return defaultResolveRequest
    ? defaultResolveRequest(context, moduleName, platform)
    : context.resolveRequest(context, moduleName, platform);
};

module.exports = config;
