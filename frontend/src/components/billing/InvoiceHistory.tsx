import { Download } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { formatDate } from '@/utils/formatters';
import type { Invoice } from '@/api/types';
import { cn } from '@/utils/helpers';

interface InvoiceHistoryProps {
  invoices: Invoice[];
  className?: string;
}

export function InvoiceHistory({ invoices, className }: InvoiceHistoryProps) {
  if (invoices.length === 0) {
    return (
      <Card className={cn(className)}>
        <p className="py-8 text-center text-sm text-text-muted">No invoices yet</p>
      </Card>
    );
  }

  return (
    <Card padding="none" className={cn(className)}>
      <div className="border-b border-border px-6 py-3">
        <h3 className="text-sm font-semibold text-text-primary">Invoice History</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border text-left text-xs text-text-muted">
              <th className="px-6 py-3 font-medium">Date</th>
              <th className="px-6 py-3 font-medium">Amount</th>
              <th className="px-6 py-3 font-medium">Period</th>
              <th className="px-6 py-3 font-medium">Status</th>
              <th className="px-6 py-3 font-medium"></th>
            </tr>
          </thead>
          <tbody>
            {invoices.map((invoice) => (
              <tr key={invoice.id} className="border-b border-border last:border-0">
                <td className="px-6 py-3 text-sm text-text-primary">
                  {formatDate(invoice.created_at)}
                </td>
                <td className="px-6 py-3 text-sm font-medium text-text-primary">
                  ${(invoice.amount / 100).toFixed(2)} {invoice.currency.toUpperCase()}
                </td>
                <td className="px-6 py-3 text-sm text-text-secondary capitalize">
                  {invoice.billing_period}
                </td>
                <td className="px-6 py-3">
                  <Badge variant={invoice.status === 'paid' ? 'success' : invoice.status === 'pending' ? 'warning' : 'error'}>
                    {invoice.status}
                  </Badge>
                </td>
                <td className="px-6 py-3">
                  {invoice.pdf_url && (
                    <a href={invoice.pdf_url} target="_blank" rel="noopener noreferrer">
                      <Button variant="ghost" size="sm" leftIcon={<Download size={14} />}>
                        PDF
                      </Button>
                    </a>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
