import { lazy, Suspense } from 'react';
import { BrowserRouter, Route, Routes, Navigate } from 'react-router-dom';

import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { Spinner } from '@/components/common/Spinner';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('detex_access_token');
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

// Lazy-loaded pages
const Home = lazy(() => import('@/pages/Home'));
const Scanner = lazy(() => import('@/pages/Scanner'));
const Login = lazy(() => import('@/pages/Login'));
const Register = lazy(() => import('@/pages/Register'));
const Dashboard = lazy(() => import('@/pages/Dashboard'));
const Pricing = lazy(() => import('@/pages/Pricing'));
const Settings = lazy(() => import('@/pages/Settings'));
const NotFound = lazy(() => import('@/pages/NotFound'));
const Humanizer = lazy(() => import('@/pages/Humanizer'));
const MediaAnalysis = lazy(() => import('@/pages/MediaAnalysis'));
const Plagiarism = lazy(() => import('@/pages/Plagiarism'));
const Optimizer = lazy(() => import('@/pages/Optimizer'));
const APIKeys = lazy(() => import('@/pages/APIKeys'));
const ScanDetail = lazy(() => import('@/pages/ScanDetail'));
const ForgotPassword = lazy(() => import('@/pages/ForgotPassword'));
const ResetPassword = lazy(() => import('@/pages/ResetPassword'));
const VerifyEmail = lazy(() => import('@/pages/VerifyEmail'));
const StyleSettings = lazy(() => import('@/pages/StyleSettings'));
const CertificateVerify = lazy(() => import('@/pages/CertificateVerify'));
const Privacy = lazy(() => import('@/pages/legal/Privacy'));
const Terms = lazy(() => import('@/pages/legal/Terms'));

function PageLoader() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center">
      <Spinner size="lg" />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col">
        <Header />
        <main className="flex-1">
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/scan" element={<Scanner />} />
              <Route path="/scan/:id" element={<ScanDetail />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
              <Route path="/pricing" element={<Pricing />} />
              <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />
              <Route path="/humanize" element={<ProtectedRoute><Humanizer /></ProtectedRoute>} />
              <Route path="/media" element={<ProtectedRoute><MediaAnalysis /></ProtectedRoute>} />
              <Route path="/plagiarism" element={<ProtectedRoute><Plagiarism /></ProtectedRoute>} />
              <Route path="/optimizer" element={<ProtectedRoute><Optimizer /></ProtectedRoute>} />
              <Route path="/api-keys" element={<ProtectedRoute><APIKeys /></ProtectedRoute>} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />
              <Route path="/verify-email" element={<VerifyEmail />} />
              <Route path="/settings/style" element={<StyleSettings />} />
              <Route path="/verify/:hash" element={<CertificateVerify />} />
              <Route path="/privacy" element={<Privacy />} />
              <Route path="/terms" element={<Terms />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  );
}
