import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Research Control Room",
  description: "Evidence-first market research workflow dashboard.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
