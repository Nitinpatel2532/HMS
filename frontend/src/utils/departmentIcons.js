import {
  FaAllergies,
  FaAmbulance,
  FaBaby,
  FaBone,
  FaBrain,
  FaEye,
  FaHeartbeat,
  FaLungs,
  FaMicroscope,
  FaProcedures,
  FaStethoscope,
  FaTeeth,
  FaTint,
  FaUserMd,
  FaVenus,
  FaXRay,
} from 'react-icons/fa';

const ICONS = {
  cardiology: FaHeartbeat,
  neurology: FaBrain,
  psychiatry: FaBrain,
  orthopedics: FaBone,
  pediatrics: FaBaby,
  gynecology: FaVenus,
  obstetrics: FaVenus,
  dermatology: FaAllergies,
  ent: FaStethoscope,
  radiology: FaXRay,
  'emergency medicine': FaAmbulance,
  'general surgery': FaProcedures,
  nephrology: FaTint,
  urology: FaTint,
  pulmonology: FaLungs,
  ophthalmology: FaEye,
  pathology: FaMicroscope,
  dentistry: FaTeeth,
};

export function departmentIcon(name = '') {
  return ICONS[name.toLowerCase()] || FaUserMd;
}
