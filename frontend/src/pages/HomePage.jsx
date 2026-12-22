import AOS from 'aos';
import 'aos/dist/aos.css';
import { useEffect } from 'react';
import { Button, Col, Container, Row } from 'react-bootstrap';
import { FaCalendarCheck, FaEnvelopeOpenText, FaUserPlus } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import About from '../components/home/About';
import LatestBlog from '../components/home/Blog';
import Departments from '../components/home/Departments';
import DoctorsCarousel from '../components/home/Doctors';
import HeroCarousel from '../components/home/HeroCarousel';
import Testimonials from '../components/home/Testimonials';
import useDemoInfo from '../utils/useDemoInfo';
import usePageTitle from '../utils/usePageTitle';

const STEPS = [
  { icon: FaUserPlus, title: 'Create an account', text: 'Register with your email and mobile number.' },
  { icon: FaEnvelopeOpenText, title: 'Verify your email', text: 'Enter the 6-digit code we send you.' },
  { icon: FaCalendarCheck, title: 'Book a visit', text: 'Choose a department and a date that suits you.' },
];

function BookingSteps() {
  const demo = useDemoInfo();
  return (
    <section className="section section-tinted">
      <Container>
        <div className="section-heading">
          <h2>Book an appointment in 3 steps</h2>
          <p>Skip the queue at the reception desk.</p>
        </div>
        <Row className="g-4 mb-4">
          {STEPS.map(({ icon: Icon, title, text }, index) => (
            <Col md={4} key={title}>
              <div className="step-card">
                <div className="step-number">{index + 1}</div>
                <Icon className="step-icon" />
                <h3 className="h5">{title}</h3>
                <p className="text-muted mb-0">{text}</p>
              </div>
            </Col>
          ))}
        </Row>
        <div className="text-center d-flex gap-2 justify-content-center flex-wrap">
          <Button as={Link} to="/register" size="lg">
            Register now
          </Button>
          <Button as={Link} to="/login" size="lg" variant="outline-primary">
            I already have an account
          </Button>
        </div>
        {demo?.enabled && (
          <p className="text-center mt-3 mb-0">
            <Link to="/login#demo" className="fw-semibold">
              Just looking? Try the live demo as an admin, doctor, receptionist or patient →
            </Link>
          </p>
        )}
      </Container>
    </section>
  );
}

export default function HomePage() {
  usePageTitle();

  useEffect(() => {
    AOS.init({ duration: 700, once: true });
  }, []);

  return (
    <>
      <HeroCarousel />
      <div data-aos="fade-up"><About /></div>
      <div data-aos="fade-up"><Departments /></div>
      <div data-aos="fade-up"><BookingSteps /></div>
      <div data-aos="fade-up"><DoctorsCarousel /></div>
      <div data-aos="fade-up"><Testimonials /></div>
      <div data-aos="fade-up"><LatestBlog /></div>
    </>
  );
}
