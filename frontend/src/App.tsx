import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Header } from './components/common/Header';
import { RoleGuard } from './components/common/RoleGuard';
import { CardSkeleton } from './components/common/Skeleton';
import { UserRole } from './types';

// Code Splitting / Lazy Loaded Pages
const LoginPage = lazy(() => import('./pages/LoginPage').then(m => ({ default: m.LoginPage })));
const PatientPortal = lazy(() => import('./pages/patient/PatientPortal').then(m => ({ default: m.PatientPortal })));
const DoctorPortal = lazy(() => import('./pages/doctor/DoctorPortal').then(m => ({ default: m.DoctorPortal })));
const PharmacistPortal = lazy(() => import('./pages/pharmacist/PharmacistPortal').then(m => ({ default: m.PharmacistPortal })));
const StaffPortal = lazy(() => import('./pages/staff/StaffPortal').then(m => ({ default: m.StaffPortal })));

// Ultra-fast TanStack Query configuration
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,     // 5 minutes instant caching
      gcTime: 30 * 60 * 1000,        // 30 minutes garbage collection
      refetchOnWindowFocus: false,  // Prevent unnecessary refetches on focus
      retry: 1,
    },
  },
});

const getDefaultRouteForRole = (role: UserRole | null): string => {
  switch (role) {
    case 'DOCTOR':
      return '/doctor';
    case 'PHARMACIST':
      return '/pharmacist';
    case 'STAFF':
      return '/staff';
    case 'PATIENT':
    default:
      return '/patient';
  }
};

const AppRoutes: React.FC = () => {
  const { isAuthenticated, role } = useAuth();

  return (
    <div className="min-h-screen flex flex-col">
      {isAuthenticated && <Header />}
      <main className="flex-1">
        <Suspense fallback={<div className="max-w-7xl mx-auto p-6"><CardSkeleton /></div>}>
          <Routes>
            <Route
              path="/login"
              element={isAuthenticated ? <Navigate to={getDefaultRouteForRole(role)} replace /> : <LoginPage />}
            />
            <Route
              path="/patient/*"
              element={
                <RoleGuard allowedRoles={['PATIENT']}>
                  <PatientPortal />
                </RoleGuard>
              }
            />
            <Route
              path="/doctor/*"
              element={
                <RoleGuard allowedRoles={['DOCTOR']}>
                  <DoctorPortal />
                </RoleGuard>
              }
            />
            <Route
              path="/pharmacist/*"
              element={
                <RoleGuard allowedRoles={['PHARMACIST']}>
                  <PharmacistPortal />
                </RoleGuard>
              }
            />
            <Route
              path="/staff/*"
              element={
                <RoleGuard allowedRoles={['STAFF']}>
                  <StaffPortal />
                </RoleGuard>
              }
            />
            <Route
              path="/"
              element={
                isAuthenticated ? (
                  <Navigate to={getDefaultRouteForRole(role)} replace />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />
            <Route
              path="*"
              element={
                isAuthenticated ? (
                  <Navigate to={getDefaultRouteForRole(role)} replace />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />
          </Routes>
        </Suspense>
      </main>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<div className="max-w-7xl mx-auto p-6"><CardSkeleton /></div>}>
            <AppRoutes />
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
};

export default App;
