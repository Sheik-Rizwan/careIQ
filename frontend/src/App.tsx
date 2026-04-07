/**
 * App — Root component with React Router.
 */
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './store/authStore';

// Auth pages
import Login from './pages/auth/Login';
import Signup from './pages/auth/Signup';
import AcceptInvite from './pages/auth/AcceptInvite';

// Caregiver pages
import CaregiverLayout from './components/layout/CaregiverLayout';
import CaregiverDashboard from './pages/caregiver/Dashboard';
import ResidentView from './pages/caregiver/ResidentView';

// Admin pages
import AdminLayout from './components/layout/AdminLayout';
import AdminDashboard from './pages/admin/Dashboard';
import ResidentList from './pages/admin/ResidentList';
import ResidentCreate from './pages/admin/ResidentCreate';
import ResidentDetail from './pages/admin/ResidentDetail';
import StaffManagement from './pages/admin/StaffManagement';
import Tracking from './pages/admin/Tracking';
import AuditLog from './pages/admin/AuditLog';
import BackupManager from './pages/admin/BackupManager';
import AdminAI from './pages/admin/AdminAI';
import MLDashboard from './pages/admin/MLDashboard';

function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode; allowedRoles?: string[] }) {
  const { isAuthenticated, user } = useAuthStore();
  if (!isAuthenticated || !user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  const { user, isAuthenticated } = useAuthStore();

  return (
    <Routes>
      {/* Public routes */}
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route path="/accept-invite/:token" element={<AcceptInvite />} />

      {/* Caregiver routes */}
      <Route
        path="/caregiver"
        element={
          <ProtectedRoute allowedRoles={['caregiver']}>
            <CaregiverLayout />
          </ProtectedRoute>
        }
      >
        <Route path="dashboard" element={<CaregiverDashboard />} />
        <Route path="residents/:id" element={<ResidentView />} />
        <Route index element={<Navigate to="dashboard" replace />} />
      </Route>

      {/* Admin routes */}
      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedRoles={['care_home_admin', 'super_admin']}>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route path="dashboard" element={<AdminDashboard />} />
        <Route path="residents" element={<ResidentList />} />
        <Route path="residents/new" element={<ResidentCreate />} />
        <Route path="residents/:id" element={<ResidentDetail />} />
        <Route path="staff" element={<StaffManagement />} />
        <Route path="tracking" element={<Tracking />} />
        <Route path="audit" element={<AuditLog />} />
        <Route path="backups" element={<BackupManager />} />
        <Route path="ai" element={<AdminAI />} />
        <Route path="ml" element={<MLDashboard />} />
        <Route index element={<Navigate to="dashboard" replace />} />
      </Route>

      {/* Default redirect */}
      <Route
        path="*"
        element={
          isAuthenticated && user ? (
            <Navigate to={user.role === 'caregiver' ? '/caregiver/dashboard' : '/admin/dashboard'} replace />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />
    </Routes>
  );
}
