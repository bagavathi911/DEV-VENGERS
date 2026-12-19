import { useCallback, useEffect, useState } from "react";
export default function useApi(fn, deps = []) {
  const [s, set] = useState({ data: null, error: null, loading: true });
  const load = useCallback(() => { set((p) => ({ ...p, loading: true, error: null }));
    fn().then((data) => set({ data, error: null, loading: false })).catch((e) => set({ data: null, error: e.message, loading: false })); }, deps); // eslint-disable-line
  useEffect(load, [load]);
  return { ...s, reload: load };
}
