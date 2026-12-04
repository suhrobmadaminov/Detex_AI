import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { ShieldCheck, Search, CheckCircle, XCircle } from 'lucide-react';
import { PageContainer } from '@/components/layout/PageContainer';
import { Card } from '@/components/common/Card';
import { Input } from '@/components/common/Input';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { verifyCertificate } from '@/api/reports';

import { formatDate } from '@/utils/formatters';

export default function CertificateVerify() {
  const [hash, setHash] = useState('');

  const verifyMutation = useMutation({
    mutationFn: (certHash: string) => verifyCertificate(certHash),
  });

  const handleVerify = () => {
    if (hash.trim()) {
      verifyMutation.mutate(hash.trim());
    }
  };

  const certificate = verifyMutation.data;
  const notFound = verifyMutation.error;

  return (
    <PageContainer>
      <div className="mx-auto max-w-2xl">
        {/* Header */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary-100">
            <ShieldCheck size={28} className="text-primary-600" />
          </div>
          <h1 className="text-2xl font-bold text-text-primary">Verify Certificate</h1>
          <p className="mt-2 text-sm text-text-muted">
            Enter a certificate hash to verify the authenticity of a "Prove It's Mine" certificate.
          </p>
        </div>

        {/* Search */}
        <Card className="mb-6">
          <div className="flex gap-3">
            <div className="flex-1">
              <Input
                value={hash}
                onChange={(e) => setHash(e.target.value)}
                placeholder="Enter certificate hash (e.g., abc123def456...)"
                onKeyDown={(e) => e.key === 'Enter' && handleVerify()}
              />
            </div>
            <Button
              onClick={handleVerify}
              isLoading={verifyMutation.isPending}
              leftIcon={<Search size={14} />}
              disabled={!hash.trim()}
            >
              Verify
            </Button>
          </div>
        </Card>

        {/* Result */}
        {certificate && (
          <Card>
            <div className="flex flex-col items-center text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-human-light">
                <CheckCircle size={24} className="text-human" />
              </div>
              <h2 className="mb-1 text-lg font-semibold text-text-primary">Certificate Verified</h2>
              <p className="mb-6 text-sm text-text-muted">
                This certificate is authentic and was issued by Detex.
              </p>

              <div className="w-full space-y-3 rounded-lg bg-background p-4 text-left">
                <div className="flex justify-between text-sm">
                  <span className="text-text-muted">Holder</span>
                  <span className="font-medium text-text-primary">{certificate.holder_name}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-text-muted">Classification</span>
                  <Badge variant={certificate.classification === 'human' ? 'human' : 'ai'}>
                    {certificate.classification}
                  </Badge>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-text-muted">AI Score</span>
                  <span className="font-medium text-text-primary">{certificate.ai_percentage.toFixed(1)}%</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-text-muted">Human Score</span>
                  <span className="font-medium text-text-primary">{certificate.human_percentage.toFixed(1)}%</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-text-muted">Issued</span>
                  <span className="font-medium text-text-primary">{formatDate(certificate.issued_at)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-text-muted">Hash</span>
                  <span className="font-mono text-xs text-text-secondary">{certificate.hash}</span>
                </div>
              </div>
            </div>
          </Card>
        )}

        {notFound && (
          <Card>
            <div className="flex flex-col items-center py-4 text-center">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-ai-light">
                <XCircle size={24} className="text-ai" />
              </div>
              <h2 className="mb-1 text-lg font-semibold text-text-primary">Certificate Not Found</h2>
              <p className="text-sm text-text-muted">
                No certificate was found with the provided hash. Please check the hash and try again.
              </p>
            </div>
          </Card>
        )}
      </div>
    </PageContainer>
  );
}
