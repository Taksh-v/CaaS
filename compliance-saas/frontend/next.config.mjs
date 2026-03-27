/** @type {import('next').NextConfig} */
const nextConfig = {
  // Production-grade config for India Data Localization (AWS)
  output: 'standalone',
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:8000/api/:path*', // Proxy to Backend
      },
    ];
  },
};

export default nextConfig;
