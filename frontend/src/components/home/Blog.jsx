import React from "react";
import { Container, Row, Col, Card } from "react-bootstrap";
import blog1 from "../../assets/image/blog1.png";
import blog2 from "../../assets/image/blog2.png";
import blog3 from "../../assets/image/blog3.webp";

const articles = [
  {
    title: "10 Tips for a Healthy Heart",
    description: "Simple lifestyle changes that can help you maintain a strong, healthy heart at any age.",
    image: blog1,
  },
  {
    title: "Managing Stress Effectively",
    description: "Learn easy techniques to keep your stress levels under control for better mental well-being.",
    image: blog2,
  },
  {
    title: "Importance of Regular Health Checkups",
    description: "Why regular checkups can help in early detection and prevention of major health issues.",
    image: blog3,
  },
];

const LatestBlog = () => {
  return (
    <section className="section">
      <Container>
        <div className="section-heading">
          <h2>Latest health articles</h2>
          <p>Simple advice from our doctors.</p>
        </div>
        <Row>
          {articles.map((item) => (
            <Col md={4} sm={6} className="mb-4" key={item.title}>
              <Card className="info-card h-100 overflow-hidden">
                <Card.Img variant="top" src={item.image} style={{ height: "220px", objectFit: "cover" }} />
                <Card.Body>
                  <Card.Title>{item.title}</Card.Title>
                  <Card.Text>{item.description}</Card.Text>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      </Container>
    </section>
  );
};

export default LatestBlog;
