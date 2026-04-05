import type { Metadata } from "next";
import { Geist } from "next/font/google";
import "./globals.css";

const geist = Geist({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Ain Sahayak — আইন সহায়ক",
  description: "AI-powered legal assistant for Bangladesh. Understand your legal rights based on Bangladeshi law.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${geist.className} antialiased bg-gray-50 text-gray-900`}>
        <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
          <div className="max-w-3xl mx-auto px-4 py-4 flex items-center justify-between">
            <div>
              <h1 className="text-lg font-bold text-blue-700 leading-tight">
                Ain Sahayak
              </h1>
              <p className="text-xs text-gray-500">আইন সহায়ক · Legal Assistant for Bangladesh</p>
            </div>
            <span className="text-xs bg-blue-50 text-blue-600 border border-blue-200 px-2 py-1 rounded-full font-medium">
              Beta
            </span>
          </div>
        </header>
        <main className="max-w-3xl mx-auto px-4 py-8">
          {children}
        </main>
        <footer className="border-t border-gray-200 mt-16">
          <div className="max-w-3xl mx-auto px-4 py-6 text-center text-xs text-gray-400">
            Ain Sahayak provides AI-generated legal information only — not legal advice.
            Always consult a qualified lawyer for your specific situation.
          </div>
        </footer>
      </body>
    </html>
  );
}
