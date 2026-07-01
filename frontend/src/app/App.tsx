import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Outlet, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Header } from '@/widgets/Header/Header';
import { Footer } from '@/widgets/Footer/Footer';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorBoundary } from '@/app/ErrorBoundary';

const HomePage = lazy(() => import('@/pages/HomePage/HomePage'));
const RegionsListPage = lazy(() => import('@/pages/RegionsListPage/RegionsListPage'));
const RegionPage = lazy(() => import('@/pages/RegionPage/RegionPage'));
const FederationsPage = lazy(() => import('@/pages/FederationsPage/FederationsPage'));
const FederationPage = lazy(() => import('@/pages/FederationPage/FederationPage'));
const ProtocolsPage = lazy(() => import('@/pages/ProtocolsPage/ProtocolsPage'));
const CalendarPage = lazy(() => import('@/pages/CalendarPage/CalendarPage'));
const DocumentsPage = lazy(() => import('@/pages/DocumentsPage/DocumentsPage'));
const NewsPage = lazy(() => import('@/pages/NewsPage/NewsPage'));
const NewsArticlePage = lazy(() => import('@/pages/NewsPage/NewsArticlePage'));
const SearchPage = lazy(() => import('@/pages/SearchPage/SearchPage'));
const AboutPage = lazy(() => import('@/pages/StaticPages/AboutPage'));
const ContactsPage = lazy(() => import('@/pages/StaticPages/ContactsPage'));
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage/NotFoundPage'));

const AdminLayout = lazy(() => import('@/pages/admin/AdminLayout'));
const LoginPage = lazy(() => import('@/pages/admin/LoginPage'));
const DashboardPage = lazy(() => import('@/pages/admin/DashboardPage'));
const AdminRegionsPage = lazy(() => import('@/pages/admin/AdminRegionsPage'));
const AdminRegionEditPage = lazy(() => import('@/pages/admin/AdminRegionEditPage'));
const AdminFederationsPage = lazy(() => import('@/pages/admin/AdminFederationsPage'));
const AdminProtocolsPage = lazy(() => import('@/pages/admin/AdminProtocolsPage'));
const AdminCalendarPage = lazy(() => import('@/pages/admin/AdminCalendarPage'));
const AdminDocumentsPage = lazy(() => import('@/pages/admin/AdminDocumentsPage'));
const AdminNewsPage = lazy(() => import('@/pages/admin/AdminNewsPage'));
const AdminImportsPage = lazy(() => import('@/pages/admin/AdminImportsPage'));
const AdminUsersPage = lazy(() => import('@/pages/admin/AdminUsersPage'));
const AdminAuditLogPage = lazy(() => import('@/pages/admin/AdminAuditLogPage'));
const AdminModerationPage = lazy(() => import('@/pages/admin/AdminModerationPage'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const PublicLayout: React.FC = () => (
  <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
    <Header />
    <main style={{ flex: 1, paddingTop: 'var(--space-5)' }}>
      <ErrorBoundary>
        <Suspense fallback={<Spinner />}>
          <Outlet />
        </Suspense>
      </ErrorBoundary>
    </main>
    <Footer />
  </div>
);

export const App: React.FC = () => (
  <QueryClientProvider client={queryClient}>
    <BrowserRouter>
      <Routes>
        <Route element={<PublicLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/regions" element={<RegionsListPage />} />
          <Route path="/regions/:slug" element={<RegionPage />} />
          <Route path="/federations" element={<FederationsPage />} />
          <Route path="/federations/:slug" element={<FederationPage />} />
          <Route path="/protocols" element={<ProtocolsPage />} />
          <Route path="/protocols/:year" element={<ProtocolsPage />} />
          <Route path="/calendar" element={<CalendarPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
          <Route path="/news" element={<NewsPage />} />
          <Route path="/news/:slug" element={<NewsArticlePage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/contacts" element={<ContactsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>

        <Route
          path="/admin/login"
          element={
            <Suspense fallback={<Spinner />}>
              <LoginPage />
            </Suspense>
          }
        />
        <Route
          path="/admin"
          element={
            <Suspense fallback={<Spinner />}>
              <AdminLayout />
            </Suspense>
          }
        >
          <Route index element={<DashboardPage />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="regions" element={<AdminRegionsPage />} />
          <Route path="regions/:id" element={<AdminRegionEditPage />} />
          <Route path="federations" element={<AdminFederationsPage />} />
          <Route path="protocols" element={<AdminProtocolsPage />} />
          <Route path="calendar" element={<AdminCalendarPage />} />
          <Route path="documents" element={<AdminDocumentsPage />} />
          <Route path="news" element={<AdminNewsPage />} />
          <Route path="imports" element={<AdminImportsPage />} />
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="moderation" element={<AdminModerationPage />} />
          <Route path="audit-log" element={<AdminAuditLogPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </QueryClientProvider>
);

export default App;
