import { useState } from 'react';
import { CreditCard, Lock } from 'lucide-react';
import { Input } from '@/components/common/Input';
import { Button } from '@/components/common/Button';
import { Card } from '@/components/common/Card';
import { cn } from '@/utils/helpers';

interface PaymentFormProps {
  amount: number;
  currency?: string;
  onSubmit: (paymentData: { token: string }) => void;
  isLoading?: boolean;
  className?: string;
}

export function PaymentForm({
  amount,
  currency = 'USD',
  onSubmit,
  isLoading = false,
  className,
}: PaymentFormProps) {
  const [cardNumber, setCardNumber] = useState('');
  const [expiry, setExpiry] = useState('');
  const [cvc, setCvc] = useState('');
  const [name, setName] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    // In production, this would use Stripe Elements to tokenize
    onSubmit({ token: 'stripe_payment_token' });
  };

  const formatCardNumber = (value: string) => {
    const digits = value.replace(/\D/g, '').slice(0, 16);
    return digits.replace(/(\d{4})(?=\d)/g, '$1 ');
  };

  const formatExpiry = (value: string) => {
    const digits = value.replace(/\D/g, '').slice(0, 4);
    if (digits.length > 2) {
      return `${digits.slice(0, 2)}/${digits.slice(2)}`;
    }
    return digits;
  };

  return (
    <Card className={cn(className)}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="mb-4 flex items-center gap-2">
          <CreditCard size={20} className="text-text-muted" />
          <h3 className="text-sm font-semibold text-text-primary">Payment Details</h3>
        </div>

        <Input
          label="Cardholder Name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="John Doe"
          required
        />

        <Input
          label="Card Number"
          value={cardNumber}
          onChange={(e) => setCardNumber(formatCardNumber(e.target.value))}
          placeholder="4242 4242 4242 4242"
          maxLength={19}
          required
        />

        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Expiry Date"
            value={expiry}
            onChange={(e) => setExpiry(formatExpiry(e.target.value))}
            placeholder="MM/YY"
            maxLength={5}
            required
          />
          <Input
            label="CVC"
            value={cvc}
            onChange={(e) => setCvc(e.target.value.replace(/\D/g, '').slice(0, 4))}
            placeholder="123"
            maxLength={4}
            type="password"
            required
          />
        </div>

        <Button type="submit" fullWidth isLoading={isLoading} leftIcon={<Lock size={14} />}>
          Pay ${amount.toFixed(2)} {currency}
        </Button>

        <p className="text-center text-xs text-text-muted">
          Payments are processed securely via Stripe. We never store your card details.
        </p>
      </form>
    </Card>
  );
}
