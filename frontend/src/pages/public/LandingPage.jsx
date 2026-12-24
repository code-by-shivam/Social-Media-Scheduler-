import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import CallToAction from "@/components/public/CallToAction";
import FAQAccordion from "@/components/public/FAQAccordion";
import PublicLayout from "@/components/public/PublicLayout";
import RevealOnScroll from "@/components/public/RevealOnScroll";
import FeaturesSection from "@/components/public/landing/FeaturesSection";
import HeroSection from "@/components/public/landing/HeroSection";
import HowItWorks from "@/components/public/landing/HowItWorks";
import ProductShowcase from "@/components/public/landing/ProductShowcase";
import SecuritySection from "@/components/public/landing/SecuritySection";
import SupportedPlatforms from "@/components/public/landing/SupportedPlatforms";
import TeamHierarchy from "@/components/public/landing/TeamHierarchy";
import { LANDING_FAQ_ITEMS } from "@/data/faqData";
import { useDocumentMeta } from "@/hooks/useDocumentMeta";

export default function LandingPage() {
  useDocumentMeta({
    title: "SocialPilot — Social Media Scheduler & Campaign Management Platform",
    description:
      "Plan content, collaborate with your team, schedule posts and manage campaigns across multiple social media accounts from one centralized workspace.",
  });

  return (
    <PublicLayout>
      <HeroSection />
      <SupportedPlatforms />
      <FeaturesSection />
      <HowItWorks />
      <ProductShowcase />
      <TeamHierarchy />
      <SecuritySection />

      {/* Landing Page FAQ Section */}
      <section className="border-t border-border bg-card/40 py-16 sm:py-20">
        <div className="mx-auto max-w-4xl px-5 sm:px-6">
          <RevealOnScroll>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                  Frequently Asked Questions
                </h2>
                <p className="mt-2 text-sm text-muted-foreground">
                  Quick answers about SocialPilot workspaces, accounts, and permissions.
                </p>
              </div>
              <Link
                to="/faq"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand transition-colors hover:text-brand-hover"
              >
                <span>View All FAQs</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </RevealOnScroll>

          <RevealOnScroll delay={60}>
            <div className="mt-8">
              <FAQAccordion
                items={LANDING_FAQ_ITEMS}
                defaultOpenId={LANDING_FAQ_ITEMS[0]?.id}
              />
            </div>
          </RevealOnScroll>
        </div>
      </section>

      <CallToAction />
    </PublicLayout>
  );
}
