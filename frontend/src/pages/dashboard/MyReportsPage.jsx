import { Col, Row } from 'react-bootstrap';
import { PageHeader } from '../../components/dashboard/common';
import LabReportsPanel from '../../components/dashboard/LabReportsPanel';
import usePageTitle from '../../utils/usePageTitle';

export default function MyReportsPage() {
  usePageTitle('My reports');
  return (
    <>
      <PageHeader
        title="My reports"
        subtitle="Lab reports from the hospital, and any you add yourself. Your doctor sees them at your visit."
      />
      <Row>
        <Col lg={8}>
          <LabReportsPanel title="Reports" />
        </Col>
      </Row>
    </>
  );
}
