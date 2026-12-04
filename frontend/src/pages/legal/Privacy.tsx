export default function Privacy() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6 lg:px-8">
      <h1 className="mb-8 text-3xl font-bold text-text-primary">Privacy Policy</h1>

      <div className="prose prose-slate max-w-none space-y-6 text-text-secondary">
        <p><strong>Last updated:</strong> March 21, 2026</p>

        <h2 className="text-xl font-semibold text-text-primary">1. Information We Collect</h2>
        <p>When you use Detex, we collect the following information:</p>
        <ul className="list-disc pl-6 space-y-1">
          <li><strong>Account information:</strong> Email address, name, and authentication credentials.</li>
          <li><strong>Usage data:</strong> Scan history, word counts, and feature usage statistics.</li>
          <li><strong>Text content:</strong> Text submitted for analysis is processed in real-time and retained according to your plan's data retention policy.</li>
          <li><strong>Payment information:</strong> Processed securely by Stripe. We do not store credit card numbers.</li>
        </ul>

        <h2 className="text-xl font-semibold text-text-primary">2. How We Use Your Information</h2>
        <ul className="list-disc pl-6 space-y-1">
          <li>To provide AI detection, humanization, and content analysis services.</li>
          <li>To manage your account and subscription.</li>
          <li>To improve our AI models and detection accuracy.</li>
          <li>To send transactional emails (verification, password reset, usage alerts).</li>
        </ul>

        <h2 className="text-xl font-semibold text-text-primary">3. Data Retention</h2>
        <p>Your scan data is retained based on your subscription plan:</p>
        <ul className="list-disc pl-6 space-y-1">
          <li>Free plan: 7 days</li>
          <li>Pro plan: 90 days</li>
          <li>Team/Education: 1 year</li>
          <li>Enterprise: Custom</li>
        </ul>

        <h2 className="text-xl font-semibold text-text-primary">4. Data Security</h2>
        <p>We protect your data with TLS 1.3 encryption in transit, AES-256 encryption at rest, and strict access controls. All API keys are stored as SHA-256 hashes.</p>

        <h2 className="text-xl font-semibold text-text-primary">5. Your Rights (GDPR)</h2>
        <p>You have the right to access, export, correct, and delete your personal data. Contact privacy@detex.ai for requests.</p>

        <h2 className="text-xl font-semibold text-text-primary">6. Contact</h2>
        <p>For privacy inquiries: <strong>privacy@detex.ai</strong></p>
      </div>
    </div>
  );
}
