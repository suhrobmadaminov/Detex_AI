import apiClient from './client';
import type {
  BillingPeriod,
  Invoice,
  Plan,
  PromoResponse,
  SubscribeResponse,
  Usage,
} from './types';

const BILLING = '/billing';

export async function getPlans(): Promise<Plan[]> {
  const res = await apiClient.get<Plan[]>(`${BILLING}/plans/`);
  return res.data;
}

export async function subscribe(
  planId: string,
  billingPeriod: BillingPeriod,
): Promise<SubscribeResponse> {
  const res = await apiClient.post<SubscribeResponse>(
    `${BILLING}/subscribe/`,
    {
      plan_id: planId,
      billing_period: billingPeriod,
    },
  );
  return res.data;
}

export async function cancelSubscription(): Promise<void> {
  await apiClient.post(`${BILLING}/subscription/cancel/`);
}

export async function upgrade(planId: string): Promise<SubscribeResponse> {
  const res = await apiClient.post<SubscribeResponse>(
    `${BILLING}/subscription/upgrade/`,
    { plan_id: planId },
  );
  return res.data;
}

export async function getInvoices(): Promise<Invoice[]> {
  const res = await apiClient.get<Invoice[]>(`${BILLING}/invoices/`);
  return res.data;
}

export async function applyPromo(code: string): Promise<PromoResponse> {
  const res = await apiClient.post<PromoResponse>(`${BILLING}/promo/apply/`, {
    code,
  });
  return res.data;
}

export async function getUsage(): Promise<Usage> {
  const res = await apiClient.get<Usage>(`${BILLING}/usage/`);
  return res.data;
}
