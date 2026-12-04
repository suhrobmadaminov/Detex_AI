import { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { Key, Plus, Trash2, Copy, AlertCircle, CheckCircle } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { cn } from '@/utils/helpers';

interface APIKey {
  id: string;
  name: string;
  prefix: string;
  created_at: string;
  last_used_at: string | null;
  is_active: boolean;
  usage: {
    requests_today: number;
    requests_this_month: number;
    total_requests: number;
  };
}

export default function APIKeys() {
  const [keys, setKeys] = useState<APIKey[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [newlyCreatedKey, setNewlyCreatedKey] = useState<string | null>(null);
  const [keyCopied, setKeyCopied] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);

  useEffect(() => {
    fetchKeys();
  }, []);

  const fetchKeys = async () => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/api-keys/', {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
        },
      });
      if (response.ok) {
        const data = await response.json();
        setKeys(data.results || data);
      }
    } catch {
      toast.error('Failed to load API keys.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!newKeyName.trim()) return;
    setIsCreating(true);

    try {
      const response = await fetch('/api/v1/api-keys/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
        },
        body: JSON.stringify({ name: newKeyName }),
      });

      if (response.ok) {
        const data = await response.json();
        setNewlyCreatedKey(data.key);
        setNewKeyName('');
        fetchKeys();
      }
    } catch {
      toast.error('Failed to create API key.');
    } finally {
      setIsCreating(false);
    }
  };

  const handleRevoke = async (id: string) => {
    setRevokingId(id);
    try {
      const response = await fetch(`/api/v1/api-keys/${id}/`, {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
        },
      });

      if (response.ok) {
        setKeys(keys.filter((k) => k.id !== id));
      }
    } catch {
      toast.error('Failed to revoke API key.');
    } finally {
      setRevokingId(null);
    }
  };

  const handleCopyNewKey = () => {
    if (newlyCreatedKey) {
      navigator.clipboard.writeText(newlyCreatedKey);
      setKeyCopied(true);
      setTimeout(() => setKeyCopied(false), 2000);
    }
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">API Keys</h1>
          <p className="mt-1 text-sm text-text-muted">
            Manage your API keys for programmatic access to Detex.
          </p>
        </div>
        <Button leftIcon={<Plus size={16} />} onClick={() => setShowCreateModal(true)}>
          Create New Key
        </Button>
      </div>

      {/* Newly Created Key Banner */}
      {newlyCreatedKey && (
        <div className="mb-6 rounded-xl border border-green-300 bg-green-50 p-5 dark:border-green-800 dark:bg-green-900/20">
          <div className="flex items-start gap-3">
            <AlertCircle size={20} className="mt-0.5 shrink-0 text-green-600" />
            <div className="flex-1">
              <h3 className="text-sm font-semibold text-green-800 dark:text-green-300">
                API Key Created Successfully
              </h3>
              <p className="mt-1 text-xs text-green-700 dark:text-green-400">
                Copy this key now. You will not be able to see it again.
              </p>
              <div className="mt-3 flex items-center gap-2">
                <code className="flex-1 rounded-lg border border-green-200 bg-white px-3 py-2 font-mono text-sm text-text-primary dark:border-green-700 dark:bg-green-900/30">
                  {newlyCreatedKey}
                </code>
                <Button
                  size="sm"
                  variant={keyCopied ? 'outline' : 'secondary'}
                  leftIcon={keyCopied ? <CheckCircle size={14} /> : <Copy size={14} />}
                  onClick={handleCopyNewKey}
                >
                  {keyCopied ? 'Copied' : 'Copy'}
                </Button>
              </div>
              <button
                onClick={() => setNewlyCreatedKey(null)}
                className="mt-3 text-xs text-green-600 hover:underline dark:text-green-400"
              >
                Dismiss
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && !newlyCreatedKey && (
        <div className="mb-6 rounded-xl border border-border bg-surface p-6">
          <h3 className="mb-4 text-sm font-semibold text-text-primary">Create New API Key</h3>
          <div className="flex gap-3">
            <input
              type="text"
              value={newKeyName}
              onChange={(e) => setNewKeyName(e.target.value)}
              placeholder="Key name (e.g., Production, Testing)"
              className="flex-1 rounded-lg border border-border bg-background px-4 py-2.5 text-sm placeholder:text-text-muted focus:border-primary-500 focus:outline-none"
              autoFocus
            />
            <Button isLoading={isCreating} onClick={handleCreate} disabled={!newKeyName.trim()}>
              Create
            </Button>
            <Button variant="ghost" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
          </div>
        </div>
      )}

      {/* Keys List */}
      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <div className="mx-auto mb-3 h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent" />
            <p className="text-sm text-text-muted">Loading API keys...</p>
          </div>
        </div>
      ) : keys.length === 0 ? (
        <div className="rounded-xl border border-border bg-surface py-16 text-center">
          <Key size={48} className="mx-auto mb-4 text-text-muted" />
          <h3 className="text-lg font-semibold text-text-primary">No API Keys</h3>
          <p className="mt-2 text-sm text-text-muted">
            Create your first API key to start using the Detex API.
          </p>
          <Button className="mt-4" leftIcon={<Plus size={16} />} onClick={() => setShowCreateModal(true)}>
            Create API Key
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {keys.map((key) => (
            <div
              key={key.id}
              className={cn(
                'rounded-xl border bg-surface p-5 transition-colors',
                key.is_active ? 'border-border' : 'border-red-200 bg-red-50/50 dark:border-red-800 dark:bg-red-900/10',
              )}
            >
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <Key size={16} className="text-text-muted" />
                    <h3 className="text-sm font-semibold text-text-primary">{key.name}</h3>
                    {!key.is_active && (
                      <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700 dark:bg-red-900/30 dark:text-red-400">
                        Revoked
                      </span>
                    )}
                  </div>
                  <p className="mt-1 font-mono text-xs text-text-muted">
                    {key.prefix}...
                  </p>
                  <div className="mt-2 flex gap-4 text-xs text-text-muted">
                    <span>Created: {formatDate(key.created_at)}</span>
                    {key.last_used_at && <span>Last used: {formatDate(key.last_used_at)}</span>}
                  </div>
                </div>

                {key.is_active && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-red-500 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-900/20"
                    leftIcon={<Trash2 size={14} />}
                    isLoading={revokingId === key.id}
                    onClick={() => handleRevoke(key.id)}
                  >
                    Revoke
                  </Button>
                )}
              </div>

              {/* Usage Stats */}
              {key.is_active && key.usage && (
                <div className="mt-4 grid grid-cols-3 gap-3 border-t border-border pt-4">
                  <div>
                    <p className="text-xs text-text-muted">Today</p>
                    <p className="text-lg font-semibold text-text-primary">{key.usage.requests_today}</p>
                  </div>
                  <div>
                    <p className="text-xs text-text-muted">This Month</p>
                    <p className="text-lg font-semibold text-text-primary">{key.usage.requests_this_month}</p>
                  </div>
                  <div>
                    <p className="text-xs text-text-muted">Total</p>
                    <p className="text-lg font-semibold text-text-primary">{key.usage.total_requests}</p>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
