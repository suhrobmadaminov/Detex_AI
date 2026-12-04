import { FileText, Upload, Globe } from 'lucide-react';
import { Tabs } from '@/components/common/Tabs';

interface DetectionTabsProps {
  activeTab: string;
  onChange: (tab: string) => void;
  className?: string;
}

const tabs = [
  { key: 'text', label: 'Text', icon: <FileText size={16} /> },
  { key: 'file', label: 'File', icon: <Upload size={16} /> },
  { key: 'url', label: 'URL', icon: <Globe size={16} /> },
];

export function DetectionTabs({ activeTab, onChange, className }: DetectionTabsProps) {
  return (
    <Tabs
      tabs={tabs}
      activeTab={activeTab}
      onChange={onChange}
      className={className}
    />
  );
}
