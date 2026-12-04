import { useEffect, useState } from 'react';

function useMatchMedia(query: string): boolean {
  const [matches, setMatches] = useState(() => {
    if (typeof window === 'undefined') return false;
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    const mql = window.matchMedia(query);
    const handler = (e: MediaQueryListEvent) => setMatches(e.matches);

    setMatches(mql.matches);
    mql.addEventListener('change', handler);
    return () => mql.removeEventListener('change', handler);
  }, [query]);

  return matches;
}

export function useMediaQuery() {
  const isMobile = useMatchMedia('(max-width: 767px)');
  const isTablet = useMatchMedia('(min-width: 768px) and (max-width: 1023px)');
  const isDesktop = useMatchMedia('(min-width: 1024px)');

  return { isMobile, isTablet, isDesktop };
}
