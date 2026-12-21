import { useEffect } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import EmergencyBanner from '../components/EmergencyBanner';
import Footer from '../components/Footer';
import SiteNavbar from '../components/Navbar';

export default function PublicLayout() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="public-shell">
      <EmergencyBanner />
      <SiteNavbar />
      <main className="flex-grow-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}
