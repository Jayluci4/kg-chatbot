import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Startt Investor Network",
  description: "AI-powered chatbot for Indian startup investment ecosystem",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.Node;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        {children}
      </body>
    </html>
  );
}
