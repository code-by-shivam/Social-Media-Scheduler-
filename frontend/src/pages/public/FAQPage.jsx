import { useMemo, useState } from "react";
import { Search, X } from "lucide-react";
import FAQAccordion from "@/components/public/FAQAccordion";
import PublicLayout from "@/components/public/PublicLayout";
import RevealOnScroll from "@/components/public/RevealOnScroll";
import { FAQ_CATEGORIES, FAQ_ITEMS } from "@/data/faqData";
import { useDocumentMeta } from "@/hooks/useDocumentMeta";

export default function FAQPage() {
  useDocumentMeta({
    title: "Frequently Asked Questions — SocialPilot",
    description:
      "Answers about SocialPilot organization workspaces, supported social platforms, scheduled publishing, team permissions, analytics, and security.",
  });

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");

  const normalizedQuery = searchQuery.trim().toLowerCase();

  const filteredItems = useMemo(() => {
    return FAQ_ITEMS.filter((item) => {
      const matchesCategory =
        selectedCategory === "All" || item.category === selectedCategory;
      if (!matchesCategory) return false;
      if (!normalizedQuery) return true;
      return (
        item.question.toLowerCase().includes(normalizedQuery) ||
        item.answer.toLowerCase().includes(normalizedQuery)
      );
    });
  }, [selectedCategory, normalizedQuery]);

  const groupedSections = useMemo(() => {
    const categoriesToRender =
      selectedCategory === "All"
        ? FAQ_CATEGORIES.filter((cat) => cat !== "All")
        : [selectedCategory];

    return categoriesToRender
      .map((category) => ({
        category,
        items: filteredItems.filter((item) => item.category === category),
      }))
      .filter((section) => section.items.length > 0);
  }, [filteredItems, selectedCategory]);

  const handleClear = () => {
    setSearchQuery("");
    setSelectedCategory("All");
  };

  return (
    <PublicLayout>
      <section className="py-12 sm:py-16">
        <div className="mx-auto max-w-4xl px-5 sm:px-6">
          <RevealOnScroll>
            <h1 className="font-heading text-4xl font-semibold tracking-tight text-foreground sm:text-5xl">
              Frequently Asked Questions
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              Answers about SocialPilot organization workspaces, supported platforms, scheduled
              publishing, team permissions, and reporting.
            </p>
          </RevealOnScroll>

          {/* Search & Category Controls */}
          <RevealOnScroll delay={40}>
            <div className="mt-8 space-y-4">
              <div className="flex flex-col gap-2.5 sm:flex-row">
                <div className="relative flex-1">
                  <Search
                    aria-hidden="true"
                    className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
                  />
                  <input
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search questions (e.g., approvals, LinkedIn, export)..."
                    aria-label="Search frequently asked questions"
                    className="h-11 w-full rounded-xl border border-input bg-input-bg pl-10 pr-4 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none"
                  />
                </div>
                {(searchQuery || selectedCategory !== "All") && (
                  <button
                    type="button"
                    onClick={handleClear}
                    className="inline-flex h-11 items-center justify-center gap-1.5 rounded-xl border border-border bg-card px-4 text-sm font-medium text-foreground transition-colors hover:bg-secondary"
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                    <span>Clear search</span>
                  </button>
                )}
              </div>

              {/* Category Filter Pills */}
              <div
                role="group"
                aria-label="Filter questions by category"
                className="flex flex-wrap gap-2"
              >
                {FAQ_CATEGORIES.map((category) => {
                  const active = selectedCategory === category;
                  return (
                    <button
                      key={category}
                      type="button"
                      aria-pressed={active}
                      onClick={() => setSelectedCategory(category)}
                      className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                        active
                          ? "bg-primary text-primary-foreground"
                          : "border border-border bg-card text-muted-foreground hover:bg-secondary hover:text-foreground"
                      }`}
                    >
                      {category}
                    </button>
                  );
                })}
              </div>
            </div>
          </RevealOnScroll>

          {/* Results */}
          <div className="mt-10 space-y-10">
            {groupedSections.length > 0 ? (
              groupedSections.map((section) => (
                <section key={section.category} aria-label={section.category}>
                  <h2 className="font-heading text-xl font-semibold text-foreground sm:text-2xl">
                    {section.category}
                  </h2>
                  <div className="mt-4">
                    <FAQAccordion
                      items={section.items}
                      defaultOpenId={
                        selectedCategory === "All" && !normalizedQuery
                          ? "what-is-socialpilot"
                          : null
                      }
                    />
                  </div>
                </section>
              ))
            ) : (
              <div className="rounded-2xl border border-border bg-card p-8 text-center text-card-foreground">
                <p className="font-heading text-lg font-semibold text-foreground">
                  No matching questions found
                </p>
                <p className="mt-2 text-sm text-muted-foreground">
                  Try adjusting your search terms or clearing the category filter.
                </p>
                <button
                  type="button"
                  onClick={handleClear}
                  className="mt-5 inline-flex h-10 items-center justify-center rounded-lg bg-primary px-5 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
                >
                  Clear search
                </button>
              </div>
            )}
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
