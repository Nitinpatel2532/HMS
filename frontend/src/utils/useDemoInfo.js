import { useEffect, useState } from 'react';
import { demoApi } from '../api/endpoints';

// Whether the live demo is on ({ enabled, roles }); null while loading or if unreachable.
export default function useDemoInfo() {
  const [info, setInfo] = useState(null);
  useEffect(() => {
    let current = true;
    demoApi
      .info()
      .then(({ data }) => current && setInfo(data))
      .catch(() => current && setInfo({ enabled: false, roles: [] }));
    return () => {
      current = false;
    };
  }, []);
  return info;
}
