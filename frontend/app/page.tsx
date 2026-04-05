import QueryForm from "@/components/QueryForm";

export default function HomePage() {
  return (
    <div className="space-y-8">
      {/* Hero */}
      <div className="text-center space-y-3 py-4">
        <h2 className="text-2xl font-bold text-gray-900">
          Know your legal rights
        </h2>
        <p className="text-gray-500 max-w-lg mx-auto text-sm leading-relaxed">
          Describe your situation in plain language. Ain Sahayak searches
          Bangladeshi law — the Constitution, Labour Act, Penal Code, and more
          — and explains what applies to you.
        </p>
        <div className="flex flex-wrap justify-center gap-2 pt-1">
          {["Labour disputes", "Cyber harassment", "Arrests & rights", "Civil matters"].map((tag) => (
            <span
              key={tag}
              className="text-xs bg-white border border-gray-200 text-gray-500 px-3 py-1 rounded-full"
            >
              {tag}
            </span>
          ))}
        </div>
      </div>

      {/* Main form */}
      <QueryForm />
    </div>
  );
}
