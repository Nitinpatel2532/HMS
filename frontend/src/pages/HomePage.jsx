import { Button, Col, Container, Row } from 'react-bootstrap';
import {
  FaArrowRight,
  FaCalendarCheck,
  FaFileInvoice,
  FaFileMedical,
  FaFilePrescription,
  FaPhoneAlt,
  FaPlayCircle,
} from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { analyticsApi, departmentsApi, doctorsApi } from '../api/endpoints';
import hospitalImg from '../assets/image/hospital.jpg';
import { useAuth } from '../auth/useAuth';
import DepartmentCard from '../components/site/DepartmentCard';
import DoctorCard from '../components/site/DoctorCard';
import { bookPathFor } from '../utils/booking';
import { HOSPITAL } from '../utils/hospital';
import useApi from '../utils/useApi';
import useDemoInfo from '../utils/useDemoInfo';
import usePageTitle from '../utils/usePageTitle';

const DEPARTMENTS_SHOWN = 8;
const DOCTORS_SHOWN = 6;

// What patients can really do on this site.
const FEATURES = [
  { icon: FaCalendarCheck, title: 'Book a real slot', text: 'Pick a doctor, a day and a free time. The slot is held for you, no double booking.' },
  { icon: FaFilePrescription, title: 'Prescription online', text: 'After your visit, see the diagnosis and medicines and download the prescription PDF.' },
  { icon: FaFileMedical, title: 'Lab reports in one place', text: 'Reports from the hospital appear in your account. You can add outside reports too.' },
  { icon: FaFileInvoice, title: 'Bills and receipts', text: 'See what you paid for each visit and download the receipt.' },
];

function Stat({ value, label }) {
  return (
    <div className="hero-stat">
      <div className="hero-stat-value">{value == null ? '–' : value.toLocaleString('en-IN')}</div>
      <div className="hero-stat-label">{label}</div>
    </div>
  );
}

function Hero() {
  const { user } = useAuth();
  const demo = useDemoInfo();
  const { data: stats } = useApi(analyticsApi.publicStats);

  return (
    <section className="home-hero">
      <Container>
        <Row className="align-items-center g-5">
          <Col lg={6}>
            <span className="eyebrow">{HOSPITAL.name}, {HOSPITAL.city}</span>
            <h1 className="home-title">See the right specialist, without the queue.</h1>
            <p className="home-lead">
              Book an OPD appointment online, then get your prescription, lab reports and bills in one account.
            </p>
            <div className="d-flex flex-wrap gap-2 mb-4">
              <Button as={Link} to={bookPathFor(user)} size="lg">
                Book an appointment
              </Button>
              {demo?.enabled && !user && (
                <Button as={Link} to="/login#demo" size="lg" variant="outline-primary">
                  <FaPlayCircle className="me-2" />
                  Try the live demo
                </Button>
              )}
            </div>
            <div className="hero-stats">
              <Stat value={stats?.doctors} label="Doctors" />
              <Stat value={stats?.departments} label="Specialities" />
              <Stat value={stats?.visits_completed} label="Visits completed" />
            </div>
          </Col>
          <Col lg={6}>
            <div className="home-hero-media">
              <img src={hospitalImg} alt={`${HOSPITAL.name} building`} />
              <a href={HOSPITAL.phoneHref} className="hero-call">
                <FaPhoneAlt />
                <span>
                  <small>Emergency and enquiries</small>
                  <strong>{HOSPITAL.phone}</strong>
                </span>
              </a>
            </div>
          </Col>
        </Row>
      </Container>
    </section>
  );
}

function SectionHeader({ title, text, link, linkLabel }) {
  return (
    <div className="home-section-head">
      <div>
        <h2>{title}</h2>
        {text && <p>{text}</p>}
      </div>
      {link && (
        <Link to={link} className="fw-semibold text-nowrap">
          {linkLabel} <FaArrowRight className="ms-1" />
        </Link>
      )}
    </div>
  );
}

function DepartmentsSection() {
  const { data } = useApi(departmentsApi.list);
  const withDoctors = (data || []).filter((d) => d.doctor_count > 0).sort((a, b) => b.doctor_count - a.doctor_count);
  if (!withDoctors.length) return null;
  return (
    <section className="section section-tinted" id="departments">
      <Container>
        <SectionHeader
          title="Specialities"
          text="Departments with doctors seeing patients now."
          link="/departments"
          linkLabel="All departments"
        />
        <Row className="g-3">
          {withDoctors.slice(0, DEPARTMENTS_SHOWN).map((d) => (
            <Col sm={6} lg={3} key={d.id}>
              <DepartmentCard department={d} />
            </Col>
          ))}
        </Row>
      </Container>
    </section>
  );
}

function DoctorsSection() {
  const { data } = useApi(doctorsApi.list);
  if (!data?.length) return null;
  return (
    <section className="section" id="doctors">
      <Container>
        <SectionHeader
          title="Our doctors"
          text="Fees and OPD days are kept up to date by the hospital."
          link="/doctors"
          linkLabel={`All ${data.length} doctors`}
        />
        <Row className="g-3">
          {data.slice(0, DOCTORS_SHOWN).map((doctor) => (
            <Col sm={6} lg={4} key={doctor.id}>
              <DoctorCard doctor={doctor} />
            </Col>
          ))}
        </Row>
      </Container>
    </section>
  );
}

function FeaturesSection() {
  return (
    <section className="section section-tinted">
      <Container>
        <SectionHeader title="Your visit, online" text="Everything after you book stays in your account." />
        <Row className="g-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <Col sm={6} lg={3} key={title}>
              <div className="feature-card">
                <Icon className="feature-icon" aria-hidden="true" />
                <h3 className="h6">{title}</h3>
                <p className="mb-0">{text}</p>
              </div>
            </Col>
          ))}
        </Row>
      </Container>
    </section>
  );
}

function CallToAction() {
  const { user } = useAuth();
  return (
    <section className="section">
      <Container>
        <div className="home-cta">
          <div>
            <h2 className="h4 mb-1">Ready to book?</h2>
            <p className="mb-0">
              {user ? 'Choose a doctor and a free slot.' : 'Create a free account with your email, then choose a doctor and a free slot.'}
            </p>
          </div>
          <div className="d-flex flex-wrap gap-2">
            {user ? (
              <Button as={Link} to={bookPathFor(user)} size="lg" variant="light">
                Book an appointment
              </Button>
            ) : (
              <>
                <Button as={Link} to="/register" size="lg" variant="light">
                  Create account
                </Button>
                <Button as={Link} to="/login" size="lg" variant="outline-light">
                  Sign in
                </Button>
              </>
            )}
          </div>
        </div>
      </Container>
    </section>
  );
}

export default function HomePage() {
  usePageTitle();
  return (
    <>
      <Hero />
      <DepartmentsSection />
      <DoctorsSection />
      <FeaturesSection />
      <CallToAction />
    </>
  );
}
