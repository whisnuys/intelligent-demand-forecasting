import type { NextConfig } from "next";

const config: NextConfig = {
  poweredByHeader: false,
  async rewrites() {
    return [
      { source: "/api/model", destination: "http://127.0.0.1:8000/model" },
      { source: "/api/forecast", destination: "http://127.0.0.1:8000/forecast" },
    ];
  },
};

export default config;
