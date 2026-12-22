import { Link } from 'react-router-dom';
import { departmentIcon } from '../../utils/departmentIcons';

export default function DepartmentCard({ department }) {
  const Icon = departmentIcon(department.name);
  const count = department.doctor_count || 0;
  return (
    <Link to={`/doctors?department=${department.id}`} className="dept-card">
      <Icon className="dept-icon" aria-hidden="true" />
      <div className="min-w-0">
        <h3 className="h6 mb-1">{department.name}</h3>
        {department.description && <p className="dept-text">{department.description}</p>}
        <span className="dept-count">
          {count ? `${count} ${count === 1 ? 'doctor' : 'doctors'}` : 'No doctors yet'}
        </span>
      </div>
    </Link>
  );
}
