import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base: "./" keeps asset paths relative so it deploys cleanly to any subpath.
export default defineConfig({
  plugins: [react()],
  base: "./",
});
