import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  turbopack: { root: process.cwd() },
  output: 'standalone',
  reactStrictMode: true,
};

export default nextConfig;
