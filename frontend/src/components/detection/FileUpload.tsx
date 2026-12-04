import { FileDropZone } from '@/components/common/FileDropZone';
import { cn } from '@/utils/helpers';

interface FileUploadProps {
  onFileSelect: (file: File) => void;
  className?: string;
}

export function FileUpload({ onFileSelect, className }: FileUploadProps) {
  return (
    <FileDropZone
      onFileSelect={onFileSelect}
      accept=".pdf,.docx,.doc,.txt"
      maxSizeMB={50}
      label="Drop your document here, or browse"
      sublabel="Supported: PDF, DOCX, TXT (max 50MB)"
      className={cn('min-h-[200px]', className)}
    />
  );
}
