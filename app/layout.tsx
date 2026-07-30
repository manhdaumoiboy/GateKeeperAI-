import type { Metadata } from "next";
import { Geist } from "next/font/google";
import { headers } from "next/headers";
import "./globals.css";

const geist = Geist({
  variable: "--font-geist",
  subsets: ["latin", "latin-ext"],
});

export async function generateMetadata(): Promise<Metadata> {
  const incomingHeaders = await headers();
  const host =
    incomingHeaders.get("x-forwarded-host") ??
    incomingHeaders.get("host") ??
    "localhost:3000";
  const protocol =
    incomingHeaders.get("x-forwarded-proto") ??
    (host.startsWith("localhost") ? "http" : "https");
  const baseUrl = new URL(`${protocol}://${host}`);
  const imageUrl = new URL("/og.png", baseUrl).toString();

  return {
    metadataBase: baseUrl,
    title: "GateKeeper AI — Đăng ký và xác thực khách",
    description:
      "Prototype mobile-first giúp cư dân tạo mã QR cho khách và bảo an xác thực lượt vào an toàn.",
    openGraph: {
      title: "GateKeeper AI",
      description: "Đón khách đúng hẹn. An tâm ngay từ cổng.",
      type: "website",
      images: [{ url: imageUrl, width: 1731, height: 909, alt: "GateKeeper AI" }],
    },
    twitter: {
      card: "summary_large_image",
      title: "GateKeeper AI",
      description: "Đón khách đúng hẹn. An tâm ngay từ cổng.",
      images: [imageUrl],
    },
  };
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <body className={geist.variable}>{children}</body>
    </html>
  );
}
