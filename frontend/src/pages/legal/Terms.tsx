export default function Terms() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6 lg:px-8">
      <h1 className="mb-8 text-3xl font-bold text-text-primary">Terms of Service</h1>

      <div className="prose prose-slate max-w-none space-y-6 text-text-secondary">
        <p><strong>Last updated:</strong> March 21, 2026</p>

        <h2 className="text-xl font-semibold text-text-primary">1. Acceptance of Terms</h2>
        <p>By accessing or using Detex ("the Service"), you agree to be bound by these Terms of Service. If you do not agree, do not use the Service.</p>

        <h2 className="text-xl font-semibold text-text-primary">2. Service Description</h2>
        <p>Detex provides AI content detection, text humanization, multimedia analysis, plagiarism checking, and content optimization services. Detection results are probabilistic estimates and should not be used as sole evidence of authorship.</p>

        <h2 className="text-xl font-semibold text-text-primary">3. User Accounts</h2>
        <ul className="list-disc pl-6 space-y-1">
          <li>You must provide accurate information when creating an account.</li>
          <li>You are responsible for maintaining the security of your account credentials.</li>
          <li>You must not share your account or API keys with unauthorized parties.</li>
        </ul>

        <h2 className="text-xl font-semibold text-text-primary">4. Acceptable Use</h2>
        <p>You agree not to:</p>
        <ul className="list-disc pl-6 space-y-1">
          <li>Use the Service for illegal purposes or to violate others' rights.</li>
          <li>Attempt to reverse-engineer, decompile, or extract our AI models.</li>
          <li>Submit malicious content or attempt to exploit system vulnerabilities.</li>
          <li>Exceed your plan's usage limits through automated means.</li>
          <li>Resell access to the Service without written authorization.</li>
        </ul>

        <h2 className="text-xl font-semibold text-text-primary">5. Subscriptions and Billing</h2>
        <ul className="list-disc pl-6 space-y-1">
          <li>Paid subscriptions are billed monthly or annually in advance.</li>
          <li>Cancellations take effect at the end of the current billing period.</li>
          <li>Refunds are available within 14 days of initial purchase.</li>
        </ul>

        <h2 className="text-xl font-semibold text-text-primary">6. Disclaimer</h2>
        <p>AI detection results are probabilistic. Detex does not guarantee 100% accuracy. Results should be used as one factor in decision-making, not as definitive proof.</p>

        <h2 className="text-xl font-semibold text-text-primary">7. Limitation of Liability</h2>
        <p>Detex shall not be liable for any indirect, incidental, or consequential damages arising from use of the Service.</p>

        <h2 className="text-xl font-semibold text-text-primary">8. Contact</h2>
        <p>For questions about these Terms: <strong>legal@detex.ai</strong></p>
      </div>
    </div>
  );
}
