import { Navigate, Route, Routes } from 'react-router-dom';
import ProtectedRoute from './auth/ProtectedRoute';
import { homePathFor, ROLES } from './auth/roles';
import { useAuth } from './auth/useAuth';
import About from './components/home/About';
import LatestBlog from './components/home/Blog';
import Departments from './components/home/Departments';
import DoctorsCarousel from './components/home/Doctors';
import DashboardLayout from './layouts/DashboardLayout';
import PublicLayout from './layouts/PublicLayout';
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage';
import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';
import ContactPage from './pages/ContactPage';
import ActivityLogPage from './pages/dashboard/ActivityLogPage';
import AnalyticsPage from './pages/dashboard/AnalyticsPage';
import AppointmentsPage from './pages/dashboard/AppointmentsPage';
import BillingPage from './pages/dashboard/BillingPage';
import BookAppointmentPage from './pages/dashboard/BookAppointmentPage';
import DepartmentsPage from './pages/dashboard/DepartmentsPage';
import DoctorsPage from './pages/dashboard/DoctorsPage';
import InvoicePage from './pages/dashboard/InvoicePage';
import MyBillsPage from './pages/dashboard/MyBillsPage';
import MyReportsPage from './pages/dashboard/MyReportsPage';
import MySchedulePage from './pages/dashboard/MySchedulePage';
import PatientDashboard from './pages/dashboard/PatientDashboard';
import PatientsPage from './pages/dashboard/PatientsPage';
import ProfilePage from './pages/dashboard/ProfilePage';
import StaffOverviewPage from './pages/dashboard/StaffOverviewPage';
import VisitPage from './pages/dashboard/VisitPage';
import HomePage from './pages/HomePage';
import NotFoundPage from './pages/NotFoundPage';

const { ADMIN, DOCTOR, RECEPTIONIST, PATIENT } = ROLES;

function DashboardHome() {
  const { user } = useAuth();
  return <Navigate to={homePathFor(user.role)} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<HomePage />} />
        <Route path="about" element={<About showMore={false} />} />
        <Route path="departments" element={<Departments />} />
        <Route path="doctors" element={<DoctorsCarousel />} />
        <Route path="blog" element={<LatestBlog />} />
        <Route path="contact" element={<ContactPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="forgot-password" element={<ForgotPasswordPage />} />

        {/* Old URLs, kept so existing links still work */}
        <Route path="doctor" element={<Navigate to="/doctors" replace />} />
        <Route path="patientlogin" element={<Navigate to="/login" replace />} />
        <Route path="superlogin" element={<Navigate to="/login" replace />} />
        <Route path="sendotp" element={<Navigate to="/login" replace />} />
        <Route path="patient" element={<Navigate to="/register" replace />} />
        <Route path="appointment" element={<Navigate to="/dashboard/patient/book" replace />} />
        <Route path="patientappointment" element={<Navigate to="/dashboard/patient/book" replace />} />
        <Route path="patientdashboard" element={<Navigate to="/dashboard" replace />} />
        <Route path="Superdashboard" element={<Navigate to="/dashboard" replace />} />

        <Route path="*" element={<NotFoundPage />} />
      </Route>

      <Route path="dashboard" element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route index element={<DashboardHome />} />
          <Route path="profile" element={<ProfilePage />} />

          <Route element={<ProtectedRoute roles={[PATIENT]} />}>
            <Route path="patient" element={<PatientDashboard />} />
            <Route path="patient/book" element={<BookAppointmentPage />} />
            <Route path="patient/reports" element={<MyReportsPage />} />
            <Route path="patient/bills" element={<MyBillsPage />} />
          </Route>

          <Route element={<ProtectedRoute roles={[ADMIN]} />}>
            <Route path="admin" element={<StaffOverviewPage />} />
            <Route path="doctors" element={<DoctorsPage />} />
            <Route path="departments" element={<DepartmentsPage />} />
            <Route path="analytics" element={<AnalyticsPage />} />
            <Route path="activity" element={<ActivityLogPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={[RECEPTIONIST]} />}>
            <Route path="reception" element={<StaffOverviewPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={[DOCTOR]} />}>
            <Route path="doctor" element={<StaffOverviewPage />} />
            <Route path="schedule" element={<MySchedulePage />} />
          </Route>

          <Route element={<ProtectedRoute roles={[ADMIN, RECEPTIONIST]} />}>
            <Route path="patients" element={<PatientsPage />} />
            <Route path="book" element={<BookAppointmentPage />} />
            <Route path="billing" element={<BillingPage />} />
            <Route path="billing/new" element={<InvoicePage />} />
            <Route path="billing/:id" element={<InvoicePage />} />
          </Route>
          <Route element={<ProtectedRoute roles={[ADMIN, DOCTOR, PATIENT]} />}>
            <Route path="visits/:id" element={<VisitPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={[ADMIN, RECEPTIONIST, DOCTOR]} />}>
            <Route path="appointments" element={<AppointmentsPage />} />
          </Route>

          <Route path="*" element={<DashboardHome />} />
        </Route>
      </Route>
    </Routes>
  );
}
