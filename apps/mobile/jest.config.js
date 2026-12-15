module.exports = {
  preset: "@react-native/jest-preset",
  // pnpm nests packages under node_modules/.pnpm, so the preset's ignore
  // pattern never sees @react-native and leaves its ESM setup untransformed.
  transformIgnorePatterns: [
    "node_modules/(?!(\\.pnpm/[^/]+/node_modules/)?((jest-)?react-native|@react-native|@react-native-community)/)",
  ],
};
