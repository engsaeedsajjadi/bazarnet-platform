import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "بازارنت | مدیریت هوشمند میدان‌های بار", description: "سامانه یکپارچه مدیریت عملیات، معاملات و خدمات میدان‌های بار" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="fa" dir="rtl"><body>{children}</body></html>; }
