import { useEffect, useState } from 'react';

export function StatusBar() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  const hh = String(now.getHours()).padStart(2, '0');
  const mm = String(now.getMinutes()).padStart(2, '0');
  const ss = String(now.getSeconds()).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  const mo = String(now.getMonth() + 1).padStart(2, '0');
  const y = now.getFullYear();
  return (
    <footer className="statusbar">
      <span>Conectado ao backend</span>
      <span>{d}/{mo}/{y} {hh}:{mm}:{ss}</span>
      <span>PP Print / Cliche Control</span>
    </footer>
  );
}