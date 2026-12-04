import { useNavigate } from 'react-router-dom';
import { Crown } from 'lucide-react';
import { Modal } from '@/components/common/Modal';
import { Button } from '@/components/common/Button';
import { useBillingStore } from '@/store/useBillingStore';
import { ROUTES } from '@/utils/constants';

interface UpgradePromptProps {
  feature?: string;
}

export function UpgradePrompt({ feature }: UpgradePromptProps) {
  const navigate = useNavigate();
  const isUpgrading = useBillingStore((s) => s.isUpgrading);
  const setIsUpgrading = useBillingStore((s) => s.setIsUpgrading);

  const close = () => setIsUpgrading(false);

  return (
    <Modal isOpen={isUpgrading} onClose={close} size="sm">
      <div className="flex flex-col items-center text-center">
        <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-primary-100">
          <Crown size={24} className="text-primary-600" />
        </div>

        <h3 className="mb-2 text-lg font-semibold text-text-primary">Upgrade Your Plan</h3>

        <p className="mb-6 text-sm text-text-muted">
          {feature
            ? `Access to ${feature} requires a higher plan. Upgrade now to unlock this feature and more.`
            : 'You have reached your usage limit. Upgrade your plan to continue using Detex.'}
        </p>

        <div className="flex w-full gap-3">
          <Button variant="outline" fullWidth onClick={close}>
            Maybe Later
          </Button>
          <Button
            fullWidth
            leftIcon={<Crown size={14} />}
            onClick={() => {
              close();
              navigate(ROUTES.PRICING);
            }}
          >
            View Plans
          </Button>
        </div>
      </div>
    </Modal>
  );
}
