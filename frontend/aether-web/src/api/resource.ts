import { useEffect, useRef, useState } from 'react';

export type ApiResource<T> =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'empty' }
  | { kind: 'data'; value: T };

export interface ApiResourceController<T> {
  resource: ApiResource<T>;
  retry: () => void;
}

function hasNoData(value: unknown): boolean {
  return value == null || (Array.isArray(value) && value.length === 0);
}

export function useApiResource<T>(key: string, loader: () => Promise<T>): ApiResourceController<NonNullable<T>> {
  const loaderRef = useRef(loader);
  loaderRef.current = loader;
  const [revision, setRevision] = useState(0);
  const [resource, setResource] = useState<ApiResource<NonNullable<T>>>({ kind: 'loading' });

  useEffect(() => {
    let active = true;
    setResource({ kind: 'loading' });
    loaderRef.current()
      .then(value => {
        if (!active) return;
        if (hasNoData(value)) setResource({ kind: 'empty' });
        else setResource({ kind: 'data', value: value as NonNullable<T> });
      })
      .catch((cause: unknown) => {
        if (active) setResource({
          kind: 'error',
          message: cause instanceof Error ? cause.message : 'The request could not be completed.',
        });
      });
    return () => { active = false; };
  }, [key, revision]);

  return { resource, retry: () => setRevision(value => value + 1) };
}