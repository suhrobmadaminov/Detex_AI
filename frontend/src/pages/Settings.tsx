import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { User, Lock } from 'lucide-react';
import toast from 'react-hot-toast';
import { Button } from '@/components/common/Button';
import { Input } from '@/components/common/Input';

export default function Settings() {
  const { t } = useTranslation();

  // Profile state
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [language, setLanguage] = useState('en');
  const [isSavingProfile, setIsSavingProfile] = useState(false);

  // Password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isChangingPassword, setIsChangingPassword] = useState(false);

  // Delete account state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);

  const handleSaveProfile = async () => {
    setIsSavingProfile(true);
    try {
      const response = await fetch('/api/v1/auth/profile/', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
        },
        body: JSON.stringify({ full_name: fullName, username, language }),
      });

      if (response.ok) {
        toast.success('Profile updated successfully');
      } else {
        const data = await response.json();
        toast.error(data?.error?.message || 'Failed to update profile');
      }
    } catch {
      toast.error('Network error. Please try again.');
    } finally {
      setIsSavingProfile(false);
    }
  };

  const handleChangePassword = async () => {
    if (newPassword !== confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }
    if (newPassword.length < 8) {
      toast.error('New password must be at least 8 characters');
      return;
    }

    setIsChangingPassword(true);
    try {
      const response = await fetch('/api/v1/auth/password/change/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
        },
        body: JSON.stringify({ old_password: currentPassword, new_password: newPassword }),
      });

      if (response.ok) {
        toast.success('Password changed successfully');
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
      } else {
        const data = await response.json();
        toast.error(data?.error?.message || 'Failed to change password');
      }
    } catch {
      toast.error('Network error. Please try again.');
    } finally {
      setIsChangingPassword(false);
    }
  };

  const handleDeleteAccount = async () => {
    setIsDeleting(true);
    try {
      const response = await fetch('/api/v1/auth/account/', {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
        },
      });

      if (response.ok) {
        localStorage.removeItem('detex_access_token');
        localStorage.removeItem('detex_refresh_token');
        toast.success('Account deleted');
        window.location.href = '/';
      } else {
        const data = await response.json();
        toast.error(data?.error?.message || 'Failed to delete account');
      }
    } catch {
      toast.error('Network error. Please try again.');
    } finally {
      setIsDeleting(false);
      setShowDeleteModal(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 lg:px-8">
      <h1 className="mb-8 text-2xl font-bold text-text-primary">{t('nav.settings')}</h1>

      {/* Profile Section */}
      <section className="mb-8 rounded-xl border border-border bg-surface p-6">
        <div className="mb-4 flex items-center gap-2">
          <User size={20} className="text-primary-600" />
          <h2 className="text-lg font-semibold text-text-primary">Profile</h2>
        </div>

        <div className="space-y-4">
          <Input
            label="Full Name"
            placeholder="Your full name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
          <Input label="Email" type="email" placeholder="you@example.com" disabled />
          <Input
            label="Username"
            placeholder="@username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />

          <div>
            <label className="block text-sm font-medium text-text-primary">Language</label>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-border bg-surface px-3.5 py-2.5 text-sm"
            >
              <option value="en">English</option>
              <option value="ru">Русский</option>
              <option value="uz">O&apos;zbekcha</option>
            </select>
          </div>

          <Button onClick={handleSaveProfile} isLoading={isSavingProfile}>
            {t('common.save')}
          </Button>
        </div>
      </section>

      {/* Password Section */}
      <section className="mb-8 rounded-xl border border-border bg-surface p-6">
        <div className="mb-4 flex items-center gap-2">
          <Lock size={20} className="text-primary-600" />
          <h2 className="text-lg font-semibold text-text-primary">Password</h2>
        </div>

        <div className="space-y-4">
          <Input
            label="Current Password"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
          <Input
            label="New Password"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
          <Input
            label="Confirm New Password"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
          />
          <Button onClick={handleChangePassword} isLoading={isChangingPassword}>
            Change Password
          </Button>
        </div>
      </section>

      {/* Danger Zone */}
      <section className="rounded-xl border border-red-200 bg-red-50 p-6 dark:border-red-900 dark:bg-red-950">
        <h2 className="text-lg font-semibold text-red-700 dark:text-red-400">Danger Zone</h2>
        <p className="mt-1 text-sm text-red-600 dark:text-red-400">
          Once you delete your account, there is no going back.
        </p>
        <Button
          variant="danger"
          size="sm"
          className="mt-4"
          onClick={() => setShowDeleteModal(true)}
        >
          Delete Account
        </Button>
      </section>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="mx-4 w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-xl">
            <h3 className="text-lg font-semibold text-text-primary">Delete Account</h3>
            <p className="mt-2 text-sm text-text-muted">
              Are you sure you want to delete your account? This action cannot be undone and all your data will be permanently removed.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <Button variant="outline" onClick={() => setShowDeleteModal(false)}>
                Cancel
              </Button>
              <Button variant="danger" onClick={handleDeleteAccount} isLoading={isDeleting}>
                Yes, Delete My Account
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
